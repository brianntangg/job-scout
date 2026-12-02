"""Ready-made helpers for the Internship Scout. You don't need to change this file.

- Reads public job listings from Greenhouse and Lever. Both publish open
  listings as JSON with no login or API key, so there is no scraping.
- Finds the shared files: your .env and resume (top folder) and data/.

The same file is in finished/ and build/, so both agents use the same helpers.
"""

from __future__ import annotations

import html
import json
import os
import re
import urllib.request
from pathlib import Path

GREENHOUSE_LIST = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
GREENHOUSE_JOB = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs/{job_id}"
LEVER_LIST = "https://api.lever.co/v0/postings/{token}?mode=json"

ROOT = Path(__file__).resolve().parent.parent   # the top folder of the project
DATA = ROOT / "data"
CACHE_FILE = DATA / "cached_jobs.json"          # saved copy of real listings
SAMPLE_FILE = DATA / "sample_jobs.json"         # made-up jobs for testing
COMPANIES_FILE = DATA / "companies.txt"
SAMPLE_RESUME = DATA / "sample_resume.pdf"
DESCRIPTION_LIMIT = 3000


def load_env() -> None:
    """Read KEY=value lines from the .env file in the top folder."""
    env_file = ROOT / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() and not key.strip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def find_resume(requested: str | None = None) -> Path:
    """Your resume: the path you asked for, else resume.pdf in the top folder, else the sample."""
    if requested:
        return Path(requested).expanduser().resolve()
    for name in ("resume.pdf", "resume.txt", "resume.md"):
        if (ROOT / name).exists():
            return ROOT / name
    return SAMPLE_RESUME


def sample_board() -> "JobBoard":
    """Made-up sample jobs. Works offline, for testing."""
    saved = load_offline(SAMPLE_FILE)
    companies = {key: {"key": key, "board": "sample", "token": key, "label": info["label"]} for key, info in saved.items()}
    return JobBoard(companies, offline_source=SAMPLE_FILE)


def real_board(offline: bool = False) -> "JobBoard":
    """Real companies from data/companies.txt. Live, with the saved copy as a backup.
    offline=True uses only the saved copy."""
    return JobBoard(load_companies(COMPANIES_FILE), offline_source=CACHE_FILE if offline else None)


def load_companies(path: Path) -> dict[str, dict]:
    """Parse companies.txt lines like 'greenhouse:stripe  # Stripe (fintech)'."""
    companies = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, _, comment = line.partition("#")
        key = key.strip()
        board, _, token = key.partition(":")
        if board not in ("greenhouse", "lever") or not token:
            continue
        companies[key] = {"key": key, "board": board, "token": token, "label": comment.strip() or token}
    return companies


def _get_json(url: str, timeout: int = 15):
    request = urllib.request.Request(url, headers={"User-Agent": "internship-scout/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def clean_html(text: str) -> str:
    """Turn job-description HTML into plain text."""
    text = html.unescape(text or "")
    text = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def fetch_live(company: dict, with_descriptions: bool = False) -> list[dict]:
    """Fetch one company's open jobs from its public board."""
    token = company["token"]
    if company["board"] == "greenhouse":
        url = GREENHOUSE_LIST.format(token=token) + ("?content=true" if with_descriptions else "")
        data = _get_json(url)
        jobs = []
        for job in data.get("jobs", []):
            jobs.append({
                "id": str(job["id"]),
                "title": job.get("title", ""),
                "location": (job.get("location") or {}).get("name", ""),
                "url": job.get("absolute_url", ""),
                "description": clean_html(job.get("content", ""))[:DESCRIPTION_LIMIT] if with_descriptions else None,
            })
        return jobs

    data = _get_json(LEVER_LIST.format(token=token))
    jobs = []
    for job in data:
        lists = "\n".join(
            f"{item.get('text', '')}:\n{clean_html(item.get('content', ''))}" for item in job.get("lists", [])
        )
        description = f"{job.get('descriptionPlain', '')}\n{lists}".strip()
        jobs.append({
            "id": str(job["id"]),
            "title": job.get("text", ""),
            "location": (job.get("categories") or {}).get("location", ""),
            "url": job.get("hostedUrl", ""),
            "description": description[:DESCRIPTION_LIMIT],
        })
    return jobs


def fetch_description_live(company: dict, job_id: str) -> str:
    """Greenhouse lists don't include descriptions, so fetch one job's details."""
    data = _get_json(GREENHOUSE_JOB.format(token=company["token"], job_id=job_id))
    return clean_html(data.get("content", ""))[:DESCRIPTION_LIMIT]


def load_offline(path: Path) -> dict[str, dict]:
    """Load saved listings: {company_key: {"label": ..., "jobs": [...]}}."""
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("companies", {})


class JobBoard:
    """Gets jobs live, falling back to the saved copy when a board can't be reached."""

    def __init__(self, companies: dict[str, dict], offline_source: Path | None = None):
        self.companies = companies
        self.offline = offline_source is not None
        self.is_sample = offline_source == SAMPLE_FILE
        self.saved = load_offline(offline_source or CACHE_FILE)
        self.jobs: dict[str, list[dict]] = {}

    def get_jobs(self, key: str) -> tuple[list[dict], str]:
        """Return (jobs, source) where source is 'live', 'saved copy' or 'sample'."""
        if key in self.jobs:
            return self.jobs[key], "already loaded"
        if not self.offline:
            try:
                jobs = fetch_live(self.companies[key])
                self.jobs[key] = jobs
                return jobs, "live"
            except Exception:
                pass
        if key in self.saved:
            jobs = self.saved[key]["jobs"]
            self.jobs[key] = jobs
            return jobs, "sample" if self.is_sample else "saved copy"
        raise LookupError(f"Couldn't reach the job board for {key}, and there is no saved copy.")

    def get_description(self, key: str, job: dict) -> str:
        if job.get("description"):
            return job["description"]
        if self.companies[key]["board"] == "greenhouse" and not self.offline:
            job["description"] = fetch_description_live(self.companies[key], job["id"])
            return job["description"]
        return "(No description available.)"


def matches_keywords(title: str, keywords: list[str]) -> bool:
    """Whole-word match, so 'intern' finds 'Intern' and 'Internship' but not 'International'."""
    for word in keywords:
        pattern = r"\b" + re.escape(word.strip()) + r"(s|ship|ships)?\b"
        if word.strip() and re.search(pattern, title, flags=re.I):
            return True
    return False
