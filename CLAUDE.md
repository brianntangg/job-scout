# Internship Scout: guide for Claude Code

This project is used in a student workshop. The person you're helping may never have
coded before. Explain what you're doing in one or two plain sentences, avoid jargon,
and ask before installing anything.

The scout is a small AI agent (`scout.py`) that reads the student's resume, searches
public job boards (Greenhouse and Lever, no login or scraping) and saves matches to `jobs.csv`.

## Workshop prompts and what to do for each

### "Set up this project so I can run it"
1. Check Python 3.10 or newer is installed: `python3 --version` (Windows: `py --version`).
   If it's missing or older, tell them to install it from python.org, then stop and wait.
2. Create a virtual environment and install the one dependency:
   - macOS/Linux: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
   - Windows: `py -m venv .venv` then `.venv\Scripts\pip install -r requirements.txt`
3. If `.env` doesn't exist, ask for their Anthropic API key (it starts with `sk-ant-`).
   Write it to `.env` as `ANTHROPIC_API_KEY=...` using `.env.example` as the template.
   Never print the key back, and never put it in any other file.
4. Run the quick test with a 10-minute timeout:
   - macOS/Linux: `.venv/bin/python scout.py --test`
   - Windows: `.venv\Scripts\python scout.py --test`
5. Tell them it worked in one sentence. The test uses made-up sample jobs, so say that
   the real search comes in the next step. If it failed, explain why and fix it.

### "Update instructions.md so the scout finds ..."
- Edit `instructions.md` only. Keep its headings and plain-English style.
- Don't change `RULES` or the limits in `scout.py` unless they ask specifically.

### "Run the scout with my resume.pdf and show me the top 5 matches"
1. Check their resume is in this folder. If it has another name, pass it with `--resume`.
   A `.docx` resume won't work: ask them to export it as PDF first.
   If there's no resume, the scout uses `sample_resume.pdf` (a made-up student).
2. Run `.venv/bin/python scout.py` (Windows: `.venv\Scripts\python scout.py`)
   with a 10-minute timeout. A run usually takes 1 to 4 minutes.
3. Read `jobs.csv` and show the top 5 as a short table: fit, role, company, link.
   Mention that `jobs.csv` also has resume bullets and a "gap" for each role,
   and that it opens in Excel or Google Sheets.
4. Remind them to open a couple of links to check the roles are real and still open.

## Common problems
- **Authentication error**: the API key in `.env` is wrong or has no credits.
- **No matches**: in winter, many companies have few internships posted. Suggest broader
  keywords in `instructions.md` (e.g. "co-op", "new grad", "early career"), a broader
  location, or adding companies to `companies.txt`.
- **A company fails to load or Wi-Fi is bad**: the scout falls back to `cached_jobs.json`
  if it exists. `--offline` uses only the saved copy.
- **Spending cap hit**: each run is capped at $1.00 (`MAX_BUDGET_USD` in `scout.py`).

## Bonus prompts students may try
- *Add companies*: add lines to `companies.txt` in the same format, then verify each one
  with `.venv/bin/python prep.py --check greenhouse:NAME`. Remove any that fail.
  Only add companies whose careers page is on Greenhouse or Lever.
- *Make a report*: write a separate `report.py` that turns `jobs.csv` into `report.html`.
- *Track applications*: add a `status` column to `jobs.csv` handling in `scout.py`.
- *Explain it*: walk through `scout.py` in plain English, using the 4 parts of an agent
  (brain, instructions, tools, context) listed at the top of the file.

## Always
- Never commit or share `.env` or the student's resume (both are in `.gitignore`).
- Never apply to jobs, fill in applications or contact anyone for the student.
