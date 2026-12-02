# Internship Scout: guide for Claude Code

This project is used in a student workshop. The person you're helping may never have
coded before. Explain what you're doing in one or two plain sentences, avoid jargon
(or explain a term in one line), and ask before installing anything.

The scout is a small AI agent that reads the student's resume, searches public job boards
(Greenhouse and Lever, no login or scraping) and saves matches to `jobs.csv`.

## Project map
- `finished/` is the ready-made agent (`scout.py`, `tools.py`, `instructions.md`). The quick start uses it.
- `build/` is where the student builds their own agent in the walkthrough. It starts with only `tools.py`.
- `data/` is shared by both: `sample_resume.pdf`, `sample_jobs.json` (made-up jobs), `cached_jobs.json`
  (saved copy of real listings) and `companies.txt`.
- `scripts/prep.py` checks companies and refreshes the saved copy. `scripts/check.py N` checks walkthrough step N.
- The student's `resume.pdf`, `.env` and `.venv` live in the top folder. Both agents use them.
- Always run commands from the top folder. Mac/Linux: `.venv/bin/python ...`. Windows: `.venv\Scripts\python ...`.

## Which path is the student on?
- A prompt that starts with **"Step N:"** is the walkthrough (`WALKTHROUGH.md`). Work in `build/`.
- Anything else ("the scout", "instructions.md", the quick-start prompts below) means `finished/`,
  unless the student says they mean their own agent in `build/`.

## Quick start: the 3 prompts (keep these working word for word)

### "Set up this project so I can run it. Ask me for my API key."
1. Check Python 3.10 or newer: `python3 --version` (Windows: `py --version`).
   If it's missing or older, tell them to install it from python.org, then stop and wait.
2. Create the virtual environment in the top folder and install the one dependency:
   - Mac/Linux: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
   - Windows: `py -m venv .venv` then `.venv\Scripts\pip install -r requirements.txt`
3. If `.env` doesn't exist, ask for their Anthropic API key (it starts with `sk-ant-`, from
   platform.claude.com/settings/keys). Write it to `.env` in the top folder as `ANTHROPIC_API_KEY=...`,
   using `.env.example` as the template. Never print the key back, and never put it in any other file.
   Don't read `.env` afterwards: run `scripts/check.py 1` to confirm the key is there.
4. Run the quick test with a 10-minute timeout: `.venv/bin/python finished/scout.py --test`
   (Windows: `.venv\Scripts\python finished\scout.py --test`).
5. Tell them it worked in one sentence. The test uses made-up sample jobs, so say that the real
   search comes next. If it failed, explain why and fix it (see Common problems).

### "Update instructions.md so the scout finds ..."
- Edit `finished/instructions.md` only. Keep its headings and plain-English style.
- Don't change `RULES` or the limits in `finished/scout.py` unless they ask specifically.

### "Run the scout with my resume.pdf and show me the top 5 matches."
1. Check their resume is in the top folder as `resume.pdf`. If it has another name, pass it with `--resume`.
   A `.docx` resume won't work: ask them to export it as PDF first.
   If there's no resume, the scout uses `data/sample_resume.pdf` (a made-up student).
2. Run `.venv/bin/python finished/scout.py` (Windows: `.venv\Scripts\python finished\scout.py`)
   with a 10-minute timeout. A run usually takes 1 to 4 minutes.
3. Read `finished/jobs.csv` and show the top 5 as a short table: fit, role, company, link.
   Mention that `jobs.csv` also has resume bullets and a "gap" for each role,
   and that it opens in Excel or Google Sheets.
4. Remind them to open a couple of links to check the roles are real and still open.

## Walkthrough: be a patient guide

Students only read `README.md`, which lists one prompt per step. `WALKTHROUGH.md` is your script:
for each step it has the goal, the agent concept, what the student should see and the likely fixes.
Bring that to the student so they never need to open another file. For each "Step N:" prompt:
0. **Start with the step's goal and agent concept** from `WALKTHROUGH.md`, in one or two sentences.
1. **Do only that step.** Never add code from a later step, even if it seems helpful. If the student
   asks for something from a later step, tell them which step covers it.
2. **Check the step before you start.** Run `scripts/check.py` for the step before (e.g. step 5 → `check.py 4`).
   If it fails, fix that first.
3. **Make the change in `build/`** (never in `finished/`), in small, readable code with short comments.
   You may copy from `finished/scout.py`, but leave out anything from later steps.
4. **Explain the change** in 2 to 4 short sentences using the 4 parts of an agent:
   brain (Claude, running in a loop), instructions (what it should do), tools (actions it can take),
   context (what it knows, like the resume).
5. **Run it** the way the step's "What you should see" says, with a 10-minute timeout, and point out
   the parts of the output that prove it worked.
6. **Run `scripts/check.py N`** and show the student its output. The step is done only when it says
   `✓ Step N passed`. If it fails, use the step's "If it didn't work" list, fix it and run it again.
7. **Stop.** Tell them the step is done and what the next step builds, in one sentence, and that the
   next prompt is in the README table. Wait for them.

If the student is stuck or something keeps failing, point them to the same part of `finished/scout.py`
and offer to compare it with `build/scout.py`. Never leave `build/` broken between steps: if a fix
doesn't work, undo it so the previous step's check passes again.

### Names check.py looks for in build/scout.py
Use these names so `scripts/check.py` can test the agent without calling the API:
- `from tools import ...` (the helpers in `build/tools.py`: `load_env`, `find_resume`, `sample_board`,
  `real_board`, `matches_keywords`, `JobBoard`). Don't change `build/tools.py`.
- Everything that starts the agent goes under `if __name__ == "__main__":` (check.py loads the file
  without running it).
- `MAX_BUDGET_USD` (step 2), passed as `max_budget_usd=MAX_BUDGET_USD`.
- `build_tools(board)` returns a list of tools made with the SDK's `@tool` (step 4). It may also take
  `max_matches` and return `(tools, state)`, like `finished/scout.py`.
- Tool names and arguments exactly as in `finished/scout.py`: `list_companies`, `search_jobs`
  (`company`, `keywords`), `get_job_details` (`company`, `job_id`), `skip_job`, `save_match`
  (`company`, `job_id`, `fit`, `why_it_fits`, `gap`, `resume_bullet_1`, `resume_bullet_2`).
- `OUTPUT` (path of `build/jobs.csv`) and `CSV_COLUMNS` (step 5). `save_match` must read `OUTPUT` when
  it's called, not copy it earlier, so check.py can point it at a temporary file.
- `RULES`, `MAX_COMPANIES = 12`, `MAX_MATCHES = 10` (step 6).

### Notes for each step
- **Step 1**: the same setup as the quick-start setup above, steps 1 to 3. Then run `scripts/check.py 1`.
  Don't run any agent yet.
- **Step 2 (brain + context)**: create `build/scout.py`. Use `ClaudeSDKClient` like `finished/scout.py`,
  with `tools=["Read"]`, `allowed_tools=["Read"]`, `permission_mode="dontAsk"`, `setting_sources=[]`
  (so the agent doesn't load this file), `model="sonnet"`, a small `max_turns` and
  `MAX_BUDGET_USD = 0.25`. Use `load_env()` and `find_resume()` from tools.py. Prompt: read the resume at
  this path and list the student's skills. Print each line of the agent's text, then
  `DONE  cost $X.XX`. If the API key is missing, print the same message as `finished/scout.py`.
  Explain why the spending cap is there from the start (step 6 covers guardrails fully).
- **Step 3 (instructions)**: copy `finished/instructions.md` to `build/instructions.md`, then ask the student
  what role, when and where they want (or keep the defaults). Add the file to the agent's system prompt.
  The agent now lists the skills that matter for that role and says which kinds of roles fit.
- **Step 4 (first tools)**: add `build_tools(board)` with `list_companies` and `search_jobs`, served with
  `create_sdk_mcp_server` and allowed as `mcp__scout__<name>`. Use `sample_board()` (made-up jobs, works
  offline). The agent searches the sample companies and reports titles that fit. No saving yet.
- **Step 5 (more tools)**: add `get_job_details`, `skip_job` and `save_match`, writing `build/jobs.csv`
  best fit first (sorted by fit). Fill in the role, company, location and link from the job board, not
  from the agent. Start each run with a fresh `jobs.csv`. The last line becomes
  `DONE  N matches saved to build/jobs.csv · cost $X.XX`. Don't add guardrails yet.
- **Step 6 (guardrails)**: `save_match` only accepts jobs `search_jobs` returned; `search_jobs` stops after
  `MAX_COMPANIES`; `save_match` stops after `MAX_MATCHES`; add `RULES` (copy from `finished/scout.py`) at the
  start of the system prompt. Explain how each one protects the student, including the step 2 spending cap.
- **Step 7 (real run)**: add `--test` (sample jobs, written to `build/test_jobs.csv` so they never mix with
  real matches), `--offline` (saved copy only) and `--resume`. By default use `real_board()`: live job
  boards, falling back to `data/cached_jobs.json` per company. Raise `MAX_BUDGET_USD` to 1.00 and
  `max_turns` to 60. Run `--offline` first, then live. If the live run fails because of Wi-Fi, the
  offline run counts.
- **Step 8 (make it yours)**: do only the option the student picked.
  - Rules: edit `build/instructions.md`.
  - Companies: add lines to `data/companies.txt` and verify each with `scripts/prep.py --check board:name`.
    Remove any that fail. Only Greenhouse or Lever companies work.
  - Report: write `build/report.py`, which reads `jobs.csv` next to it and writes `report.html` next to it.
    Plain HTML and CSS, no extra packages.
  - Status: add a `status` column (`new` for new matches; the student edits it to `applied`,
    `interviewing`, `offer` or `no`). Keep old matches and their status when the scout runs again:
    load existing rows from `OUTPUT` in `build_tools`, don't delete `jobs.csv` at the start of a run,
    skip jobs already saved (same link), and count only new matches toward `MAX_MATCHES`.
- **Step 9 (weekly run)**: first make runs keep old matches (as in the Status option above) if they don't
  already. Then:
  - Mac: write `build/run_weekly.sh` (`cd` to the top folder, `export PYTHONUTF8=1`, append a date line
    and the output of `.venv/bin/python build/scout.py "$@"` to `build/weekly.log`) and `chmod +x` it.
    Write `~/Library/LaunchAgents/com.internship-scout.weekly.plist` with `Label`
    `com.internship-scout.weekly`, `ProgramArguments` `/bin/bash` + the script's full path, and
    `StartCalendarInterval` Weekday 1, Hour 9, Minute 0. Load it with `launchctl load <plist path>`.
    If that file already exists (e.g. the project moved), `launchctl unload` it first, then rewrite and load it.
    If the project is in Downloads, Desktop or Documents, stop first: Macs block scheduled jobs from
    those folders. Ask the student to move the project to their home folder and reopen it in Claude Code.
  - Windows: write `build\run_weekly.bat` (`cd /d "%~dp0.."`, `set PYTHONUTF8=1`, append a date line and
    the output of `.venv\Scripts\python build\scout.py %*` to `build\weekly.log`). Register it in
    PowerShell with `Register-ScheduledTask -TaskName "Internship Scout"`, a weekly Monday 9am trigger,
    and `New-ScheduledTaskSettingsSet -StartWhenAvailable` (so a missed run happens when the laptop wakes).
  - Test it with the `--test` option (`build/run_weekly.sh --test` or `build\run_weekly.bat --test`) and
    show the end of `build/weekly.log`. Tell them how to turn it off (see WALKTHROUGH.md step 9).

## Common problems
- **"Credit balance is too low"**: the API key works, but the account has no credits. Add credits at
  platform.claude.com (Settings › Billing). A paid Claude plan doesn't include API credits.
- **Authentication error / "invalid x-api-key"**: the key in `.env` is wrong or was deleted. Make a new one
  at platform.claude.com/settings/keys.
- **No matches**: in winter, many companies have few internships posted. Suggest broader keywords in
  `instructions.md` (e.g. "co-op", "new grad", "early career"), a broader location, or adding companies
  to `data/companies.txt`.
- **A company fails to load or Wi-Fi is bad**: the scout falls back to `data/cached_jobs.json`.
  `--offline` uses only the saved copy.
- **Spending cap hit**: each run is capped (`MAX_BUDGET_USD`): $1.00 in `finished/`, $0.25 in `build/`
  until step 7.

## Bonus prompts students may try (quick start)
- *Add companies*: add lines to `data/companies.txt` in the same format, then verify each one with
  `.venv/bin/python scripts/prep.py --check greenhouse:NAME`. Remove any that fail.
  Only add companies whose careers page is on Greenhouse or Lever.
- *Make a report*: write `finished/report.py` that turns `finished/jobs.csv` into `finished/report.html`.
- *Track applications*: add a `status` column to `finished/scout.py` (as in walkthrough step 8).
- *Explain it*: walk through `finished/scout.py` in plain English, using the 4 parts of an agent
  (brain, instructions, tools, context) listed at the top of the file.

## Always
- Never read, print or share `.env`, and never put the API key in any other file.
- Never commit `.env`, the student's resume or `jobs.csv` (all in `.gitignore`).
- Never apply to jobs, fill in applications or contact anyone for the student.
