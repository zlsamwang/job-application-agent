# Build progress

Progress: 1/7 days, 3/14 commits (21%)

This project is built in public over 7 days, two commits per day (Part A, then Part B).
Each commit is a self-contained, working step.

## Checklist

### Day 1: Foundation
- [x] A: Repository, MIT license, `.gitignore` for private files, folder layout, this progress file
- [x] B: README (vision, how it works, safety principles, roadmap) and the three `*.example.*` files for "Alex Example"

### Day 2: The `apply-job` skill
- [x] A: Generic `apply-job` skill: step-by-step flow and checkpoint rules
- [ ] B: Configurable `policy:` section (default: stop and ask) and `docs/CONFIGURATION.md`

### Day 3: The `find-jobs` skill and parsers
- [ ] A: `find-jobs` skill, `tools/parse_simplify.py`, `tools/parse_speedy.py`
- [ ] B: Fake fixtures and unit tests for both parsers

### Day 4: Browser runtime
- [ ] A: `tools/browser/` PowerShell Chrome launcher (remote-debugging port, dedicated profile) and docs
- [ ] B: Python Playwright-over-CDP helper library, requirements file, tests for pure functions

### Day 5: ATS playbooks
- [ ] A: `docs/ats/` playbooks for Workday, iCIMS, SAP SuccessFactors, Greenhouse
- [ ] B: Reusable browser helpers for the documented patterns, with tests

### Day 6: Safety and quality
- [ ] A: `docs/SAFETY.md` and `tools/check_no_secrets.py` with tests
- [ ] B: Pre-commit hook sample and GitHub Actions workflow (lint, tests, scanner)

### Day 7: Polish and release
- [ ] A: Final README (Mermaid architecture, quick start, config reference, fictional example run, FAQ, limitations, roadmap)
- [ ] B: `CHANGELOG.md`, `CONTRIBUTING.md`, repo description and topics, release `v0.1.0`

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
