"""Organizer tool: check the company list and save a backup copy of listings.

Run before the workshop, on good Wi-Fi:
    python prep.py                          # check every company, save cached_jobs.json
    python prep.py --check greenhouse:figma # check one company

The saved copy lets the scout keep working if a job board or the Wi-Fi fails
(python scout.py --offline, or automatically per company).
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from tools import CACHE_FILE, fetch_live, load_companies, matches_keywords

HERE = Path(__file__).parent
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
        print("\nThese didn't load. Fix or remove them in companies.txt:")
        for key in dead:
            print(f"  {key}")
    if save:
        CACHE_FILE.write_text(json.dumps({
            "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "note": "Backup copy of early-career listings, saved by prep.py. Used if a job board or the Wi-Fi fails.",
            "companies": saved,
        }), encoding="utf-8")
        print(f"\nSaved {len(saved)} companies to {CACHE_FILE.name}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check job boards and save a backup copy.")
    parser.add_argument("--check", help="check one company, e.g. greenhouse:figma")
    args = parser.parse_args()
    if args.check:
        board, _, token = args.check.partition(":")
        check({args.check: {"key": args.check, "board": board, "token": token, "label": token}}, save=False)
    else:
        check(load_companies(HERE / "companies.txt"), save=True)


if __name__ == "__main__":
    main()
