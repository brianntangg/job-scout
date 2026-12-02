r"""Check a walkthrough step: does build/ do what the step says?

Run from the top folder of the project:
    .venv/bin/python scripts/check.py 4        (Windows: .venv\Scripts\python scripts\check.py 4)

It checks every step up to the one you ask for, so you know nothing broke along the way.
It never calls the Claude API (so it's free) and never prints your API key.
It tests the agent's tools directly with the made-up jobs in data/sample_jobs.json.
"""

from __future__ import annotations

import ast
import asyncio
import contextlib
import csv
import importlib.util
import inspect
import io
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
SCOUT = BUILD / "scout.py"
STANDARD_COLUMNS = ["fit", "role", "company", "location", "why_it_fits", "gap", "resume_bullet_1", "resume_bullet_2", "link"]
LAUNCH_AGENT = Path.home() / "Library" / "LaunchAgents" / "com.internship-scout.weekly.plist"
WINDOWS_TASK = "Internship Scout"
IS_WINDOWS = platform.system() == "Windows"
PY = r".venv\Scripts\python" if IS_WINDOWS else ".venv/bin/python"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


class StepFailed(Exception):
    def __init__(self, problem: str, fix: str):
        super().__init__(problem)
        self.problem, self.fix = problem, fix


def fail(problem: str, fix: str) -> None:
    raise StepFailed(problem, fix)


# ---------- helpers ----------

def load_scout():
    """Load build/scout.py without running the agent."""
    if not SCOUT.exists():
        fail("build/scout.py doesn't exist yet.", "Paste the step 2 prompt into Claude Code.")
    source = SCOUT.read_text(encoding="utf-8")
    try:
        tree = ast.parse(source)
    except SyntaxError as err:
        fail(f"build/scout.py has a typo Python can't read (line {err.lineno}).",
             "Ask Claude Code: \"scripts/check.py says build/scout.py has a syntax error. Please fix it.\"")
    guarded = any(
        isinstance(node, ast.If) and "__main__" in ast.unparse(node.test) for node in tree.body
    )
    if not guarded:
        fail("build/scout.py starts the agent as soon as it's loaded.",
             "Ask Claude Code to put the start of the program under  if __name__ == \"__main__\":")
    sys.path.insert(0, str(BUILD))
    for name in ("tools", "build_scout"):
        sys.modules.pop(name, None)
    spec = importlib.util.spec_from_file_location("build_scout", SCOUT)
    module = importlib.util.module_from_spec(spec)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            spec.loader.exec_module(module)
    except Exception as err:
        fail(f"build/scout.py crashed while loading: {type(err).__name__}: {err}",
             "Ask Claude Code: \"scripts/check.py says build/scout.py crashes when it loads. Please fix it.\"")
    return module, source


def get_tools(module, board):
    if not hasattr(module, "build_tools"):
        fail("build/scout.py has no build_tools() function.",
             "Ask Claude Code to put the agent's tools in a function called build_tools(board), as WALKTHROUGH.md step 4 says.")
    params = inspect.signature(module.build_tools).parameters
    args = [board] + ([getattr(module, "MAX_MATCHES", 10)] if len(params) > 1 else [])
    result = module.build_tools(*args)
    tools = result[0] if isinstance(result, tuple) else result
    return {t.name: t.handler for t in tools}


def need(tools: dict, *names: str, step: int) -> None:
    for name in names:
        if name not in tools:
            fail(f"The agent doesn't have a {name} tool yet.", f"Paste the step {step} prompt into Claude Code.")


def call(handler, args: dict) -> tuple[str, bool]:
    """Run one tool and return (text, is_error). Hides the tool's own terminal messages."""
    with contextlib.redirect_stdout(io.StringIO()):
        result = asyncio.run(handler(args))
    text = "\n".join(part.get("text", "") for part in result.get("content", []))
    return text, bool(result.get("is_error"))


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    if not path.exists():
        return [], []
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return list(reader.fieldnames or []), list(reader)


def save_args(company: str, job_id: str, fit: int = 7) -> dict:
    return {"company": company, "job_id": job_id, "fit": fit, "why_it_fits": "check", "gap": "check",
            "resume_bullet_1": "check", "resume_bullet_2": "check"}


@contextlib.contextmanager
def temp_output(module):
    """Point the agent's jobs.csv at a temporary file, so checks never touch your real matches."""
    original = getattr(module, "OUTPUT", None)
    with tempfile.TemporaryDirectory() as folder:
        module.OUTPUT = Path(folder) / "jobs.csv"
        try:
            yield module.OUTPUT
        finally:
            module.OUTPUT = original


# ---------- the steps ----------

def step1() -> str:
    if sys.version_info < (3, 10):
        fail(f"This is Python {platform.python_version()}. The scout needs 3.10 or newer.",
             "Install the newest Python from python.org, then redo step 1.")
    if sys.prefix == sys.base_prefix:
        fail("check.py isn't running inside the project's virtual environment (.venv).",
             f"Run it like this from the top folder:  {PY} scripts/check.py 1")
    try:
        import claude_agent_sdk  # noqa: F401
    except ImportError:
        fail("The Claude Agent SDK isn't installed.", "Ask Claude Code to install requirements.txt into .venv.")
    env = ROOT / ".env"
    if not env.exists():
        fail("There's no .env file in the top folder.", "Ask Claude Code to create it from .env.example and ask you for your key.")
    key = ""
    for line in env.read_text(encoding="utf-8").splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "ANTHROPIC_API_KEY":
            key = value.strip().strip('"').strip("'")
    if not key or key == "sk-ant-your-key-here":
        fail(".env doesn't have your API key yet.", "Open .env and paste your key after ANTHROPIC_API_KEY=")
    if not key.startswith("sk-ant-"):
        fail("The key in .env doesn't start with sk-ant-, so it's probably not an Anthropic API key.",
             "Copy a new key from platform.claude.com/settings/keys.")
    if (ROOT / ".git").exists() and shutil.which("git"):
        ignored = subprocess.run(["git", "check-ignore", "-q", ".env"], cwd=ROOT).returncode == 0
        if not ignored:
            fail(".env isn't in .gitignore, so your key could be uploaded to GitHub.", "Add a line  .env  to .gitignore.")
    sys.path.insert(0, str(ROOT / "finished"))
    from tools import SAMPLE_RESUME, find_resume
    resume = find_resume()
    if any(ROOT.glob("*.docx")) and resume == SAMPLE_RESUME:
        print("    Note: found a .docx file. Export your resume as PDF and save it as resume.pdf.")
    which = "the sample resume" if resume == SAMPLE_RESUME else resume.name
    return f"Python {platform.python_version()}, the SDK is installed, .env has a key, using {which}"


def step2() -> str:
    module, source = load_scout()
    if "claude_agent_sdk" not in source:
        fail("build/scout.py doesn't use the Claude Agent SDK yet.", "Paste the step 2 prompt into Claude Code.")
    cap = getattr(module, "MAX_BUDGET_USD", None)
    if not isinstance(cap, (int, float)) or "max_budget_usd" not in source:
        fail("build/scout.py has no spending cap.",
             "Ask Claude Code to add MAX_BUDGET_USD = 0.25 and pass it as max_budget_usd.")
    if cap > 1:
        fail(f"The spending cap is ${cap:.2f}, more than $1.00 per run.", "Ask Claude Code to lower MAX_BUDGET_USD.")
    return f"build/scout.py loads, uses the Agent SDK, and has a ${cap:.2f} spending cap"


def step3() -> str:
    _, source = load_scout()
    instructions = BUILD / "instructions.md"
    if not instructions.exists() or not instructions.read_text(encoding="utf-8").strip():
        fail("build/instructions.md doesn't exist yet (or is empty).", "Paste the step 3 prompt into Claude Code.")
    if "instructions.md" not in source:
        fail("build/scout.py doesn't read instructions.md.", "Ask Claude Code to add build/instructions.md to the agent's system prompt.")
    return "build/instructions.md exists and build/scout.py reads it"


def step4() -> str:
    module, _ = load_scout()
    from tools import sample_board
    tools = get_tools(module, sample_board())
    need(tools, "list_companies", "search_jobs", step=4)
    text, _ = call(tools["list_companies"], {})
    if "sample:acme-robotics" not in text:
        fail("list_companies doesn't list the sample companies.", "Ask Claude Code to make list_companies show board.companies.")
    text, error = call(tools["search_jobs"], {"company": "sample:acme-robotics", "keywords": ["intern"]})
    if error or "Software Engineering Intern" not in text:
        fail("search_jobs didn't find the sample intern roles at Acme Robotics.",
             "Ask Claude Code: \"search_jobs should use board.get_jobs and matches_keywords from tools.py.\"")
    if "Senior Robotics Engineer" in text:
        fail("search_jobs returned a role that doesn't match the keywords.", "Ask Claude Code to filter titles with matches_keywords.")
    return "search_jobs finds the 2 intern roles at Acme Robotics (sample) and skips the senior role"


def step5() -> str:
    module, _ = load_scout()
    from tools import sample_board
    tools = get_tools(module, sample_board())
    need(tools, "get_job_details", "skip_job", "save_match", step=5)
    columns = list(getattr(module, "CSV_COLUMNS", []))
    if [c for c in STANDARD_COLUMNS if c not in columns]:
        fail("CSV_COLUMNS is missing some of the standard jobs.csv columns.",
             "Ask Claude Code to use the same CSV_COLUMNS as finished/scout.py (you can add more).")
    with temp_output(module) as output:
        call(tools["search_jobs"], {"company": "sample:acme-robotics", "keywords": ["intern"]})
        text, error = call(tools["get_job_details"], {"company": "sample:acme-robotics", "job_id": "101"})
        if error or "$38/hour" not in text:
            fail("get_job_details didn't return the job description.", "Ask Claude Code to use board.get_description from tools.py.")
        call(tools["skip_job"], {"company": "sample:acme-robotics", "title": "Hardware Engineering Intern", "reason": "check"})
        call(tools["save_match"], save_args("sample:acme-robotics", "101"))
        header, rows = read_rows(output)
    if not rows:
        fail("save_match didn't write a row to jobs.csv.", "Ask Claude Code: \"save_match should write the match to OUTPUT (build/jobs.csv).\"")
    if header[: len(STANDARD_COLUMNS)] != STANDARD_COLUMNS and set(STANDARD_COLUMNS) - set(header):
        fail("jobs.csv doesn't have the standard columns.", "Ask Claude Code to write jobs.csv with CSV_COLUMNS as the header.")
    if rows[0].get("link") != "https://example.com/sample/acme-robotics/101":
        fail("The saved match doesn't have the job's real link.", "Ask Claude Code to fill in the link from the job board, not from the agent.")
    return "get_job_details reads a job, and save_match writes it to jobs.csv with the right link"


def step6() -> str:
    module, source = load_scout()
    from tools import SAMPLE_FILE, JobBoard, sample_board
    rules = getattr(module, "RULES", "")
    if not rules or "invent" not in rules.lower() or "resume" not in rules.lower():
        fail("RULES doesn't tell the agent to never invent resume experience.", "Paste the step 6 prompt into Claude Code.")
    if source.count("RULES") < 2:   # defined once, used at least once
        fail("RULES isn't sent to the agent.", "Ask Claude Code to put RULES at the start of the system prompt.")

    tools = get_tools(module, sample_board())
    with temp_output(module) as output:
        # Job 301 is real, but search_jobs never returned it in this run, so it must be refused.
        call(tools["save_match"], save_args("sample:bluebird-labs", "301"))
        call(tools["save_match"], save_args("sample:acme-robotics", "999"))   # a job that doesn't exist
        _, rows = read_rows(output)
    if rows:
        fail("save_match saved a job that search_jobs never returned (a made-up job).",
             "Paste the step 6 prompt into Claude Code (only save jobs the tools returned).")

    for name in ("MAX_COMPANIES", "MAX_MATCHES"):
        if not isinstance(getattr(module, name, None), int):
            fail(f"build/scout.py has no {name} limit.", "Paste the step 6 prompt into Claude Code.")
    limit, max_matches = module.MAX_COMPANIES, module.MAX_MATCHES

    keys = [f"sample:company-{n}" for n in range(limit + 1)]
    board = JobBoard({k: {"key": k, "board": "sample", "token": k, "label": k} for k in keys}, offline_source=SAMPLE_FILE)
    board.saved = {k: {"label": k, "jobs": [{"id": "1", "title": "Intern", "location": "", "url": f"https://example.com/{k}", "description": "x"}]} for k in keys}
    tools = get_tools(module, board)
    results = [call(tools["search_jobs"], {"company": k, "keywords": ["intern"]}) for k in keys]
    last_text, last_error = results[-1]
    if not (last_error or "limit" in last_text.lower()):
        fail(f"search_jobs let the agent check more than {limit} companies.", "Ask Claude Code to make search_jobs stop at MAX_COMPANIES.")

    jobs = [{"id": str(n), "title": f"Intern {n}", "location": "", "url": f"https://example.com/job/{n}", "description": "x"} for n in range(max_matches + 1)]
    board = JobBoard({"sample:big": {"key": "sample:big", "board": "sample", "token": "big", "label": "Big"}}, offline_source=SAMPLE_FILE)
    board.saved = {"sample:big": {"label": "Big", "jobs": jobs}}
    tools = get_tools(module, board)
    with temp_output(module) as output:
        call(tools["search_jobs"], {"company": "sample:big", "keywords": ["intern"]})
        for job in jobs:
            call(tools["save_match"], save_args("sample:big", job["id"]))
        _, rows = read_rows(output)
    if len(rows) > max_matches:
        fail(f"save_match saved more than {max_matches} matches in one run.", "Ask Claude Code to make save_match stop at MAX_MATCHES.")
    return (f"made-up jobs are rejected, limits are {limit} companies and {max_matches} matches, "
            f"spending cap ${module.MAX_BUDGET_USD:.2f}, and RULES ban invented experience")


def step7() -> str:
    module, source = load_scout()
    if "real_board" not in source:
        fail("build/scout.py doesn't use the real job boards yet.", "Paste the step 7 prompt into Claude Code.")
    with tempfile.TemporaryDirectory() as folder:   # --help never starts the agent
        help_text = subprocess.run([sys.executable, str(SCOUT), "--help"], capture_output=True, text=True, cwd=folder).stdout
    for flag in ("--test", "--offline"):
        if flag not in help_text:
            fail(f"build/scout.py has no {flag} option.", "Paste the step 7 prompt into Claude Code.")
    from tools import CACHE_FILE, fetch_live, load_companies, COMPANIES_FILE, real_board
    if not CACHE_FILE.exists():
        fail("data/cached_jobs.json is missing.", f"Run  {PY} scripts/prep.py  on good Wi-Fi to make it.")
    tools = get_tools(module, real_board(offline=True))
    text, _ = call(tools["list_companies"], {})
    count = len(load_companies(COMPANIES_FILE))
    first = next(iter(load_companies(COMPANIES_FILE)))
    if first not in text:
        fail("list_companies doesn't show the companies in data/companies.txt.", "Ask Claude Code to use real_board() from tools.py.")
    text, error = call(tools["search_jobs"], {"company": first, "keywords": ["intern", "co-op", "new grad"]})
    if error:
        fail(f"search_jobs couldn't read the saved copy for {first}.", f"Run  {PY} scripts/prep.py  to refresh data/cached_jobs.json.")
    try:
        fetch_live(load_companies(COMPANIES_FILE)[first])
        live = "live job boards are reachable"
    except Exception:
        live = "live job boards aren't reachable right now, but the saved copy works"
    return f"--test and --offline options are there, {count} real companies are listed, {live}"


def history_check(module) -> str:
    """Two runs in a row: the first run's match (and its status) must survive the second run."""
    from tools import sample_board
    with temp_output(module) as output:
        tools = get_tools(module, sample_board())
        call(tools["search_jobs"], {"company": "sample:acme-robotics", "keywords": ["intern"]})
        call(tools["save_match"], save_args("sample:acme-robotics", "101"))
        header, rows = read_rows(output)
        has_status = "status" in header
        if has_status and rows:
            rows[0]["status"] = "applied"
            with output.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=header)
                writer.writeheader()
                writer.writerows(rows)
        tools = get_tools(module, sample_board())        # a new run
        call(tools["search_jobs"], {"company": "sample:northwind-health", "keywords": ["intern"]})
        call(tools["save_match"], save_args("sample:northwind-health", "201"))
        _, rows = read_rows(output)
    links = [row.get("link") for row in rows]
    if "https://example.com/sample/acme-robotics/101" not in links or len(rows) < 2:
        fail("A new run erased the matches from the run before.",
             "Ask Claude Code: \"Keep my old matches in build/jobs.csv when the scout runs again.\"")
    if has_status:
        old = next(row for row in rows if row.get("link") == "https://example.com/sample/acme-robotics/101")
        if old.get("status") != "applied":
            fail("A new run reset the status of an old match.", "Ask Claude Code to keep each match's status when it saves new ones.")
        return "old matches and their status survive a new run"
    return "old matches survive a new run"


def step8() -> str:
    module, _ = load_scout()
    done = []
    if "status" in getattr(module, "CSV_COLUMNS", []):
        done.append(history_check(module))
    report = BUILD / "report.py"
    if report.exists():
        with tempfile.TemporaryDirectory() as folder:
            shutil.copy(report, folder)
            header = list(getattr(module, "CSV_COLUMNS", STANDARD_COLUMNS))
            with (Path(folder) / "jobs.csv").open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=header)
                writer.writeheader()
                writer.writerow({c: ("8" if c == "fit" else "https://example.com" if c == "link" else "check") for c in header})
            ran = subprocess.run([sys.executable, "report.py"], cwd=folder, capture_output=True, text=True)
            if ran.returncode != 0 or not (Path(folder) / "report.html").exists():
                fail("build/report.py didn't make report.html from jobs.csv.", "Ask Claude Code to fix build/report.py.")
        done.append("report.py turns jobs.csv into report.html")
    sys.path.insert(0, str(BUILD))
    from tools import COMPANIES_FILE, load_companies
    lines = [l.split("#")[0].strip() for l in COMPANIES_FILE.read_text(encoding="utf-8").splitlines()]
    bad = [l for l in lines if l and l not in load_companies(COMPANIES_FILE)]
    if bad:
        fail(f"These lines in data/companies.txt aren't in the right format: {', '.join(bad[:3])}",
             "Each line must look like  greenhouse:company  or  lever:company")
    done.append(f"{len(load_companies(COMPANIES_FILE))} companies in data/companies.txt are in the right format")
    return "; ".join(done)


def step9() -> str:
    module, _ = load_scout()
    kept = history_check(module)
    script = BUILD / ("run_weekly.bat" if IS_WINDOWS else "run_weekly.sh")
    if not script.exists():
        fail(f"build/{script.name} doesn't exist yet.", "Paste the step 9 prompt into Claude Code.")
    if "build" not in script.read_text(encoding="utf-8") or "scout.py" not in script.read_text(encoding="utf-8"):
        fail(f"build/{script.name} doesn't run build/scout.py.", "Ask Claude Code to fix it.")
    if IS_WINDOWS:
        found = subprocess.run(["schtasks", "/query", "/tn", WINDOWS_TASK], capture_output=True, text=True).returncode == 0
        if not found:
            fail(f"There's no scheduled task called \"{WINDOWS_TASK}\".", "Paste the step 9 prompt into Claude Code.")
        return f"{kept}; the \"{WINDOWS_TASK}\" task is scheduled"
    if platform.system() == "Darwin":
        home = Path.home()
        if any(ROOT.is_relative_to(home / name) for name in ("Downloads", "Desktop", "Documents")):
            fail("The project is in Downloads, Desktop or Documents. Macs block scheduled runs from reading those folders.",
                 "Move the project folder to your home folder (e.g. ~/job-scout), reopen it in Claude Code, then redo step 9.")
        if not os.access(script, os.X_OK):
            fail("build/run_weekly.sh isn't allowed to run.", "Ask Claude Code to run  chmod +x build/run_weekly.sh")
        if not LAUNCH_AGENT.exists():
            fail(f"The weekly schedule file isn't installed ({LAUNCH_AGENT.name}).", "Paste the step 9 prompt into Claude Code.")
        import plistlib
        with LAUNCH_AGENT.open("rb") as file:
            program = plistlib.load(file).get("ProgramArguments", [])
        if script.resolve() not in [Path(arg).resolve() for arg in program]:
            fail("The weekly schedule points at a different folder (did you move the project?).",
                 "Paste the step 9 prompt into Claude Code again to update it.")
        loaded = "com.internship-scout.weekly" in subprocess.run(["launchctl", "list"], capture_output=True, text=True).stdout
        if not loaded:
            fail("The weekly schedule is saved but not turned on.",
                 f"Run  launchctl load ~/Library/LaunchAgents/{LAUNCH_AGENT.name}")
        return f"{kept}; the weekly run is scheduled"
    return f"{kept}; build/run_weekly.sh exists (set up the schedule with cron on Linux)"


STEPS = {1: step1, 2: step2, 3: step3, 4: step4, 5: step5, 6: step6, 7: step7, 8: step8, 9: step9}
NAMES = {1: "Setup", 2: "The brain", 3: "Instructions", 4: "The first tool", 5: "More tools",
         6: "Guardrails", 7: "The real run", 8: "Make it yours", 9: "Run it every week"}


def main() -> int:
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or int(sys.argv[1]) not in STEPS:
        print(f"Which step should I check? For example:  {PY} scripts/check.py 4   (steps 1 to 9)")
        return 2
    target = int(sys.argv[1])
    print(f"Checking steps 1 to {target}\n" if target > 1 else "Checking step 1\n")
    for number in range(1, target + 1):
        try:
            message = STEPS[number]()
        except StepFailed as err:
            print(f"  ✗ Step {number} ({NAMES[number]}): {err.problem}")
            print(f"    Fix: {err.fix}")
            print(f"\nStep {target} isn't finished yet. Fix step {number} first, then run this check again.")
            return 1
        print(f"  ✓ Step {number} ({NAMES[number]}): {message}")
    if target == 1:
        nxt = "Setup is done."
    elif target < 9:
        nxt = f"Next: step {target + 1} (its prompt is in README.md)."
    else:
        nxt = "You're done. Your scout runs every week."
    print(f"\n✓ Step {target} passed. {nxt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
