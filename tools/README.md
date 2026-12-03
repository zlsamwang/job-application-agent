# tools

Helper scripts used by the skills. They use only the Python standard library (3.10+), read local
files and never touch the network.

| Script | Purpose |
| --- | --- |
| [`parse_simplify.py`](parse_simplify.py) | Parse a local copy of a SimplifyJobs internship list README into a filtered shortlist. |
| [`parse_speedy.py`](parse_speedy.py) | Parse a local copy of a SpeedyApply job list README into a filtered shortlist. |
| [`check_no_secrets.py`](check_no_secrets.py) | Scan staged changes (or all tracked files) for private files, credentials, real-looking emails and phone numbers, and your own private terms. See [`../docs/SAFETY.md`](../docs/SAFETY.md#the-personal-data-scanner). |
| [`joblists.py`](joblists.py) | Shared model, filters (location, remote, class year, graduate-only, closed), de-duplication against your applied list, and table/CSV/JSON output. |

Example:

```
python -X utf8 tools/parse_simplify.py path/to/README.md     --location Chicago --remote --class-year sophomore --applied applications.csv
```

Run either parser with `--help` for every option. Unit tests live in [`../tests/`](../tests/) and use only
fake fixture files. See the
[`find-jobs` skill](../.claude/skills/find-jobs/SKILL.md) for how they fit into a search.

Git hooks: [`hooks/`](hooks/README.md) has a sample `pre-commit` hook that runs the scanner and
ruff before every commit.

Browser runtime: [`browser/`](browser/) starts a visible Chrome with a remote-debugging port and a
dedicated profile (`start-chrome.ps1`), and `cdp_helpers.py` attaches to it with Playwright to
list fields, fill by label and read values back; `ats_helpers.py` adds the ATS patterns from
[`../docs/ats/`](../docs/ats/README.md) (state probe, exact custom dropdowns, lazy lists, iCIMS widgets,
iframes, guarded button clicks). The browser helpers are the only part that needs
a third-party package (`browser/requirements.txt`). See [`browser/README.md`](browser/README.md).
