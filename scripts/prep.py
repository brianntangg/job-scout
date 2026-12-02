r"""Organizer tool: check the company list and save a backup copy of listings.

Run from the top folder, before the workshop, on good Wi-Fi:
    .venv/bin/python scripts/prep.py                          # check every company, save data/cached_jobs.json
    .venv/bin/python scripts/prep.py --check greenhouse:figma # check one company
(Windows: .venv\Scripts\python instead of .venv/bin/python)

The saved copy lets the scout keep working if a job board or the Wi-Fi fails
(--offline, or automatically per company).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "finished"))
from tools import CACHE_FILE, COMPANIES_FILE, fetch_live, load_companies, matches_keywords  # noqa: E402
KEYWORDS = ["intern", "co-op", "new grad", "early career", "university"]
# The backup copy keeps only early-career roles, so the file stays small enough to download quickly.
CACHE_KEYWORDS = KEYWORDS + ["graduate", "entry level", "apprentice", "fellow"]


def check(companies: dict[str, dict], save: bool) -> None:
    saved, dead = {}, []
    print(f"{'company':<34}{'open roles':>12}{'early-career':>14}")
    for key, info in companies.items():
        try:
            jobs = fetch_live(info, with_descriptions=save)
        except Exception as err:
            dead.append(key)
            print(f"{key:<34}{'FAILED':>12}   {type(err).__name__}")
            continue
        early = [job for job in jobs if matches_keywords(job["title"], KEYWORDS)]
        print(f"{key:<34}{len(jobs):>12}{len(early):>14}")
        if save:
            kept = [job for job in jobs if matches_keywords(job["title"], CACHE_KEYWORDS)]
            saved[key] = {"label": info["label"], "jobs": kept}

    if dead:
        print("\nThese didn't load. Fix or remove them in data/companies.txt:")
        for key in dead:
            print(f"  {key}")
    if save:
        CACHE_FILE.write_text(json.dumps({
            "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "note": "Backup copy of early-career listings, saved by prep.py. Used if a job board or the Wi-Fi fails.",
            "companies": saved,
        }), encoding="utf-8")
        print(f"\nSaved {len(saved)} companies to data/{CACHE_FILE.name}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check job boards and save a backup copy.")
    parser.add_argument("--check", help="check one company, e.g. greenhouse:figma")
    args = parser.parse_args()
    if args.check:
        board, _, token = args.check.partition(":")
        check({args.check: {"key": args.check, "board": board, "token": token, "label": token}}, save=False)
    else:
        check(load_companies(COMPANIES_FILE), save=True)


if __name__ == "__main__":
    main()
