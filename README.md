# Internship Scout

An AI agent that finds open internships that fit your resume. It reads your resume, searches
public company job boards, skips roles that don't fit, and saves the best matches to `jobs.csv`
with a fit score, a gap to work on and two tailored resume bullets.

Built with the [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview).
Made for the Claude Builder Club at Vanderbilt.

**This README is all you need to read.** You paste prompts into Claude Code, and it does the rest.

## What's in this repo

| Folder | What it is |
|---|---|
| `finished/` | The ready-made agent. The quick start runs this one. |
| `build/` | Where you build your own agent in the full walkthrough. |
| `data/` | Shared files: the company list, sample jobs, a saved copy of real listings, a sample resume. |
| `scripts/` | Helper tools Claude Code uses to check your work. You don't need to open them. |

## What you need

- A laptop with **Python 3.10 or newer** ([python.org/downloads](https://www.python.org/downloads/)).
- The **Claude desktop app** ([claude.com/download](https://claude.com/download)), to use Claude Code.
- **Your own Anthropic API key, with credits on your account.** Everyone needs their own.
  1. Make a key at [platform.claude.com/settings/keys](https://platform.claude.com/settings/keys).
     If it asks where your code runs, choose **Somewhere else**.
  2. Add credits under **Settings › Billing** ($5 is plenty). Each run is capped at $1.00.

  A paid Claude plan (Pro or Max) is **not** enough on its own: the scout needs an API key with credits.
- Your resume as a **PDF**. No resume? A made-up sample one is used.

## Get started

1. Download this repo (**Code › Download ZIP**) and unzip it.
2. Put your resume in the unzipped folder as `resume.pdf` (next to this README).
3. Open the **Claude desktop app › Code tab** and choose that folder.
4. Pick a path:

## Path 1: Quick start (about 20 minutes)

Run the finished agent. Paste these prompts into Claude Code, one at a time:

```
Set up this project so I can run it. Ask me for my API key.
```
```
Update instructions.md so the scout finds [software engineering] internships for
[summer 2027] in [Nashville or remote]. Only include roles that are [paid].
```
```
Run the scout with my resume.pdf and show me the top 5 matches.
```

Change anything in [brackets]. Your matches are saved in `finished/jobs.csv` (opens in Excel or Google Sheets).

**Bonus prompts:**
- "Add 20 companies that hire [major] interns."
- "Turn jobs.csv into a clean web page I can open."
- "Add a status column: applied, interviewing, offer."
- "Draft a short cover note for my top match."
- "Explain how the scout works, step by step."

## Path 2: Build it yourself (about 60–90 minutes)

Build your own agent step by step in `build/`, and learn how AI agents work along the way.
Paste one prompt per step. Claude Code explains what it built, runs it, and checks it worked.
Wait for **✓ Step N passed** before you paste the next one.

Every agent has 4 parts: a **brain** (Claude), **instructions** (what you want), **tools**
(actions it can take) and **context** (what it knows, like your resume). Each step builds one.

| Step | What you build | Prompt to paste |
|---|---|---|
| 1 | Setup | `Step 1: Set up Python, the virtual environment and my API key.` |
| 2 | The brain: reads your resume, lists your skills | `Step 2: Build the brain. Make build/scout.py read my resume and list my skills.` |
| 3 | Instructions you can edit | `Step 3: Add instructions. Create build/instructions.md and make the agent follow it.` |
| 4 | First tool: search sample jobs | `Step 4: Give the agent its first tool, search_jobs, using the sample jobs.` |
| 5 | Read, skip and save jobs to a spreadsheet | `Step 5: Add the get_job_details, skip_job and save_match tools so matches are saved to build/jobs.csv.` |
| 6 | Guardrails: no made-up jobs or experience | `Step 6: Add guardrails: only save jobs the tools returned, limit companies and matches, and never invent resume experience.` |
| 7 | Search real job boards | `Step 7: Switch to the real job boards, with the saved copy as a backup.` |
| 8 | Make it yours (pick any) | `Step 8: Update build/instructions.md so the scout finds [data analyst] internships for [summer 2027] in [Nashville or remote].`<br>`Step 8: Add 10 companies that hire [biomedical engineering] interns to data/companies.txt and check each one.`<br>`Step 8: Make build/report.py turn build/jobs.csv into a clean web page I can open.`<br>`Step 8: Add a status column to build/jobs.csv and keep my old matches and statuses when the scout runs again.` |
| 9 | Run it every Monday | `Step 9: Run my scout every Monday at 9am, and keep my old matches each time.` |

Steps 1–6 use made-up sample jobs, so bad Wi-Fi can't stop you. Your matches end up in `build/jobs.csv`.
**Stuck?** Ask Claude Code: "Compare my build/scout.py with finished/scout.py for this step."

## After either path

- **Run it again:** ask Claude Code "Run the scout and show me the top 5 matches."
  (Walkthrough: "Run my scout in build/ and show me the top 5 matches.")
- **Change it:** ask Claude Code to change what you're looking for, or to add companies.
- **Curious how it works?** Ask "Explain the scout to me using the 4 parts of an agent."

## Troubleshooting

| Problem | Fix |
|---|---|
| `Credit balance is too low` | Your key works, but your account has no credits. Add credits at platform.claude.com (Settings › Billing). A paid Claude plan doesn't include API credits. |
| Authentication error or `invalid x-api-key` | The key in `.env` is wrong or was deleted. Make a new one at platform.claude.com/settings/keys and ask Claude Code to update `.env`. |
| `python3: command not found` | Install Python from python.org, then reopen the Claude app. On Windows, Python is `py`. |
| No matches, or very few | Many internships aren't posted in fall and winter. Ask Claude Code to also allow co-op or new-grad roles, a wider location, or more companies. |
| A company fails to load, or bad Wi-Fi | The scout uses the saved copy of listings instead. Nothing to do. |
| My resume is a Word file | Export it as PDF and save it as `resume.pdf` next to this README. |
| Weekly run doesn't happen (Mac) | Move the project out of Downloads, Desktop or Documents (Macs block scheduled runs there), then redo step 9. |

## Privacy

Your API key (`.env`), your resume and your `jobs.csv` stay on your computer. They're in
`.gitignore`, so they're never uploaded to GitHub. The scout never applies to jobs or contacts
anyone. It only suggests.

## For workshop organizers

Before the workshop, on good Wi-Fi, run this from the top folder:

```bash
.venv/bin/python scripts/prep.py          # Windows: .venv\Scripts\python scripts\prep.py
```

It checks every company in `data/companies.txt`, lists any that fail (remove those), and refreshes
`data/cached_jobs.json`, the saved copy the scout falls back to. `WALKTHROUGH.md` has the details
Claude Code follows for each step (what students should see, and the fixes for common problems).
