# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `AGENTS.md`: entry point for AI agents other than Claude Code (for example OpenAI Codex or
  Cursor). It maps each request to the matching skill, repeats the hard safety rules and lists the
  helper scripts.
- README: FAQ entry on using other agents; `AGENTS.md` in the repository layout.

## [0.1.0] - 2026-12-04

First public release, built in public over 7 days (see [docs/PROGRESS.md](docs/PROGRESS.md)).

### Added

- **Skills**
  - `apply-job`: fill one job application in a visible browser with an 8-step flow (duplicate
    check, read posting, fit check, resume choice, fill from profile with read-back, draft-and-approve
    open answers, stop before submit, log the result) and a checkpoint table that stops for legal,
    immigration, consent, signature, CAPTCHA, sign-in and submit steps.
  - `find-jobs`: read-only shortlist builder from public internship lists and limited web search;
    never automates LinkedIn or Handshake.
- **Configuration**
  - Fictional "Alex Example" templates: `examples/profile.example.yaml`,
    `examples/answers.example.md`, `examples/applications.example.csv`.
  - Optional `policy:` block (every key defaults to `ask`) and optional `eeo:` block.
  - `docs/CONFIGURATION.md` documenting every profile, answers and log field.
- **Job-list parsers**
  - `tools/parse_simplify.py` and `tools/parse_speedy.py` on a shared `tools/joblists.py`:
    location, remote, class-year, graduate-only and closed filters, de-duplication against an
    applied list (CSV or text), and table, CSV or JSON output. Standard library only.
- **Browser runtime**
  - `tools/browser/start-chrome.ps1`: visible Chrome with a remote-debugging port bound to
    `127.0.0.1` and a dedicated, git-ignored profile; reuses a running debug Chrome; `-DryRun`.
  - `tools/browser/cdp_helpers.py`: attach with Playwright over CDP, list form fields, fill by
    exact label with read-back, read values, sanitized screenshots, and passwords only from the
    `JOB_AGENT_PASSWORD` environment variable.
  - `tools/browser/ats_helpers.py`: ATS detection, page status probe, exact custom-dropdown and
    lazy-list picking, iCIMS widgets, iframe lookup, and button clicks that refuse submit-like
    buttons without user confirmation.
- **ATS playbooks**: `docs/ats/` with shared patterns and playbooks for Workday, iCIMS,
  SAP SuccessFactors and Greenhouse.
- **Safety**
  - `docs/SAFETY.md`: human-in-the-loop checkpoints, what the tool never does, terms-of-service
    and ethics notes.
  - `tools/check_no_secrets.py`: scans staged changes or all tracked files for private files,
    token formats, literal secrets, real-looking emails and phone numbers, and the user's private
    terms, with masked output.
  - Sample pre-commit hook in `tools/hooks/` and a `.gitignore` covering every private data file.
- **Quality**
  - 228 unit tests using only fake fixtures, including headless-Chrome tests on fake forms.
  - GitHub Actions CI running ruff, the scanner and the tests on Python 3.10 and 3.13.
- **Docs**: README with Mermaid architecture diagram, quick start, configuration reference,
  fictional example run, FAQ, limitations and roadmap; `CONTRIBUTING.md`; this changelog.

### Fixed

- `load_applied` no longer mistakes a text list for CSV when its first line mentions "Company,"
  (found by the parser tests before release).
- `screenshot_path` treats both `/` and `\` as path separators on every platform (found by CI
  before release).

[Unreleased]: https://github.com/zlsamwang/job-application-agent/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/zlsamwang/job-application-agent/releases/tag/v0.1.0
