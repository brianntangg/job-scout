"""Internship Scout: an AI agent that finds open roles that fit your resume.

The 4 parts of this agent:
  Brain        Claude, running in a loop through the Claude Agent SDK
  Instructions instructions.md (what you want) + RULES below (always on)
  Tools        list_companies, search_jobs, get_job_details, skip_job, save_match
  Context      your resume

Run:  python scout.py            (uses resume.pdf, or the sample resume)
      python scout.py --test     (quick check with made-up sample jobs)
      python scout.py --offline  (use saved listings instead of the live job boards)
"""

from __future__ import annotations

import argparse
import asyncio
import csv
import os
import sys
from pathlib import Path

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    create_sdk_mcp_server,
    tool,
)

from tools import CACHE_FILE, SAMPLE_FILE, JobBoard, load_companies, load_offline, matches_keywords

HERE = Path(__file__).parent
OUTPUT = HERE / "jobs.csv"
CSV_COLUMNS = ["fit", "role", "company", "location", "why_it_fits", "gap", "resume_bullet_1", "resume_bullet_2", "link"]

MAX_COMPANIES = 12      # companies checked per run
MAX_MATCHES = 10        # matches saved per run
MAX_BUDGET_USD = 1.00   # hard spending cap per run

RULES = """\
You are the Internship Scout, an agent that finds open job postings that fit a student's resume.

How you work:
1. Read the student's resume with the Read tool.
2. Call list_companies, then choose the companies most relevant to the resume and the student's instructions.
3. For each company, call search_jobs with keywords that fit the instructions (for internships, use "intern" and "co-op").
4. For promising titles, call get_job_details and decide whether the role is a real fit.
5. Call save_match for good fits and skip_job (with a short reason) for roles you looked at and rejected.
6. Stop when you have saved the number of matches the student asked for, or when the tools say you've hit a limit.

Rules you must always follow:
- Only save jobs returned by search_jobs. Never invent a company, role or link.
- Resume bullets must only reword experience that is actually on the resume. Never invent skills, titles or numbers.
- Fit scores are 1 to 10. Be honest: a stretch role is a 5, not an 8.
- Never apply to jobs or contact anyone. You only suggest.
- Keep your own messages short. The student watches your progress in the terminal.
"""


def load_env() -> None:
    """Read KEY=value lines from .env into the environment."""
    env_file = HERE / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() and not key.strip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def log(label: str, message: str) -> None:
    print(f"{label:<6}{message}", flush=True)


def build_tools(board: JobBoard, max_matches: int):
    """Create the agent's tools. They share this run's state."""
    state = {"checked": set(), "seen": {}, "matches": []}

    def text(message: str, error: bool = False) -> dict:
        result = {"content": [{"type": "text", "text": message}]}
        if error:
            result["is_error"] = True
        return result

    @tool("list_companies", "List the companies whose job boards you can search.", {})
    async def list_companies(args):
        lines = [f"{key}  ({info['label']})" for key, info in board.companies.items()]
        return text("Companies (use the part before the space as the company key):\n" + "\n".join(lines))

    @tool(
        "search_jobs",
        "Search one company's open jobs. Returns job titles whose title contains any keyword.",
        {
            "type": "object",
            "properties": {
                "company": {"type": "string", "description": "Company key from list_companies, e.g. greenhouse:stripe"},
                "keywords": {"type": "array", "items": {"type": "string"}, "description": "Title keywords, e.g. [\"intern\", \"co-op\"]"},
            },
            "required": ["company", "keywords"],
        },
    )
    async def search_jobs(args):
        key = args["company"]
        if key not in board.companies:
            return text(f"Unknown company '{key}'. Use a key from list_companies.", error=True)
        if key not in state["checked"] and len(state["checked"]) >= MAX_COMPANIES:
            return text(f"Limit reached: {MAX_COMPANIES} companies per run. Finish up with what you have.", error=True)
        try:
            jobs, source = board.get_jobs(key)
        except Exception as err:
            log("ERROR", f"{board.companies[key]['label']}: {err}")
            return text(str(err), error=True)
        state["checked"].add(key)
        found = [job for job in jobs if matches_keywords(job["title"], args.get("keywords") or ["intern"])]
        for job in found:
            state["seen"][(key, job["id"])] = job
        note = "" if source in ("live", "already loaded") else f" ({source})"
        log("CHECK", f"{board.companies[key]['label']}: {len(jobs)} open roles, {len(found)} match your keywords{note}")
        if not found:
            return text(f"No titles at {key} matched {args.get('keywords')}.")
        rows = [f"{job['id']} | {job['title']} | {job['location']}" for job in found[:20]]
        extra = f"\n(+{len(found) - 20} more not shown)" if len(found) > 20 else ""
        return text("job_id | title | location\n" + "\n".join(rows) + extra)

    @tool(
        "get_job_details",
        "Read the full description of one job found with search_jobs.",
        {"company": str, "job_id": str},
    )
    async def get_job_details(args):
        job = state["seen"].get((args["company"], str(args["job_id"])))
        if not job:
            return text("Unknown job. Only use job_ids returned by search_jobs.", error=True)
        try:
            description = board.get_description(args["company"], job)
        except Exception as err:
            return text(f"Couldn't load the description: {err}", error=True)
        log("READ", f"{job['title']}")
        return text(f"{job['title']} | {job['location']}\n\n{description}")

    @tool(
        "skip_job",
        "Record a role you looked at and decided is not a fit.",
        {"company": str, "title": str, "reason": str},
    )
    async def skip_job(args):
        log("SKIP", f"{args['title']}: {args['reason']}")
        return text("Noted.")

    @tool(
        "save_match",
        "Save a job that fits the student. The link is filled in automatically from the job board.",
        {
            "type": "object",
            "properties": {
                "company": {"type": "string"},
                "job_id": {"type": "string"},
                "fit": {"type": "integer", "minimum": 1, "maximum": 10},
                "why_it_fits": {"type": "string", "description": "One sentence."},
                "gap": {"type": "string", "description": "One thing to work on for this role."},
                "resume_bullet_1": {"type": "string", "description": "Reworded from the real resume only."},
                "resume_bullet_2": {"type": "string", "description": "Reworded from the real resume only."},
            },
            "required": ["company", "job_id", "fit", "why_it_fits", "gap", "resume_bullet_1", "resume_bullet_2"],
        },
    )
    async def save_match(args):
        key, job_id = args["company"], str(args["job_id"])
        job = state["seen"].get((key, job_id))
        if not job:
            return text("Rejected: that job wasn't returned by search_jobs. Only save real listings.", error=True)
        if any(m["link"] == job["url"] for m in state["matches"]):
            return text("Already saved.")
        if len(state["matches"]) >= max_matches:
            return text(f"Limit reached: {max_matches} matches. Stop and summarize.", error=True)
        fit = max(1, min(10, int(args["fit"])))
        state["matches"].append({
            "fit": fit,
            "role": job["title"],
            "company": board.companies[key]["label"],
            "location": job["location"],
            "why_it_fits": args["why_it_fits"],
            "gap": args["gap"],
            "resume_bullet_1": args["resume_bullet_1"],
            "resume_bullet_2": args["resume_bullet_2"],
            "link": job["url"],
        })
        write_csv(state["matches"])
        log("SAVE", f"{job['title']} at {board.companies[key]['label']} · fit {fit}/10")
        return text(f"Saved ({len(state['matches'])} so far).")

    tools = [list_companies, search_jobs, get_job_details, skip_job, save_match]
    return tools, state


def write_csv(matches: list[dict]) -> None:
    ordered = sorted(matches, key=lambda m: m["fit"], reverse=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(ordered)


def find_resume(requested: str | None, test: bool) -> Path:
    if test:
        return HERE / "sample_resume.pdf"
    if requested:
        return Path(requested).resolve()
    for name in ("resume.pdf", "resume.txt", "resume.md"):
        if (HERE / name).exists():
            return HERE / name
    log("NOTE", "No resume.pdf found, so using sample_resume.pdf. Add yours as resume.pdf.")
    return HERE / "sample_resume.pdf"


async def run(args) -> int:
    load_env()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("No API key found. Add a line like ANTHROPIC_API_KEY=sk-ant-... to a file named .env in this folder.")
        return 1

    if args.test:
        saved = load_offline(SAMPLE_FILE)
        companies = {key: {"key": key, "board": "sample", "token": key, "label": info["label"]} for key, info in saved.items()}
        board = JobBoard(companies, offline_source=SAMPLE_FILE)
        instructions = "Find 2 software engineering or data internships. This is a quick test with made-up sample jobs."
        max_matches = 2
        log("TEST", "Quick test with made-up sample jobs (not real postings).")
    else:
        companies = load_companies(HERE / "companies.txt")
        board = JobBoard(companies, offline_source=CACHE_FILE if args.offline else None)
        instructions = (HERE / "instructions.md").read_text(encoding="utf-8")
        max_matches = MAX_MATCHES
        if args.offline:
            log("NOTE", "Offline mode: using saved listings from cached_jobs.json.")

    resume = find_resume(args.resume, args.test)
    if not resume.exists():
        print(f"Can't find your resume at {resume}.")
        return 1

    tools, state = build_tools(board, max_matches)
    server = create_sdk_mcp_server(name="scout", tools=tools)
    options = ClaudeAgentOptions(
        system_prompt=RULES + "\n\nThe student's instructions:\n" + instructions,
        mcp_servers={"scout": server},
        tools=["Read"],
        allowed_tools=["Read"] + [f"mcp__scout__{t.name}" for t in tools],
        permission_mode="dontAsk",
        setting_sources=[],
        cwd=str(HERE),
        model=os.environ.get("SCOUT_MODEL", "sonnet"),
        max_turns=60,
        max_budget_usd=MAX_BUDGET_USD,
    )

    if OUTPUT.exists():
        OUTPUT.unlink()
    log("READ", resume.name)
    prompt = f"My resume is at {resume}. Find matches following my instructions."

    async with ClaudeSDKClient(options=options) as client:
        await client.query(prompt)
        async for message in client.receive_response():
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock) and block.text.strip():
                        log("THINK", block.text.strip().splitlines()[0][:110])
            elif isinstance(message, ResultMessage):
                cost = f" · cost ${message.total_cost_usd:.2f}" if message.total_cost_usd else ""
                if message.is_error:
                    reason = (message.result or message.subtype or "unknown error").splitlines()[0]
                    log("STOP", f"The agent stopped early: {reason}")
                    if message.api_error_status in (401, 403) or "auth" in reason.lower():
                        log("HINT", "Check the API key in your .env file.")
                    elif message.subtype == "error_max_budget_usd":
                        log("HINT", f"This run hit the ${MAX_BUDGET_USD:.2f} spending cap in scout.py.")
                matches = state["matches"]
                log("DONE", f"{len(matches)} matches saved to jobs.csv · {len(state['checked'])} companies checked{cost}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Find open roles that fit your resume.")
    parser.add_argument("--test", action="store_true", help="quick check with made-up sample jobs")
    parser.add_argument("--offline", action="store_true", help="use saved listings instead of live job boards")
    parser.add_argument("--resume", help="path to your resume (PDF or text)")
    sys.exit(asyncio.run(run(parser.parse_args())))


if __name__ == "__main__":
    main()
