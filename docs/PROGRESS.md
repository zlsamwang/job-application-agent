# Build progress

Progress: 7/7 days, 14/14 commits (100%)

This project is built in public over 7 days, two commits per day (Part A, then Part B).
Each commit is a self-contained, working step.

## Checklist

### Day 1: Foundation
- [x] A: Repository, MIT license, `.gitignore` for private files, folder layout, this progress file
- [x] B: README (vision, how it works, safety principles, roadmap) and the three `*.example.*` files for "Alex Example"

### Day 2: The `apply-job` skill
- [x] A: Generic `apply-job` skill: step-by-step flow and checkpoint rules
- [x] B: Configurable `policy:` section (default: stop and ask) and `docs/CONFIGURATION.md`

### Day 3: The `find-jobs` skill and parsers
- [x] A: `find-jobs` skill, `tools/parse_simplify.py`, `tools/parse_speedy.py`
- [x] B: Fake fixtures and unit tests for both parsers

### Day 4: Browser runtime
- [x] A: `tools/browser/` PowerShell Chrome launcher (remote-debugging port, dedicated profile) and docs
- [x] B: Python Playwright-over-CDP helper library, requirements file, tests for pure functions

### Day 5: ATS playbooks
- [x] A: `docs/ats/` playbooks for Workday, iCIMS, SAP SuccessFactors, Greenhouse
- [x] B: Reusable browser helpers for the documented patterns, with tests

### Day 6: Safety and quality
- [x] A: `docs/SAFETY.md` and `tools/check_no_secrets.py` with tests
- [x] B: Pre-commit hook sample and GitHub Actions workflow (lint, tests, scanner)

### Day 7: Polish and release
- [x] A: Final README (Mermaid architecture, quick start, config reference, fictional example run, FAQ, limitations, roadmap)
- [x] B: `CHANGELOG.md`, `CONTRIBUTING.md`, repo description and topics, release `v0.1.0`

## Log

### 2026-11-28: Day 1, Part A
- Changed: created the public repository with an MIT license; added a `.gitignore` that excludes every private data file (profile, answers, application log, shortlists, cover letters, browser profile, PDFs, screenshots, env files); added the folder layout `.claude/skills/`, `tools/`, `docs/`, `examples/`, each with a short README; added this progress file with the full 14-commit checklist.
- Verified: `git check-ignore` confirms each private file name is ignored; staged diff passed the personal-data and credential scan.
- Next: Day 1, Part B (README and fictional example data files).

### 2026-11-28: Day 1, Part B
- Changed: wrote the README (vision, how it works, safety principles, repository layout, roadmap); added fictional example data for "Alex Example": `examples/profile.example.yaml`, `examples/answers.example.md`, `examples/applications.example.csv`.
- Verified: the YAML parses, the CSV has 8 columns on every row, the example files are not git-ignored while the real file names are; staged diff passed the personal-data and credential scan.
- Next: Day 2, Part A (generic `apply-job` skill).

#### Day 1 summary
- Progress: 1/7 days, 2/14 commits.
- `Day 1 (A): Set up repository foundation and private-data ignore rules`: public repo with MIT license, `.gitignore` for all private data, folder layout with READMEs, this checklist. Verified ignore rules with `git check-ignore` and a clean scan.
- `Day 1 (B): Add README and fictional Alex Example data files`: README and three example files. Verified YAML and CSV parse and a clean scan.
- Blocked: nothing.
- Tomorrow: Day 2 (A) generic `apply-job` skill; Day 2 (B) configurable `policy:` section and `docs/CONFIGURATION.md`.

### 2026-11-29: Day 2, Part A
- Changed: added `.claude/skills/apply-job/SKILL.md`, a generic, English skill with an 8-step flow (duplicate check, read posting, fit check on dates and eligibility, resume choice, fill from profile with read-back, draft-and-approve open answers, stop before final submit, log the result), a checkpoint table (legal, immigration, consent, signature, CAPTCHA, sign-in and submit all stop and ask), account rules (no credentials in files) and generic browser tips. All personal details and personal policies from the private original were removed.
- Verified: YAML front matter parses with `name` and `description`; every file the skill references exists in `examples/` or is marked as planned; staged diff passed the personal-data and credential scan.
- Next: Day 2, Part B (configurable `policy:` section and `docs/CONFIGURATION.md`).

### 2026-11-29: Day 2, Part B
- Changed: added an optional `policy:` block (default `ask` for every key) and an optional `eeo:` block to `examples/profile.example.yaml`; wired both into the `apply-job` checkpoint table and added a "The `policy:` block" section to the skill (clear-meaning match only, exact option match, never derive answers from other facts, list every policy answer before submit; NDAs and non-competes always ask); added `docs/CONFIGURATION.md` describing every profile, answers and log field.
- Verified: the example profile parses; every `policy` key defaults to `ask`; every `policy` and `eeo` key and every top-level profile key is documented in `docs/CONFIGURATION.md`; every `policy.*` reference in the skill and docs is a real key; the skill's relative link resolves; staged diff passed the personal-data and credential scan.
- Next: Day 3, Part A (`find-jobs` skill, `tools/parse_simplify.py`, `tools/parse_speedy.py`).

#### Day 2 summary
- Progress: 2/7 days, 4/14 commits.
- `Day 2 (A): Add generic apply-job skill with checkpoint rules` (commit `0b1a670`): 8-step apply flow, checkpoint table, account rules, generic browser tips. Verified front matter parses and a clean scan.
- `Day 2 (B): Add configurable policy block and configuration guide` (this commit): `policy:` and `eeo:` blocks defaulting to `ask`, skill rules for applying them, `docs/CONFIGURATION.md`. Verified YAML parses, all keys documented and cross-referenced, clean scan.
- Blocked: nothing.
- Tomorrow: Day 3 (A) `find-jobs` skill and the two job-list parsers; Day 3 (B) fake fixtures and unit tests for both parsers.

### 2026-11-30: Day 3, Part A
- Changed: added `.claude/skills/find-jobs/SKILL.md`, a generic, read-only skill (read the user's own preferences, parse public lists locally, limited web search, rate limits, per-posting checks, shortlist table; never LinkedIn or Handshake, stop on CAPTCHAs). Added `tools/parse_simplify.py` (HTML tables, emoji markers, `↳` rows, multi-location cells) and `tools/parse_speedy.py` (Markdown tables, columns found by header name), sharing `tools/joblists.py`: location and remote filters, class-year filter, graduate-only and closed exclusion, de-duplication against a CSV or text applied list, track sorting, Markdown/CSV/JSON output. Added `pyproject.toml` with the ruff lint settings.
- Verified: ran both parsers on small throwaway fake lists covering every filter (location, `--remote`, `--class-year`, `--applied`, closed, graduate-only, `--category`, all three output formats, and Python isolated mode `-I`); spot-checked that "Senior Engineer Intern" and "Undergraduate" are not misread as class-year or graduate-only; `ruff check tools/` passes; staged diff passed the personal-data and credential scan.
- Next: Day 3, Part B (committed fake fixtures and unit tests for both parsers).

### 2026-11-30: Day 3, Part B
- Changed: added `tests/fixtures/` with fake, clearly labeled sample lists in the SimplifyJobs and SpeedyApply formats (fictional companies, `example.*` URLs) and fake applied lists in CSV and text form; added `tests/test_joblists.py`, `tests/test_parse_simplify.py` and `tests/test_parse_speedy.py` (52 tests covering cell cleaning, link choice, track classification, graduate-only and class-year detection, location and remote matching, applied-list loading and matching, the full filter pipeline, all output formats and both command lines); added `requirements-dev.txt` (pytest, ruff) and pytest settings in `pyproject.toml`; added a Development section to the README.
- Fixed: `load_applied` treated a text list as CSV when its first line merely mentioned "Company,"; it now checks for a real `company` CSV header column. Found by the new tests.
- Verified: `python -m pytest` passes (52 passed); `python -m ruff check .` passes; the fixture files are not git-ignored; staged diff passed the personal-data and credential scan.
- Next: Day 4, Part A (`tools/browser/` PowerShell Chrome launcher and docs).

#### Day 3 summary
- Progress: 3/7 days, 6/14 commits.
- `Day 3 (A): Add find-jobs skill and SimplifyJobs/SpeedyApply list parsers` (commit `e62df81`): read-only `find-jobs` skill; `parse_simplify.py` and `parse_speedy.py` on a shared `joblists.py` with location, remote, class-year, graduate-only, closed and applied-list filters and table/CSV/JSON output; ruff settings. Verified by running both parsers over every filter on throwaway fake lists, ruff, and a clean scan.
- `Day 3 (B): Add parser fixtures and unit tests` (this commit): fake fixtures, 52 unit tests, dev requirements, one parser bug fixed. Verified all tests and lint pass and a clean scan.
- Blocked: nothing.
- Tomorrow: Day 4 (A) PowerShell Chrome launcher with a remote-debugging port and a dedicated profile, plus docs; Day 4 (B) Playwright-over-CDP helper library, requirements file and tests for its pure functions.

### 2026-12-01: Day 4, Part A
- Changed: added `tools/browser/start-chrome.ps1`, a PowerShell launcher that starts a visible Chrome with a remote-debugging port bound to `127.0.0.1` and a dedicated, git-ignored profile directory (`<repo>/chrome-profile` by default); it auto-detects `chrome.exe`, reuses an already running debug Chrome instead of starting a second one, waits for the port with a timeout, and has a `-DryRun` mode. Added `tools/browser/README.md` (usage, options, macOS/Linux equivalent, why a dedicated profile, safety notes, troubleshooting) and pointed the `apply-job` skill and `tools/README.md` at it.
- Verified: the script parses with no errors in Windows PowerShell 5.1; `-DryRun` prints the expected command line; an out-of-range `-Port` and a missing `-ChromePath` both fail with clear errors; a real launch on port 9333 with a throwaway profile opened the port and `/json/version` answered, a second run reused it, and the test browser was closed afterwards; staged diff passed the personal-data and credential scan.
- Next: Day 4, Part B (Playwright-over-CDP helper library, requirements file, tests for pure functions).

### 2026-12-01: Day 4, Part B
- Changed: added `tools/browser/cdp_helpers.py`: `attach` (context manager that connects to the debug Chrome over CDP and leaves the window open), `open_page`, `list_fields` (one round-trip listing every visible input, select and textarea with label, type, value and a `required` flag; password values masked), `fill_by_label` and `fill_many_by_label` (exact label match, native selects by exact option text, read-back after every write), `read_values`, `screenshot` (sanitized names in the git-ignored `screenshots/` folder) and `password_from_env` (`JOB_AGENT_PASSWORD`, never a file). Added `tools/browser/requirements.txt` (Playwright), `tests/test_cdp_helpers.py`, and usage docs in `tools/browser/README.md`; pointed the `apply-job` skill at the helpers.
- Verified: `python -m pytest` passes (99 passed: 52 parser tests and 47 helper tests). The two browser tests drove a headless Chrome with a throwaway profile over CDP against a fake form: labels and required flags read correctly, hidden and submit inputs ignored, fills read back, the password value never appeared in any listing, "Name" did not match "Last Name", an inexact select option and a truncated value both raised. With Playwright blocked, the browser test is skipped and the rest pass. `python -m ruff check .` passes; no headless Chrome was left running; staged diff passed the personal-data and credential scan.
- Next: Day 5, Part A (`docs/ats/` playbooks for Workday, iCIMS, SAP SuccessFactors and Greenhouse).

#### Day 4 summary
- Progress: 4/7 days, 8/14 commits.
- `Day 4 (A): Add PowerShell Chrome launcher with remote debugging and dedicated profile` (commit `bb8169a`): `start-chrome.ps1` (port bound to 127.0.0.1, dedicated git-ignored profile, reuse of a running debug Chrome, `-DryRun`) and `tools/browser/README.md`. Verified parse, dry run, error cases and a real launch on a test port.
- `Day 4 (B): Add Playwright-over-CDP helper library with read-back and tests` (this commit): `cdp_helpers.py`, its requirements file, 47 tests including a headless-Chrome run on a fake form. Verified all 99 tests and lint pass and a clean scan.
- Blocked: nothing.
- Tomorrow: Day 5 (A) ATS playbooks for Workday, iCIMS, SAP SuccessFactors and Greenhouse; Day 5 (B) reusable browser helpers for those patterns, with tests.

### 2026-12-02: Day 5, Part A
- Changed: added `docs/ats/` with an index of shared patterns (state probe first, custom and lazy-loaded dropdowns, iframes, unreliable resume parsing, changing ids, hidden duplicates, role-based button clicks, condition waits, dependent values that reset) and four playbooks: `workday.md`, `icims.md`, `successfactors.md`, `greenhouse.md`. Each covers the entry flow, quirks, exact-match option pitfalls and the steps a human must do (CAPTCHAs, sign-in and account creation, legal, immigration, consent and signature questions, final submit). The notes were sanitized from private working notes: no employer names, personal answers or account details. The Greenhouse playbook is written as generic guidance to check, since the private notes had little Greenhouse detail. Pointed the `apply-job` skill and `docs/README.md` at the playbooks.
- Verified: every relative Markdown link in `docs/ats/`, `docs/README.md` and the skill resolves; every playbook has the four sections (entry flow, quirks, exact-match pitfalls, human steps); `python -m pytest` and `python -m ruff check .` still pass; staged diff passed the personal-data and credential scan.
- Next: Day 5, Part B (reusable browser helpers for these patterns, with tests).

### 2026-12-02: Day 5, Part B
- Changed: added `tools/browser/ats_helpers.py` with helpers for the playbook patterns: `detect_ats` and `playbook_for` (by host name only), `page_status` (submitted, closed, CAPTCHA and validation errors across all frames), `wait_until`, `frame_with`, `pick_custom_option` (exact full-text option match with read-back), `type_and_pick` (key-by-key typing for lazy-loaded lists), `icims_pick`, `click_button` (by role and exact name; refuses submit-like buttons unless the user confirmed), `find_resets`, and pure helpers `month_year`, `suffix_selector`, `icims_selectors`. Added `tests/test_ats_helpers.py`; moved the headless-Chrome fixture into `tests/conftest.py` so both browser test files share it. Documented the helpers in `tools/browser/README.md`, `tools/README.md`, `docs/ats/README.md` and the `apply-job` skill.
- Verified: `python -m pytest` passes (144 passed: 99 earlier tests and 45 new ones). The new browser test drove a headless Chrome with a throwaway profile over a fake page: "Male" was picked without touching "Female" and an inexact option raised and closed the list; a lazy list loaded only on key events and the exact school was picked; an iCIMS-style widget inside an iframe was found and set, and a partial title raised; "Save and Continue" was clicked by role while the progress-bar "Submit" text was ignored; `click_button("Submit")` raised `ConfirmationRequired` until `user_confirmed=True`, after which `page_status` reported submitted. `python -m ruff check .` passes; no headless Chrome was left running; staged diff passed the personal-data and credential scan.
- Next: Day 6, Part A (`docs/SAFETY.md` and `tools/check_no_secrets.py` with tests).

#### Day 5 summary
- Progress: 5/7 days, 10/14 commits.
- `Day 5 (A): Add ATS playbooks for Workday, iCIMS, SuccessFactors and Greenhouse` (commit `ff5c2dd`): `docs/ats/` index of shared patterns and four playbooks (entry flow, quirks, exact-match pitfalls, human steps), sanitized from private notes. Verified links, required sections, tests, lint and a clean scan.
- `Day 5 (B): Add ATS browser helpers for playbook patterns with tests` (this commit): `ats_helpers.py`, 45 tests including a headless-Chrome run on a fake page, shared Chrome fixture, docs. Verified all 144 tests and lint pass and a clean scan.
- Blocked: nothing.
- Tomorrow: Day 6 (A) `docs/SAFETY.md` and `tools/check_no_secrets.py` with tests; Day 6 (B) pre-commit hook sample and a GitHub Actions workflow running lint, tests and the scanner.

### 2026-12-03: Day 6, Part A
- Changed: added `docs/SAFETY.md` (human-in-the-loop checkpoint table, what the tool never does, terms-of-service and ethics notes, keeping data private, scanner usage, reporting problems). Added `tools/check_no_secrets.py`, the pre-commit scan as a real script: it checks the lines added in the staged diff (or `--all` tracked files, or given files) for private files even when force-added, well-known token formats, literal values assigned to secret-like names (placeholders, env lookups and code references are not reported), real-looking emails and phone numbers (example domains, GitHub no-reply addresses and 555 numbers allowed), and the user's own terms from a private, git-ignored `.personal-terms.txt` or the `JOB_AGENT_SCAN_TERMS` variable. Matches are masked in the output; `--require-terms` fails when no terms are loaded. Added `tests/test_check_no_secrets.py`, ignored `.personal-terms.txt`, and linked the new files from the README, `docs/README.md` and `tools/README.md`.
- Verified: `python -m pytest` passes (223 passed: 144 earlier tests and 79 new ones, including a throwaway git repository where only newly added lines are reported and a force-added `profile.yaml` is caught); `python -m ruff check .` passes; `check_no_secrets.py --all` with a private terms list is clean on every tracked file, and the same list flags the private source profile (masked output, file not copied); the checkpoint table matches the `apply-job` skill; staged diff passed the scanner and the manual personal-data and credential grep.
- Next: Day 6, Part B (pre-commit hook sample and GitHub Actions workflow running lint, tests and the scanner).
### 2026-12-03: Day 6, Part B
- Changed: added `.github/workflows/ci.yml` (on every push, pull request and manual run; Python 3.10 and 3.13 on Ubuntu; read-only permissions; installs dev and browser requirements, then runs `ruff check .`, `check_no_secrets.py --all` and `pytest`, with the browser tests using the runner's preinstalled Chrome headless). Added the sample hook `tools/hooks/pre-commit` (runs the scanner with `--require-terms` on the staged changes and ruff on staged Python files; optional tests with `JOB_AGENT_HOOK_TESTS=1`) with `tools/hooks/README.md`, and `tests/test_pre_commit_hook.py`, which runs the hook in a throwaway repository. Added a CI badge and hook instructions to the README, and linked the hook from `docs/SAFETY.md` and `tools/README.md`.
- Fixed: `screenshot_path` (Day 4) now treats both `/` and `\` as separators on every platform. On Linux a Windows-style name such as `..\..\x` became `page.png` instead of `x.png`; still safe, but inconsistent. Found by the first CI run, on a temporary branch that was deleted afterwards and never merged; a new test covers mixed separators.
- Verified: `python -m pytest` passes locally (228 passed, including 4 hook tests); `python -m ruff check .` passes; the pre-check CI run passed lint, the scanner and 226 of 227 tests on both Python versions, with the browser tests running rather than skipped, and the one failure is the separator bug fixed here; this commit itself went through the installed pre-commit hook with a private terms list, and its staged diff passed the scanner and the manual personal-data and credential grep.
- Next: Day 7, Part A (final README: Mermaid architecture, quick start, configuration reference, fictional example run, FAQ, limitations, roadmap).

#### Day 6 summary
- Progress: 6/7 days, 12/14 commits.
- `Day 6 (A): Add safety guide and personal-data scanner with tests` (commit `a8902cd`): `docs/SAFETY.md` and `tools/check_no_secrets.py` (private files, token formats, literal secret assignments, real-looking emails and phones, private terms; masked output) with 79 tests. Verified all tests, lint, a clean `--all` scan with private terms, and a clean staged scan.
- `Day 6 (B): Add pre-commit hook sample and CI workflow` (this commit): CI workflow running lint, scanner and tests on Python 3.10 and 3.13; sample pre-commit hook with tests; a cross-platform fix in `screenshot_path` found by CI. Verified 228 tests and lint locally, a pre-check CI run, and the hook on this commit.
- Blocked: nothing.
- Tomorrow: Day 7 (A) final README and consistent docs; Day 7 (B) `CHANGELOG.md`, `CONTRIBUTING.md`, repository description and topics, release `v0.1.0`.

### 2026-12-04: Day 7, Part A
- Changed: rewrote the README as the final project page: table of contents, a Mermaid architecture diagram (private data, skills, tools, visible Chrome over CDP, ATS sites, scanner), a six-step quick start (install, copy the example files, enable the hook, find jobs, start Chrome, apply), a configuration reference for every data file and environment variable, a fully fictional example run (Workday-style flow with sign-in, resume-parse fix, a `policy: ask` stop, an approved draft answer, a CAPTCHA handed to the user and an explicit "submit"), an FAQ, limitations and a roadmap with ideas after v0.1.0. Made `PROGRESS.md` a link in `docs/README.md`.
- Verified: every relative Markdown link and heading anchor in the repository resolves (checked with a throwaway script); every environment variable, option and file name in the README matches the code (`JOB_AGENT_PASSWORD`, `JOB_AGENT_SCAN_TERMS` with `;`, `JOB_AGENT_HOOK_TESTS`, parser flags from `--help`, launcher parameters); `python -m pytest` and `python -m ruff check .` pass; staged diff passed the scanner and the manual personal-data and credential grep.
- Next: Day 7, Part B (`CHANGELOG.md`, `CONTRIBUTING.md`, repository description and topics, release `v0.1.0`).

### 2026-12-04: Day 7, Part B
- Changed: added `CHANGELOG.md` (Keep a Changelog format, full `0.1.0` entry with every feature and the two pre-release fixes) and `CONTRIBUTING.md` (non-negotiable safety rules, development setup, the same checks as CI, test and docs expectations, good first contributions, how to report bugs and safety problems with fictional data only). Set the package version to `0.1.0` in `pyproject.toml`; linked the changelog, contributing guide and release from the README and marked the build plan done; kept the existing repository description and set repository topics; release `v0.1.0` is tagged on this commit and published once CI passes on it.
- Verified: `python -m pytest` passes (228 passed); `python -m ruff check .` passes; `check_no_secrets.py --all` is clean; every relative Markdown link and heading anchor resolves; staged diff passed the scanner with the private terms list and the manual personal-data and credential grep.
- Next: nothing. The 7-day plan is complete; no further runs are needed.

#### Day 7 summary
- Progress: 7/7 days, 14/14 commits (100%).
- `Day 7 (A): Write final README with architecture, quick start and example run` (commit `8099fb9`): final README with a Mermaid architecture diagram, quick start, configuration reference, a fully fictional example run, FAQ, limitations and roadmap. Verified links, anchors and every documented option against the code, tests, lint and a clean scan.
- `Day 7 (B): Add changelog and contributing guide for v0.1.0` (this commit): `CHANGELOG.md`, `CONTRIBUTING.md`, version `0.1.0`, README and progress marked complete, repository topics, release `v0.1.0`. Verified 228 tests, lint, a clean full scan and a clean staged scan.
- Blocked: nothing.
- Tomorrow: nothing; the project is complete.
