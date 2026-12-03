# job-application-agent

A human-in-the-loop AI agent that finds internships and fills out job applications in a
**visible** browser, built as reusable [Claude Code](https://docs.claude.com/en/docs/claude-code)
skills plus small helper scripts.

> Work in progress, built in public over 7 days. See [docs/PROGRESS.md](docs/PROGRESS.md).

[![CI](https://github.com/zlsamwang/job-application-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/zlsamwang/job-application-agent/actions/workflows/ci.yml)

**Progress: 6/7 days, 12/14 commits (86%)**

## Vision

Applying to internships means retyping the same facts into dozens of different applicant tracking
systems (Workday, iCIMS, SuccessFactors, Greenhouse, ...). This project lets an AI agent do the
tedious part, typing your name, dates and education, while **you stay in control** of every
decision that matters. The agent works in a real browser window you can watch, and it stops
whenever it is unsure.

It is not a "mass apply" bot. It is a careful assistant for one application at a time.

## How it works

1. **Your data stays local.** You keep a private `profile.yaml` (facts about you) and `answers.md`
   (approved answers to common questions). Both are git-ignored. Fictional templates live in
   [`examples/`](examples/).
2. **Find jobs** ([`find-jobs` skill](.claude/skills/find-jobs/SKILL.md)). Helper scripts parse public internship
   lists, filter by location, remote status and class year, drop graduate-only roles and skip
   jobs you have already applied to. The result is a shortlist for you to review.
3. **Apply** ([`apply-job` skill](.claude/skills/apply-job/SKILL.md)). You give the agent one posting URL. It opens
   the page in a dedicated Chrome profile, reads the job description, checks your application log
   for duplicates, and fills each form page using only your profile and answer bank.
4. **Checkpoints.** The agent stops and asks you whenever a value is missing, a question is legal,
   immigration, consent or signature related, a CAPTCHA appears, or the next click would submit.
5. **Log.** After you confirm submission, the agent appends a row to your local `applications.csv`.

## Safety principles

- **Human in the loop.** Nothing is submitted without your explicit confirmation.
- **No guessing.** Missing or `TODO` values mean "stop and ask", never "make something up".
- **Legal questions belong to you.** By default the agent stops on sponsorship, work authorization,
  background-check consent, e-signatures and similar questions. Any standing answers you choose
  to give it live in an optional `policy:` block in your own private profile
  (see [docs/CONFIGURATION.md](docs/CONFIGURATION.md)).
- **No CAPTCHA solving.** hCaptcha, reCAPTCHA and similar challenges are always completed by you.
- **No stored passwords.** Credentials are never written to files; when needed they are read from
  an environment variable at runtime.
- **No LinkedIn or Handshake automation.** Those platforms are out of scope.
- **Private by default.** All personal data files are git-ignored, and every commit is scanned for
  personal data and credentials.

The full list of checkpoints, ethics notes and scanner usage is in [docs/SAFETY.md](docs/SAFETY.md).

## Repository layout

```
.claude/skills/   Claude Code skills (apply-job, find-jobs)
tools/            helper scripts (job-list parsers, browser runtime, scanner)
tests/            unit tests and fake fixture files
docs/             progress log, configuration and safety docs, ATS playbooks (docs/ats/)
examples/         fictional "Alex Example" data files to copy and edit
```

## Development

```
python -m pip install -r requirements-dev.txt
python -m pip install -r tools/browser/requirements.txt   # optional: Playwright for browser tests
python -m pytest          # unit tests, using only fake fixtures in tests/fixtures/
python -m ruff check .    # lint
python tools/check_no_secrets.py --require-terms   # scan staged changes (see docs/SAFETY.md)
git config --local core.hooksPath tools/hooks       # run the scanner and lint before every commit
```

The sample [pre-commit hook](tools/hooks/README.md) needs your private, git-ignored
`.personal-terms.txt`. [CI](.github/workflows/ci.yml) runs lint, the scanner (generic checks) and
all tests, including the headless-Chrome browser tests, on Python 3.10 and 3.13 for every push.

## Roadmap

| Day | Focus | Status |
| --- | --- | --- |
| 1 | Foundation: repo, ignore rules, README, example data | done |
| 2 | `apply-job` skill and configurable `policy:` section | done |
| 3 | `find-jobs` skill, job-list parsers and their tests | done |
| 4 | Browser runtime: Chrome launcher and Playwright-over-CDP helpers | done |
| 5 | ATS playbooks (Workday, iCIMS, SuccessFactors, Greenhouse) and helpers | done |
| 6 | `SAFETY.md`, personal-data scanner, pre-commit hook, CI workflow | done |
| 7 | Final docs, changelog, contributing guide, release v0.1.0 | planned |

## License

[MIT](LICENSE)
