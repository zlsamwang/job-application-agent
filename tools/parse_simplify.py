"""Parse a local copy of a SimplifyJobs internship list README into a filtered shortlist.

The SimplifyJobs lists (for example `SimplifyJobs/Summer2027-Internships`) publish each
category ("Software Engineering Internship Roles", "Data Science, AI & Machine Learning
Internship Roles", ...) as an HTML table with the columns Company, Role, Location, Application,
Age. Rows use emoji markers:

    🔒  application closed           🇺🇸  requires U.S. citizenship
    🛂  does not offer sponsorship   🎓  requires an advanced degree
    ↳   same company as the row above

Download the README yourself into its own folder, then run, for example:

    python -X utf8 tools/parse_simplify.py path/to/README.md \
        --location Chicago --location Atlanta --remote \
        --class-year sophomore --applied applications.csv

Graduate-only and closed roles are dropped by default. This script never touches the network.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from joblists import (  # noqa: E402  (import after sys.path setup)
    Job,
    build_arg_parser,
    clean_cell,
    filter_jobs,
    filters_from_args,
    first_link,
    render,
)

DEFAULT_CATEGORIES = ["Software", "Data Science"]

_SECTION_RE = re.compile(r"\n(?=#{2,3} )")
_ROW_RE = re.compile(r"<tr>(.*?)</tr>", re.S | re.I)
_CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)


def section_name(heading_line: str) -> str:
    """Heading text without '#' marks or emoji, e.g. 'Software Engineering Internship Roles'."""
    text = re.sub(r"[^\w &,/()-]", "", heading_line.lstrip("#"))
    return re.sub(r"\s+", " ", text).strip()


def parse_simplify(text: str) -> list[Job]:
    """Return every row from every '... Internship Roles' section, without filtering."""
    jobs: list[Job] = []
    for section in _SECTION_RE.split(text):
        heading = section.split("\n", 1)[0]
        if not heading.startswith("#") or "Internship Roles" not in heading:
            continue
        category = section_name(heading)
        previous_company = ""
        for row in _ROW_RE.findall(section):
            cells = _CELL_RE.findall(row)
            if len(cells) < 5:
                continue  # header or malformed row
            company = clean_cell(cells[0]).replace("🔥", "").strip()
            if company.startswith("↳") or not company:
                company = previous_company
            previous_company = company
            role = clean_cell(cells[1])
            jobs.append(
                Job(
                    company=company,
                    role=re.sub(r"[🇺🇸🛂🎓🔒]", "", role).strip(),
                    # Multi-location cells start with a "<N> locations" summary; drop it.
                    location=re.sub(r"^\d+ locations\s*", "", clean_cell(cells[2])),
                    link=first_link(cells[3], avoid=("simplify.jobs",)),
                    age=clean_cell(cells[4]),
                    category=category,
                    source="simplify",
                    closed="🔒" in row,
                    citizens_only="🇺🇸" in row,
                    no_sponsorship="🛂" in row,
                    graduate_only="🎓" in row,
                )
            )
    return jobs


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser(__doc__.split("\n", 1)[0])
    parser.add_argument(
        "--category", "-c", action="append", default=None, metavar="TEXT",
        help='keep sections whose heading contains TEXT (repeatable). '
             'Default: "Software" and "Data Science". Use --category "" for all sections.',
    )
    args = parser.parse_args(argv)
    if args.category is None:
        args.category = DEFAULT_CATEGORIES
    args.category = [c for c in args.category if c]

    text = Path(args.readme).read_text(encoding="utf-8")
    jobs = parse_simplify(text)
    kept = filter_jobs(jobs, filters_from_args(args))
    sys.stdout.write(render(kept, args.format))
    print(f"parsed {len(jobs)} rows, kept {len(kept)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
