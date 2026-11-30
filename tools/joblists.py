"""Shared model, filters and output for the job-list parsers.

`parse_simplify.py` and `parse_speedy.py` each turn one public internship list into a list of
`Job` records. Everything after that (filtering, de-duplication, sorting, output) lives here so
both parsers behave the same way.

This module uses only the Python standard library and has no network access. It reads files you
pass to it and prints to stdout.
"""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path

# --------------------------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------------------------


@dataclass
class Job:
    """One posting from a public internship list."""

    company: str
    role: str
    location: str
    link: str = ""
    age: str = ""                 # as shown in the list, e.g. "3d" or "Nov 20"
    category: str = ""            # list section, e.g. "Software Engineering"
    source: str = ""              # "simplify" or "speedy"
    closed: bool = False
    citizens_only: bool = False   # list marks the role as requiring citizenship
    no_sponsorship: bool = False  # list marks the role as not offering sponsorship
    graduate_only: bool = False   # list marks the role as requiring an advanced degree
    salary: str = ""
    track: str = ""               # filled in by classify_track()
    notes: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------------------------

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_MD_LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)[^)]*\)")


def clean_cell(raw: str) -> str:
    """Turn an HTML or Markdown table cell into plain, single-spaced text."""
    text = re.sub(r"<br\s*/?>|</br>", ", ", raw, flags=re.I)
    text = _TAG_RE.sub(" ", text)
    text = _MD_LINK_RE.sub(r"\1", text)
    text = html.unescape(text)
    text = text.replace("**", "").replace("__", "")
    text = _WS_RE.sub(" ", text).strip()
    text = re.sub(r"\s+,", ",", text)
    text = re.sub(r"(,\s*)+", ", ", text).strip(" ,")
    return text


def first_link(raw: str, avoid: Sequence[str] = ()) -> str:
    """Return the first URL in a cell, preferring one whose host is not in `avoid`."""
    links = re.findall(r'href="([^"]+)"', raw) + [m[1] for m in _MD_LINK_RE.findall(raw)]
    links = [html.unescape(link) for link in links if link.startswith("http")]
    for link in links:
        if not any(bad in link for bad in avoid):
            return link
    return links[0] if links else ""


def normalize_key(text: str) -> str:
    """Lowercase alphanumerics only, used to compare company and role names."""
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


# --------------------------------------------------------------------------------------------
# Classification
# --------------------------------------------------------------------------------------------

_AI_RE = re.compile(
    r"\b(ai|ml|machine learning|artificial intelligence|deep learning|llm|nlp|"
    r"computer vision|applied scientist|research scientist|genai|generative)\b",
    re.I,
)
_DATA_RE = re.compile(r"\b(data|analytics|analyst|quantitative|statistic\w*)\b", re.I)

# Title wording that means the role is for graduate students only. Word boundaries keep
# "Undergraduate" from matching "graduate".
_GRAD_RE = re.compile(
    r"\b(ph\.?\s?d|doctoral|master'?s|m\.s\.|mba|graduate student|graduate intern\w*|"
    r"grad student|postdoc\w*)\b",
    re.I,
)

CLASS_YEARS = ("freshman", "sophomore", "junior", "senior")
_JOIN = r"\s*(?:/|and|&|or|,)\s*"  # "Sophomore/Junior", "Junior and Senior", ...
_CLASS_PATTERNS = {
    "freshman": r"\b(freshm[ae]n|first[- ]year)\b",
    "sophomore": r"\b(sophomores?|second[- ]year)\b",
    # A bare "Junior" or "Senior" usually means seniority ("Junior Developer", "Senior
    # Engineer"), so only count them with class context.
    "junior": (
        r"\b(rising juniors?|juniors? year|third[- ]year|"
        rf"(?:sophomores?|freshm[ae]n){_JOIN}juniors?|juniors?{_JOIN}seniors?)\b"
    ),
    "senior": (
        r"\b(rising seniors?|seniors? year|fourth[- ]year|final[- ]year|"
        rf"juniors?{_JOIN}seniors?)\b"
    ),
}


def classify_track(job: Job) -> str:
    """Return "AI/ML", "Software" or "Data" from the role title and list section."""
    if _AI_RE.search(job.role):
        return "AI/ML"
    if _DATA_RE.search(job.role) or "data" in job.category.lower():
        return "Data"
    return "Software"


def is_graduate_only(job: Job) -> bool:
    """True if the list marks the role as graduate-only or the title says so."""
    return job.graduate_only or bool(_GRAD_RE.search(job.role))


def class_years_named(role: str) -> set[str]:
    """Class years a title explicitly targets, e.g. {"freshman", "sophomore"}. Empty if none."""
    return {year for year, pattern in _CLASS_PATTERNS.items() if re.search(pattern, role, re.I)}


def location_matches(location: str, wanted: Sequence[str], include_remote: bool) -> bool:
    """Case-insensitive substring match against any wanted location, or remote if allowed.

    With no wanted locations, every location matches, unless `include_remote` is True: then only
    remote roles match.
    """
    loc = location.lower()
    if include_remote and re.search(r"\bremote\b", loc):
        return True
    if not wanted:
        return not include_remote
    return any(w.strip().lower() in loc for w in wanted if w.strip())


# --------------------------------------------------------------------------------------------
# De-duplication against the user's applied list
# --------------------------------------------------------------------------------------------


def load_applied(path: str | Path) -> set[tuple[str, str]]:
    """Read (company, role) pairs the user has already applied to.

    Accepts either a CSV with `company` and `role` columns (like `applications.csv`), or a plain
    text / Markdown file with one entry per line written as `Company | Role` or `Company - Role`.
    A line with only a company name blocks every role at that company (role key is "*").
    Blank lines and lines starting with `#` are ignored.
    """
    text = Path(path).read_text(encoding="utf-8-sig")
    pairs: set[tuple[str, str]] = set()
    first = text.splitlines()[0] if text.strip() else ""
    header = [cell.strip().lower() for cell in next(csv.reader([first]), [])]
    if "company" in header:  # a real CSV header, not just a line mentioning "company"
        for row in csv.DictReader(io.StringIO(text)):
            company = normalize_key(row.get("company", "") or "")
            if company:
                pairs.add((company, normalize_key(row.get("role", "") or "") or "*"))
        return pairs
    for line in text.splitlines():
        line = line.strip().lstrip("-*").strip()
        if not line or line.startswith("#") or set(line) <= set("|-: "):
            continue
        parts = [p.strip() for p in re.split(r"\s+\|\s+|\s+-\s+|\t", line.strip("|")) if p.strip()]
        if not parts:
            continue
        company = normalize_key(parts[0])
        role = normalize_key(parts[1]) if len(parts) > 1 else "*"
        if company:
            pairs.add((company, role))
    return pairs


def applied_status(job: Job, applied: set[tuple[str, str]]) -> str:
    """Return "applied" (same company and role), "company" (same company only) or ""."""
    company, role = normalize_key(job.company), normalize_key(job.role)
    if (company, role) in applied or (company, "*") in applied:
        return "applied"
    if any(c == company for c, _ in applied):
        return "company"
    return ""


# --------------------------------------------------------------------------------------------
# Filtering pipeline
# --------------------------------------------------------------------------------------------

TRACK_ORDER = {"AI/ML": 0, "Software": 1, "Data": 2}


@dataclass
class Filters:
    locations: list[str] = field(default_factory=list)
    include_remote: bool = False
    class_year: str = ""
    include_closed: bool = False
    include_graduate: bool = False
    categories: list[str] = field(default_factory=list)
    applied: set[tuple[str, str]] = field(default_factory=set)


def filter_jobs(jobs: Iterable[Job], f: Filters) -> list[Job]:
    """Apply every filter, annotate the survivors and sort them by track."""
    out: list[Job] = []
    seen: set[tuple[str, str, str]] = set()
    for job in jobs:
        if f.categories and not any(c.lower() in job.category.lower() for c in f.categories):
            continue
        if job.closed and not f.include_closed:
            continue
        if not f.include_graduate and is_graduate_only(job):
            continue
        if not location_matches(job.location, f.locations, f.include_remote):
            continue
        named = class_years_named(job.role)
        if f.class_year and named and f.class_year.lower() not in named:
            continue
        status = applied_status(job, f.applied)
        if status == "applied":
            continue
        key = (normalize_key(job.company), normalize_key(job.role), normalize_key(job.location))
        if key in seen:  # same posting listed twice (e.g. in two sections)
            continue
        seen.add(key)
        job.track = classify_track(job)
        job.notes = []
        if status == "company":
            job.notes.append("already applied to another role here")
        if job.citizens_only:
            job.notes.append("citizenship required")
        if job.no_sponsorship:
            job.notes.append("no sponsorship")
        if job.closed:
            job.notes.append("closed")
        if named:
            job.notes.append("for " + "/".join(y for y in CLASS_YEARS if y in named))
        out.append(job)
    out.sort(key=lambda j: TRACK_ORDER.get(j.track, 9))  # stable: keeps list order within a track
    return out


# --------------------------------------------------------------------------------------------
# Output
# --------------------------------------------------------------------------------------------

COLUMNS = ("track", "company", "role", "location", "age", "notes", "link")


def _row(job: Job) -> dict[str, str]:
    return {
        "track": job.track,
        "company": job.company,
        "role": job.role,
        "location": job.location,
        "age": job.age,
        "notes": "; ".join(job.notes),
        "link": job.link,
    }


def render(jobs: Sequence[Job], fmt: str = "table") -> str:
    """Render jobs as a Markdown table (default), CSV or JSON."""
    if fmt == "json":
        return json.dumps([asdict(j) for j in jobs], indent=2, ensure_ascii=False) + "\n"
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(_row(j) for j in jobs)
        return buf.getvalue()
    lines = ["| # | " + " | ".join(c.capitalize() for c in COLUMNS) + " |",
             "|" + " --- |" * (len(COLUMNS) + 1)]
    for i, job in enumerate(jobs, 1):
        cells = [str(i)] + [v.replace("|", "/") for v in _row(job).values()]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------------


def build_arg_parser(description: str) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=description)
    p.add_argument("readme", help="path to a local copy of the list's README.md")
    p.add_argument("--location", "-l", action="append", default=[], metavar="TEXT",
                   help='keep roles whose location contains TEXT (repeatable), e.g. "Chicago"')
    p.add_argument("--remote", action="store_true", help="also keep remote roles")
    p.add_argument("--class-year", choices=CLASS_YEARS, default="",
                   help="drop roles whose title targets other class years only")
    p.add_argument("--applied", metavar="FILE",
                   help="CSV or text list of roles already applied to; matches are skipped")
    p.add_argument("--include-closed", action="store_true", help="keep roles marked closed")
    p.add_argument("--include-graduate", action="store_true",
                   help="keep graduate-only roles (dropped by default)")
    p.add_argument("--format", choices=("table", "csv", "json"), default="table")
    return p


def filters_from_args(args: argparse.Namespace) -> Filters:
    return Filters(
        locations=args.location,
        include_remote=args.remote,
        class_year=args.class_year,
        include_closed=args.include_closed,
        include_graduate=args.include_graduate,
        categories=getattr(args, "category", []) or [],
        applied=load_applied(args.applied) if args.applied else set(),
    )
