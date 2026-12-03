"""Internship Scout web interface: view matches, edit instructions, upload a resume, run the scout.

Run from the top folder:
    .venv/bin/python ui/app.py          then open http://127.0.0.1:8765

Only listens on your own computer. Standard library only (no extra installs).
"""

from __future__ import annotations

import csv
import json
import re
import secrets
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS_CSV = ROOT / "finished" / "jobs.csv"
INSTRUCTIONS = ROOT / "finished" / "instructions.md"
RESUME = ROOT / "resume.pdf"
SCOUT = ROOT / "finished" / "scout.py"
HOST, PORT = "127.0.0.1", 8765
TOKEN = secrets.token_urlsafe(24)  # required for every POST, so other websites can't trigger a paid run
MAX_BODY_BYTES = 5 * 1024 * 1024

FIELDS = {"role": "Role", "when": "When", "where": "Where", "count": "How many matches"}

run_lock = threading.Lock()
run_state = {"running": False, "lines": [], "exit": None}


# ---------- instructions.md <-> form ----------

def read_instructions() -> dict:
    text = INSTRUCTIONS.read_text(encoding="utf-8") if INSTRUCTIONS.exists() else ""
    out = {}
    for key, label in FIELDS.items():
        m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", text, re.M)
        out[key] = m.group(1).strip() if m else ""
    for key, heading in (("rules", r"## My rules"), ("about", r"## About me[^\n]*")):
        m = re.search(heading + r"\n(.*?)(?=\n## |\Z)", text, re.S)
        out[key] = "\n".join(l[2:].strip() for l in (m.group(1) if m else "").splitlines() if l.startswith("- "))
    return out


def clean(value) -> str:
    return " ".join(str(value).split())[:300]


def write_instructions(d: dict) -> None:
    bullets = lambda s: "\n".join(f"- {clean(l)}" for l in str(s).splitlines() if clean(l))
    count = re.sub(r"\D", "", str(d.get("count", ""))) or "5"
    INSTRUCTIONS.write_text(
        "# My Internship Scout\n\nChange anything below to make the scout yours. Plain English is fine.\n\n"
        "## What I'm looking for\n"
        f"- Role: {clean(d.get('role', ''))}\n- When: {clean(d.get('when', ''))}\n"
        f"- Where: {clean(d.get('where', ''))}\n- How many matches: {count}\n\n"
        f"## My rules\n{bullets(d.get('rules', ''))}\n\n"
        f"## About me (optional)\n{bullets(d.get('about', ''))}\n",
        encoding="utf-8",
    )


# ---------- running the scout ----------

def run_scout(mode: str) -> None:
    cmd = [sys.executable, "-u", str(SCOUT)] + {"test": ["--test"], "offline": ["--offline"]}.get(mode, [])
    try:
        proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        for line in proc.stdout:
            run_state["lines"].append(line.rstrip())
        run_state["exit"] = proc.wait()
    except Exception as err:  # noqa: BLE001
        run_state["lines"].append(f"Could not start the scout: {err}")
        run_state["exit"] = -1
    finally:
        run_state["running"] = False


def start_run(mode: str) -> bool:
    with run_lock:
        if run_state["running"]:
            return False
        run_state.update(running=True, lines=[], exit=None)
    threading.Thread(target=run_scout, args=(mode,), daemon=True).start()
    return True


# ---------- HTTP ----------

def read_jobs() -> list[dict]:
    if not JOBS_CSV.exists():
        return []
    with JOBS_CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        try:
            r["fit"] = int(r.get("fit") or 0)
        except ValueError:
            r["fit"] = 0
    return sorted(rows, key=lambda r: -r["fit"])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the terminal quiet
        pass

    def send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json(self, obj, code: int = 200) -> None:
        self.send(code, json.dumps(obj).encode())

    def host_ok(self) -> bool:
        return self.headers.get("Host", "") in (f"{HOST}:{PORT}", f"localhost:{PORT}")  # blocks DNS rebinding

    def do_GET(self):
        if not self.host_ok():
            return self.send(403, b"forbidden", "text/plain")
        if self.path == "/":
            return self.send(200, PAGE.replace("__TOKEN__", TOKEN).encode(), "text/html; charset=utf-8")
        if self.path == "/api/state":
            return self.json({"jobs": read_jobs(), "instructions": read_instructions(), "has_resume": RESUME.exists(),
                              "has_key": (ROOT / ".env").exists(), "running": run_state["running"]})
        if self.path.startswith("/api/status"):
            try:
                n = int(self.path.partition("n=")[2] or 0)
            except ValueError:
                n = 0
            return self.json({"running": run_state["running"], "exit": run_state["exit"],
                              "lines": run_state["lines"][n:], "next": len(run_state["lines"])})
        self.send(404, b"not found", "text/plain")

    def do_POST(self):
        if not self.host_ok() or not secrets.compare_digest(self.headers.get("X-Token", ""), TOKEN):
            return self.send(403, b"forbidden", "text/plain")
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY_BYTES:
            return self.json({"error": "File too large (5 MB max)."}, 413)
        body = self.rfile.read(length)
        try:
            if self.path == "/api/instructions":
                write_instructions(json.loads(body or b"{}"))
                return self.json({"ok": True})
            if self.path == "/api/resume":
                if not body.startswith(b"%PDF"):
                    return self.json({"error": "That doesn't look like a PDF."}, 400)
                RESUME.write_bytes(body)
                return self.json({"ok": True})
            if self.path == "/api/run":
                if not (ROOT / ".env").exists():
                    return self.json({"error": "No .env file with your API key yet."}, 400)
                mode = json.loads(body or b"{}").get("mode", "live")
                if not start_run(mode):
                    return self.json({"error": "A run is already in progress."}, 409)
                return self.json({"ok": True})
        except json.JSONDecodeError:
            return self.json({"error": "Bad request."}, 400)
        self.send(404, b"not found", "text/plain")


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Internship Scout</title>
<style>
:root{--bg:#f7f6f3;--card:#fff;--ink:#1c1b19;--mute:#6b6a65;--line:#e4e2dc;--accent:#2a5bd7;--good:#1f7a4d;--mid:#9a6a0c;--low:#6f6f6a}
@media (prefers-color-scheme:dark){:root{--bg:#161614;--card:#1f1f1c;--ink:#ecebe6;--mute:#a09f98;--line:#33332f;--accent:#7aa2ff;--good:#2f8f5f;--mid:#a8741a;--low:#6f6f6a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,sans-serif}
.wrap{max-width:1100px;margin:0 auto;padding:24px 16px 64px;display:grid;gap:24px;grid-template-columns:320px 1fr}
@media(max-width:820px){.wrap{grid-template-columns:1fr}}
h1{font-size:22px;margin:0 0 4px}h2{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--mute);margin:0 0 12px}
.panel,.job{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px}
label{display:block;font-size:13px;color:var(--mute);margin:12px 0 4px}
input,textarea{width:100%;font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px}
textarea{min-height:64px;resize:vertical}
button{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:8px;padding:8px 12px;cursor:pointer}
button.primary{background:var(--accent);border-color:var(--accent);color:#fff;font-weight:600}
button:disabled{opacity:.5;cursor:default}.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.note{font-size:13px;color:var(--mute);margin:8px 0 0}.warn{color:var(--mid)}
.jobs{display:grid;gap:12px;align-content:start}.top{display:flex;gap:12px;align-items:flex-start}
.fit{flex:none;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;font-weight:700;color:#fff}
.job h3{margin:0;font-size:17px}.meta{color:var(--mute);font-size:13px}
.k{font-size:12px;text-transform:uppercase;letter-spacing:.05em;color:var(--mute);margin:12px 0 2px}
.bul{margin:4px 0;padding:8px 10px;background:var(--bg);border-radius:8px;display:flex;gap:8px;justify-content:space-between;align-items:flex-start}
.bul button{padding:2px 8px;font-size:12px;flex:none}
a{color:var(--accent)}pre{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:10px;max-height:240px;overflow:auto;font-size:12px;white-space:pre-wrap;margin:12px 0 0}
.empty{color:var(--mute);padding:32px;text-align:center}
</style></head><body><div class="wrap">
<aside>
 <h1>Internship Scout</h1><p class="note" style="margin-top:0">Finds open internships that fit your resume.</p>
 <div class="panel" style="margin-top:16px"><h2>What to look for</h2>
  <label for="role">Role</label><input id="role">
  <label for="when">When</label><input id="when">
  <label for="where">Where</label><input id="where">
  <label for="count">How many matches</label><input id="count" inputmode="numeric">
  <label for="rules">Rules (one per line)</label><textarea id="rules"></textarea>
  <label for="about">About me (one per line)</label><textarea id="about"></textarea>
  <div class="row"><button id="save">Save</button></div><p class="note" id="saved"></p></div>
 <div class="panel" style="margin-top:16px"><h2>Resume</h2>
  <p class="note" id="resumeNote" style="margin-top:0"></p>
  <input type="file" id="pdf" accept="application/pdf"></div>
 <div class="panel" style="margin-top:16px"><h2>Run</h2>
  <div class="row" style="margin-top:0"><button class="primary" id="run">Run on live job boards</button><button id="test">Quick test</button></div>
  <p class="note" id="runNote">Live runs use your API credits (capped at $1.00 per run, usually about $0.10). Quick test uses made-up jobs.</p>
  <pre id="log" hidden></pre></div>
</aside>
<main><h2 id="count2">Matches</h2><div class="jobs" id="jobs"></div></main>
</div>
<script>
const TOKEN="__TOKEN__", $=id=>document.getElementById(id);
const F=["role","when","where","count","rules","about"];
const api=(p,opt={})=>fetch(p,{...opt,headers:{"X-Token":TOKEN,...(opt.headers||{})}}).then(r=>r.json());
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const color=n=>n>=8?"var(--good)":n>=6?"var(--mid)":"var(--low)";
function render(jobs){
  const box=$("jobs");box.replaceChildren();
  $("count2").textContent=jobs.length?`Matches (${jobs.length}, best fit first)`:"Matches";
  if(!jobs.length){box.append(el("div","empty","No matches yet. Press Run."));return}
  for(const j of jobs){
    const c=el("div","job"),top=el("div","top"),f=el("div","fit",j.fit);f.style.background=color(j.fit);
    const h=el("div");h.append(el("h3","",j.role),el("div","meta",`${j.company} · ${j.location}`));top.append(f,h);c.append(top);
    const add=(k,v)=>{c.append(el("div","k",k),el("div","",v))};
    add("Why it fits",j.why_it_fits);add("Gap to work on",j.gap);
    c.append(el("div","k","Tailored resume bullets"));
    for(const b of [j.resume_bullet_1,j.resume_bullet_2]){if(!b)continue;
      const r=el("div","bul"),btn=el("button","","Copy");btn.onclick=()=>{navigator.clipboard.writeText(b);btn.textContent="Copied";setTimeout(()=>btn.textContent="Copy",1200)};
      r.append(el("span","",b),btn);c.append(r)}
    if(/^https?:\/\//.test(j.link)){const a=el("a","","View posting →");a.href=j.link;a.target="_blank";a.rel="noopener noreferrer";c.append(el("div","k",""),a)}
    box.append(c)}
}
async function load(){
  const s=await api("/api/state");render(s.jobs);
  for(const k of F)if(document.activeElement!==$(k))$(k).value=s.instructions[k]||"";
  $("resumeNote").textContent=s.has_resume?"resume.pdf is in place.":"No resume.pdf yet, so runs use a made-up sample resume.";
  $("resumeNote").className="note"+(s.has_resume?"":" warn");
  if(!s.has_key){$("runNote").textContent="No .env file with your API key found. Runs won't work until you add one.";$("runNote").className="note warn"}
  if(s.running)poll(0);
}
const body=()=>JSON.stringify(Object.fromEntries(F.map(k=>[k,$(k).value])));
$("save").onclick=async()=>{await api("/api/instructions",{method:"POST",body:body()});$("saved").textContent="Saved.";setTimeout(()=>$("saved").textContent="",1500)};
$("pdf").onchange=async e=>{const f=e.target.files[0];if(!f)return;const r=await api("/api/resume",{method:"POST",body:f});
  $("resumeNote").textContent=r.error||"Resume uploaded.";load()};
async function start(mode){
  await api("/api/instructions",{method:"POST",body:body()});
  const r=await api("/api/run",{method:"POST",body:JSON.stringify({mode})});
  if(r.error){$("runNote").textContent=r.error;$("runNote").className="note warn";return}
  poll(0)}
$("run").onclick=()=>start("live");$("test").onclick=()=>start("test");
async function poll(n){
  const log=$("log");log.hidden=false;if(n===0)log.textContent="";$("run").disabled=$("test").disabled=true;
  const s=await api("/api/status?n="+n);
  if(s.lines.length){log.textContent+=s.lines.join("\n")+"\n";log.scrollTop=log.scrollHeight}
  if(s.running){setTimeout(()=>poll(s.next),1000)}
  else{$("run").disabled=$("test").disabled=false;if(s.exit&&s.exit!==0)log.textContent+="\nThe scout stopped with an error (see above).\n";load()}
}
load();
</script></body></html>
"""

if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Internship Scout is running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
