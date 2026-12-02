# Internship Scout

An AI agent that finds open internships that fit your resume. It reads your resume,
searches public company job boards, skips roles that don't fit, and saves the best
matches to `jobs.csv` with a fit score, a gap to work on and two tailored resume bullets.

Built with the [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview).
Made for the Claude Builder Club at Vanderbilt.

## What you need

- A laptop with **Python 3.10 or newer** ([python.org/downloads](https://www.python.org/downloads/)).
  Check with `python3 --version` (Windows: `py --version`).
- The **Claude desktop app** ([claude.com/download](https://claude.com/download)) with access
  to Claude Code: a paid Claude plan, or a Claude Console account with API credits.
- An **Anthropic API key** from the [Claude Console](https://console.anthropic.com). The scout
  uses it to run. Each run is capped at $1.00.
- Your resume as a **PDF**. No resume? A sample one is included.

## Quick start with Claude Code (no coding needed)

1. Download this folder ( **Code › Download ZIP** ) and unzip it.
2. Put your resume in the folder as `resume.pdf`. No resume? The sample one is used.
3. Get an Anthropic API key.
4. Open the **Claude desktop app › Code tab** and choose this folder.
5. Paste these prompts into Claude Code, one at a time:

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

Change anything in [brackets]. Your matches are saved in `jobs.csv`.

### Bonus prompts
- "Add 20 companies that hire [major] interns."
- "Turn jobs.csv into a clean web page I can open."
- "Add a status column: applied, interviewing, offer."
- "Draft a short cover note for my top match."
- "Explain how scout.py works, step by step."

## What's inside

| File | Part of the agent | What it does |
|---|---|---|
| `scout.py` | Brain + loop | Runs Claude in a loop with the Agent SDK, plus the always-on rules |
| `instructions.md` | Instructions | What you're looking for, in plain English. Edit this. |
| `tools.py` | Tools | Reads public Greenhouse and Lever job boards |
| `resume.pdf` | Context | Your resume (you add this) |
| `companies.txt` | | The companies the scout can search |
| `jobs.csv` | Output | Your matches, best fit first |

The agent has five tools: `list_companies`, `search_jobs`, `get_job_details`,
`skip_job` and `save_match`. `save_match` only accepts jobs that `search_jobs`
actually returned, so the scout can't invent a posting or a link.

## Running it yourself

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then paste your API key into .env
python scout.py --test             # quick check with made-up sample jobs
python scout.py                    # real search with resume.pdf
```

Options: `--resume path/to/file.pdf`, `--offline` (use the saved copy of listings).
Each run checks up to 12 companies and is capped at $1.00 of API usage.

## For workshop organizers

Before the workshop, on good Wi-Fi:

```bash
python prep.py
```

This checks every company in `companies.txt`, lists any that fail (remove those),
and saves `cached_jobs.json`. If a job board or the room's Wi-Fi fails during the
workshop, the scout falls back to that saved copy automatically.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python3: command not found` | Install Python from python.org. On Windows, use `py` instead of `python3`. |
| Authentication error | The API key in `.env` is wrong, or the account has no credits. |
| No matches, or very few | Many internships aren't posted in winter. In `instructions.md`, also allow co-op or new-grad roles, or a wider location. You can also add companies to `companies.txt`. |
| A company fails to load | The scout uses the saved copy in `cached_jobs.json` instead. Run with `--offline` to use only the saved copy. |
| My resume is a Word file | Export it as PDF and save it in this folder as `resume.pdf`. |

## Privacy

`.env`, your resume and `jobs.csv` are in `.gitignore`, so they're never committed.
The scout never applies to jobs or contacts anyone. It only suggests.
