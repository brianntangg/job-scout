# Build your own Internship Scout

> **Students: you don't need to read this file.** The prompts are in `README.md`, and Claude Code
> uses this file to explain each step, check it worked and fix problems. Read on if you're curious.

In this walkthrough you build an AI agent, one small step at a time. By the end it reads your
resume, searches real company job boards, saves the internships that fit to a spreadsheet,
and runs by itself every week.

You don't need to know how to code. Claude Code writes the code. Your job is to paste one
prompt per step, read what changed, and check that it worked.

**Time:** about 60–90 minutes. **Cost:** each run is capped (25 cents until step 7, then $1.00).
The whole walkthrough usually costs well under $3 of API credits.

## Before you start

You need:
- Python 3.10 or newer, the Claude desktop app, and your resume as a PDF. See **What you need** in `README.md`.
- **Your own Anthropic API key, with credits on your account.** Make one at
  [platform.claude.com/settings/keys](https://platform.claude.com/settings/keys) and add credits under
  Settings › Billing. A paid Claude plan (Pro or Max) does not include API credits.

Then:
1. Put your resume in the top folder of this project as `resume.pdf`.
   No resume? The agent uses a made-up one, `data/sample_resume.pdf`.
2. Open the **Claude desktop app › Code tab** and choose this project's top folder
   (the one with `README.md` in it).

## How each step works

1. Paste the step's prompt into Claude Code.
2. Claude Code changes the files in `build/`, explains the change, runs your agent and runs a check.
3. Compare what you see with **What you should see**. The last line should say `✓ Step N passed`.
4. Only then go to the next step.

The check is a small program, `scripts/check.py`. It tests your agent with made-up sample jobs,
so it's free and works without Wi-Fi. You can run it yourself from the top folder:

| Mac | Windows |
|---|---|
| `.venv/bin/python scripts/check.py 4` | `.venv\Scripts\python scripts\check.py 4` |

**Stuck?** The finished agent is in `finished/scout.py`. Ask Claude Code:
"Compare my build/scout.py with finished/scout.py for this step."

## The 4 parts of an agent

Every step builds one of these:

| Part | What it means | In your scout |
|---|---|---|
| **Brain** | The AI model, running in a loop: think, use a tool, look at the result, repeat. | Claude, through the Claude Agent SDK |
| **Instructions** | What you want it to do, in plain English. | `build/instructions.md` + the always-on rules |
| **Tools** | Actions it can take in the world. | search jobs, read a job, save a match |
| **Context** | What it knows about you. | your resume |

Words you'll see:
- **Terminal**: the text window where programs print what they're doing. Claude Code shows it to you.
- **API key**: a password that lets your program use Claude. It's stored in `.env` and never shared.
- **CSV**: a simple spreadsheet file. `jobs.csv` opens in Excel or Google Sheets.

---

## Step 1: Set up

**Goal:** Get Python, the project's tools and your API key ready.

**Agent concept:** None yet. This is the workbench you'll build on.

**Prompt to paste into Claude Code:**
```
Step 1: Set up Python, the virtual environment and my API key.
```

Claude Code checks Python, creates a **virtual environment** (a private folder, `.venv`, that holds
this project's Python packages) and asks for your API key. It saves the key in `.env`, which is
never uploaded or shared.

**What you should see:**
```
Checking step 1

  ✓ Step 1 (Setup): Python 3.13.9, the SDK is installed, .env has a key, using resume.pdf

✓ Step 1 passed. Setup is done.
```
Your Python version may differ. It says `using the sample resume` if you didn't add `resume.pdf`.

**If it didn't work:**
- `python3: command not found` (Mac) or `py` isn't recognized (Windows): install Python from
  [python.org/downloads](https://www.python.org/downloads/), then close and reopen the Claude app.
- `.env doesn't have your API key yet`: paste your key into Claude Code when it asks, or open `.env`
  and paste it after `ANTHROPIC_API_KEY=`.
- `The key in .env doesn't start with sk-ant-`: you copied something else. Copy the key again from
  platform.claude.com/settings/keys.

---

## Step 2: The brain

**Goal:** A tiny agent that reads your resume and lists your skills.

**Agent concept:** **Brain** + **context**. Claude is the brain. Your resume is the context. The
agent has one built-in ability, reading a file, and decides by itself to use it.

**Prompt to paste into Claude Code:**
```
Step 2: Build the brain. Make build/scout.py read my resume and list my skills.
```

Claude Code creates `build/scout.py` and runs it with `.venv/bin/python build/scout.py`
(Windows: `.venv\Scripts\python build\scout.py`). It also adds a **spending cap**: one run can
never cost more than 25 cents.

**What you should see:** your skills, then the cost of the run. With the sample resume, something like:
```
READ  sample_resume.pdf
Here are Jordan's skills:
- Languages: Python, Java, SQL, JavaScript, TypeScript
- Frameworks and tools: React, Flask, pandas, Git, Firebase, matplotlib
...
DONE  cost $0.03
```
The wording changes every run (that's normal for AI). Then the check:
```
  ✓ Step 1 (Setup): ...
  ✓ Step 2 (The brain): build/scout.py loads, uses the Agent SDK, and has a $0.25 spending cap

✓ Step 2 passed. Next: step 3 (its prompt is in README.md).
```

**If it didn't work:**
- `Credit balance is too low`: your key works, but your account has no credits. Add credits at
  platform.claude.com (Settings › Billing), then ask Claude Code to run it again.
- `invalid x-api-key` or an authentication error: the key in `.env` is wrong or deleted. Make a new
  key and redo step 1.
- `No API key found`: `.env` is missing or in the wrong folder. It must be in the top folder, next to `README.md`.

---

## Step 3: Instructions

**Goal:** Tell the agent what you're looking for, in plain English, in a file you can edit.

**Agent concept:** **Instructions**. The same brain does different work when you give it
different instructions. You'll change them without touching any code.

**Prompt to paste into Claude Code:**
```
Step 3: Add instructions. Create build/instructions.md and make the agent follow it.
```

Claude Code asks what role, when and where you want (for example: software engineering internships,
summer 2027, Nashville or remote), writes `build/instructions.md` and runs the agent again.

**What you should see:** the agent now talks about *your* goal. Something like:
```
READ  sample_resume.pdf
For software engineering internships, your strongest skills are Python, React and TypeScript...
Roles that fit: backend or full-stack SWE intern, data engineering intern...
DONE  cost $0.03
```
Then `✓ Step 3 passed`.

**Try it:** open `build/instructions.md`, change the role (say, "data analyst internships"), and ask
Claude Code to run the agent again. The answer changes, and you didn't change any code.

**If it didn't work:**
- The answer ignores your instructions: ask Claude Code, "Is build/instructions.md in the agent's system prompt?"
- `build/instructions.md doesn't exist yet`: paste the prompt again.

---

## Step 4: The first tool

**Goal:** Give the agent a tool to search job listings, tested on made-up sample jobs.

**Agent concept:** **Tools**. A tool is an action the agent can choose to take. The brain decides
*which* company to search and *which* words to search for. The tool does the searching.
`build/tools.py` already knows how to read job boards, so you don't write that part.

**Prompt to paste into Claude Code:**
```
Step 4: Give the agent its first tool, search_jobs, using the sample jobs.
```

The sample jobs are in `data/sample_jobs.json`: 4 made-up companies, 9 jobs. No Wi-Fi needed.

**What you should see:** the agent choosing companies and searching them (`CHECK` lines), then
telling you which roles fit:
```
READ  sample_resume.pdf
CHECK Acme Robotics (sample): 3 open roles, 2 match your keywords
CHECK Northwind Health (sample): 2 open roles, 2 match your keywords
...
The best fits are Software Engineering Intern at Acme Robotics and ...
DONE  cost $0.08
```
Then:
```
  ✓ Step 4 (The first tool): search_jobs finds the 2 intern roles at Acme Robotics (sample) and skips the senior role

✓ Step 4 passed. Next: step 5 (its prompt is in README.md).
```

**If it didn't work:**
- The agent says it has no tools, or never prints `CHECK`: ask Claude Code, "Is search_jobs in allowed_tools?"
- `build/scout.py has no build_tools() function`: ask Claude Code to follow the names in CLAUDE.md, then check again.

---

## Step 5: More tools

**Goal:** Let the agent read a full job description, skip roles that don't fit, and save the good
ones to a spreadsheet.

**Agent concept:** **Tools**. Now the agent can act, not just talk: its matches end up in
`build/jobs.csv`, with a fit score, a gap to work on and two resume bullets for each role.

**Prompt to paste into Claude Code:**
```
Step 5: Add the get_job_details, skip_job and save_match tools so matches are saved to build/jobs.csv.
```

**What you should see:** `READ`, `SKIP` and `SAVE` lines, for example:
```
CHECK Acme Robotics (sample): 3 open roles, 2 match your keywords
READ  Software Engineering Intern, Summer 2027
SKIP  Hardware Engineering Intern: needs electrical engineering coursework
SAVE  Software Engineering Intern, Summer 2027 at Acme Robotics (sample) · fit 8/10
...
DONE  3 matches saved to build/jobs.csv · cost $0.15
```
Open `build/jobs.csv` (double-click it, or drag it into Google Sheets). It has these columns:
`fit, role, company, location, why_it_fits, gap, resume_bullet_1, resume_bullet_2, link`.
Then `✓ Step 5 passed`.

**If it didn't work:**
- `save_match didn't write a row to jobs.csv`: ask Claude Code to fix save_match, then check again.
- No `SAVE` lines: the agent didn't find a good fit. Ask Claude Code to run it again; with the sample
  resume it usually saves the Acme Robotics and Northwind Health roles.

---

## Step 6: Guardrails

**Goal:** Make the agent safe to trust: no made-up jobs, no made-up experience, no surprise bills.

**Agent concept:** **Instructions** (rules that are always on) + limits on the **tools**. AI can be
wrong in confident ways. Guardrails are rules in the code, so the agent can't break them even if it tries.

**Prompt to paste into Claude Code:**
```
Step 6: Add guardrails: only save jobs the tools returned, limit companies and matches, and never invent resume experience.
```

You'll get four guardrails:
1. `save_match` only accepts jobs that `search_jobs` actually returned, so every link is real.
2. At most 12 companies and 10 matches per run.
3. Always-on rules (`RULES`): resume bullets only reword what's on your resume, and fit scores are honest.
4. The spending cap from step 2, which you've had all along.

**What you should see:** the agent runs like before. The check proves the guardrails work:
```
  ✓ Step 6 (Guardrails): made-up jobs are rejected, limits are 12 companies and 10 matches, spending cap $0.25, and RULES ban invented experience

✓ Step 6 passed. Next: step 7 (its prompt is in README.md).
```
The check really tries to save a made-up job and to search 13 companies, and confirms the agent refuses.

**If it didn't work:**
- `save_match saved a job that search_jobs never returned`: ask Claude Code to make save_match check
  the jobs search_jobs returned.
- `RULES doesn't tell the agent to never invent resume experience`: ask Claude Code to copy RULES
  from finished/scout.py.

---

## Step 7: The real run

**Goal:** Search real companies' job boards and get real internships, with a backup if the Wi-Fi fails.

**Agent concept:** **Tools** + **context**. The same tools now read live listings from the companies
in `data/companies.txt`. If a job board can't be reached, the agent uses the saved copy in
`data/cached_jobs.json`, so it never gets stuck.

**Prompt to paste into Claude Code:**
```
Step 7: Switch to the real job boards, with the saved copy as a backup.
```

Claude Code adds three options and raises the spending cap to $1.00 for real runs:

| Run it like this | What it uses |
|---|---|
| `.venv/bin/python build/scout.py` | live job boards (saved copy as backup) |
| `.venv/bin/python build/scout.py --offline` | only the saved copy (no Wi-Fi needed) |
| `.venv/bin/python build/scout.py --test` | the made-up sample jobs |

On Windows, start each with `.venv\Scripts\python build\scout.py`. Claude Code runs `--offline`
first, then the live search. A live run takes 1–4 minutes.

**What you should see:** real companies and real roles, for example:
```
CHECK Stripe (fintech): 764 open roles, 19 match your keywords
READ  Software Engineer, Intern (Summer 2027)
SAVE  Software Engineer, Intern (Summer 2027) at Stripe (fintech) · fit 7/10
...
DONE  6 matches saved to build/jobs.csv · cost $0.62
```
`(saved copy)` after a company means it used the backup. The links in `build/jobs.csv` now go to
real postings. Then:
```
  ✓ Step 7 (The real run): --test and --offline options are there, 33 real companies are listed, live job boards are reachable

✓ Step 7 passed. Next: step 8 (its prompt is in README.md).
```
Open 2 or 3 links to check the roles are real and still open.

**If it didn't work:**
- Very few or no matches: many internships aren't posted yet in fall and winter. Do step 8
  (rules or companies) to widen the search.
- Lots of `(saved copy)` or errors: the Wi-Fi is slow. `--offline` still works, and counts for this step.
- `This run hit the $1.00 spending cap`: it saves what it found so far. That's the guardrail working.

---

## Step 8: Make it yours

**Goal:** Change the agent to fit your search. Pick one or more of these and paste its prompt.
Change anything in [brackets].

**Agent concept:** All four parts. Rules are instructions, companies are context, and a report or
status column adds to what the tools produce.

**Prompts to paste into Claude Code (pick one at a time):**

*Your rules (instructions):*
```
Step 8: Update build/instructions.md so the scout finds [data analyst] internships for [summer 2027] in [Nashville or remote].
```
*More companies (context):*
```
Step 8: Add 10 companies that hire [biomedical engineering] interns to data/companies.txt and check each one.
```
*A report page:*
```
Step 8: Make build/report.py turn build/jobs.csv into a clean web page I can open.
```
*Track your applications:*
```
Step 8: Add a status column to build/jobs.csv and keep my old matches and statuses when the scout runs again.
```

**What you should see:**
- Rules: the next run searches for the new role and place.
- Companies: a table with each new company and its open roles. Companies that `FAILED` are removed.
  Only companies whose careers page is on Greenhouse or Lever work.
- Report: `build/report.html`. Double-click it to open it in your browser.
- Status: `build/jobs.csv` has a `status` column. Change a row to `applied`, run the scout again, and
  it's still `applied`.

Then:
```
  ✓ Step 8 (Make it yours): old matches and their status survive a new run; report.py turns jobs.csv into report.html; 33 companies in data/companies.txt are in the right format

✓ Step 8 passed. Next: step 9 (its prompt is in README.md).
```
The check only mentions the options you did.

**If it didn't work:**
- A company `FAILED`: it isn't on Greenhouse or Lever, or the name is different. Look at the company's
  careers page link (`job-boards.greenhouse.io/NAME` or `jobs.lever.co/NAME`).
- `A new run erased the matches from the run before`: ask Claude Code to keep old rows in build/jobs.csv.

---

## Step 9: Run it every week

**Goal:** Your scout runs by itself every Monday at 9am and adds new matches to `build/jobs.csv`.

**Agent concept:** The same agent, on a schedule. It keeps your old matches (and their status) and adds new ones.

**Before you start (Mac):** if this project is in your **Downloads**, **Desktop** or **Documents**
folder, move it to your home folder first (in Finder: Go › Home). Macs don't let scheduled programs
open those folders. Then reopen the moved folder in Claude Code.

**Prompt to paste into Claude Code:**
```
Step 9: Run my scout every Monday at 9am, and keep my old matches each time.
```

Claude Code makes a small script that runs the scout once and writes to `build/weekly.log`, then
asks your computer to start it every week:
- **Mac:** `build/run_weekly.sh`, scheduled with a file in `~/Library/LaunchAgents`.
- **Windows:** `build\run_weekly.bat`, scheduled in Task Scheduler as "Internship Scout".

If your laptop is asleep at 9am on Monday, the scout runs when it wakes up. Each run is capped at $1.00.

**What you should see:** a test run with the sample jobs, then the end of `build/weekly.log`:
```
=== Mon Dec  7 09:00:01 CST 2026
TEST  Quick test with made-up sample jobs (not real postings).
...
DONE  2 matches saved to build/test_jobs.csv · cost $0.06
```
Then:
```
  ✓ Step 9 (Run it every week): old matches survive a new run; the weekly run is scheduled

✓ Step 9 passed. You're done. Your scout runs every week.
```

**To turn it off:**

| Mac | Windows (PowerShell) |
|---|---|
| `launchctl unload ~/Library/LaunchAgents/com.internship-scout.weekly.plist` | `Unregister-ScheduledTask -TaskName "Internship Scout" -Confirm:$false` |

**If it didn't work:**
- Mac: `weekly.log` says `Operation not permitted`: the project is in Downloads, Desktop or Documents.
  Move it to your home folder and redo this step.
- Nothing in `weekly.log` after Monday: your computer was off. Ask Claude Code to run
  `build/run_weekly.sh` (Windows: `build\run_weekly.bat`) now.
- `Credit balance is too low` in the log: add credits at platform.claude.com.

---

## You built an agent

You now have a working agent and you know its 4 parts:
- **Brain:** Claude in a loop (`build/scout.py`)
- **Instructions:** `build/instructions.md` + `RULES`
- **Tools:** `build/tools.py` and the 5 tools in `build/scout.py`
- **Context:** your resume

**To run it again**, ask Claude Code "Run my scout and show me the top 5 matches in build/jobs.csv", or run
`.venv/bin/python build/scout.py` (Windows: `.venv\Scripts\python build\scout.py`) from the top folder.

**To change it**, edit `build/instructions.md` or `data/companies.txt`, or ask Claude Code for something new:
- "Draft a short cover note for my top match."
- "Explain build/scout.py to me, step by step."
- "Only show roles with a fit of 7 or more."
