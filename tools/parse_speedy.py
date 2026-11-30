"""Parse a local copy of a SpeedyApply job list README into a filtered shortlist.

The SpeedyApply lists (for example `speedyapply/2027-SWE-College-Jobs`) publish Markdown tables,
one per section (such as "FAANG+", "Quant" and "Other"), with columns like:

    | Company | Position | Location | Salary | Posting | Age |

Column order and the set of columns vary between lists and sections, so this parser finds
columns by their header names instead of their positions. Company and posting cells may contain
HTML links; the posting link is used as the application URL.

Download the README yourself into its own folder, then run, for example:

    python -X utf8 tools/parse_speedy.py path/to/README.md \
        --location Chicago --remote --class-year sophomore --applied applications.csv

Graduate-only roles (by title, e.g. "PhD" or "Master's") are dropped by default. This script
never touches the network.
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

# Header names that map to each Job field (lowercase, compared after cleaning).
HEADER_ALIASES = {
    "company": ("company", "employer"),
    "role": ("position", "role", "title", "job title"),
    "location": ("location", "locations"),
    "salary": ("salary", "pay", "compensation"),
    "link": ("posting", "apply", "application", "link"),
    "age": ("age", "posted", "date posted", "date"),
}


def split_row(line: str) -> list[str]:
    """Split a Markdown table row into raw cells, keeping '|' that sit inside HTML tags."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    cells, depth, current = [], 0, []
    for ch in body:
        if ch == "<":
            depth += 1
        elif ch == ">" and depth:
            depth -= 1
        if ch == "|" and depth == 0:
            cells.append("".join(current))
            current = []
        else:
            current.append(ch)
    cells.append("".join(current))
    return [c.strip() for c in cells]


def map_headers(cells: list[str]) -> dict[str, int]:
    """Return {field: column index} for the header cells that are recognised."""
    mapping: dict[str, int] = {}
    for index, cell in enumerate(cells):
        name = clean_cell(cell).lower()
        for field_name, aliases in HEADER_ALIASES.items():
            if field_name not in mapping and name in aliases:
                mapping[field_name] = index
    return mapping


def _is_separator(line: str) -> bool:
    return bool(re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", line.strip()))


def parse_speedy(text: str) -> list[Job]:
    """Return every row of every recognised table, without filtering."""
    jobs: list[Job] = []
    lines = text.splitlines()
    category = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            category = re.sub(r"[^\w &+/()-]", "", line.lstrip("#")).strip()
        is_table_start = (
            line.strip().startswith("|") and i + 1 < len(lines) and _is_separator(lines[i + 1])
        )
        if not is_table_start:
            i += 1
            continue
        columns = map_headers(split_row(line))
        i += 2
        while i < len(lines) and lines[i].strip().startswith("|"):
            if "company" in columns and "role" in columns:
                cells = split_row(lines[i])

                def cell(name: str, cells: list[str] = cells, cols: dict = columns) -> str:
                    idx = cols.get(name)
                    return cells[idx] if idx is not None and idx < len(cells) else ""

                company = clean_cell(cell("company"))
                role = clean_cell(cell("role"))
                if company and role:
                    jobs.append(
                        Job(
                            company=company,
                            role=role,
                            location=clean_cell(cell("location")),
                            link=first_link(cell("link")) or first_link(cell("company")),
                            age=clean_cell(cell("age")),
                            salary=clean_cell(cell("salary")),
                            category=category,
                            source="speedy",
                            closed="🔒" in lines[i],
                        )
                    )
            i += 1
    return jobs


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser(__doc__.split("\n", 1)[0])
    args = parser.parse_args(argv)
    text = Path(args.readme).read_text(encoding="utf-8")
    jobs = parse_speedy(text)
    kept = filter_jobs(jobs, filters_from_args(args))
    sys.stdout.write(render(kept, args.format))
    print(f"parsed {len(jobs)} rows, kept {len(kept)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
