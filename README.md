# job-application-agent

A human-in-the-loop AI agent that finds internships and fills out job applications in a
**visible** browser, built as reusable [Claude Code](https://docs.claude.com/en/docs/claude-code)
skills plus small helper scripts.

[![CI](https://github.com/zlsamwang/job-application-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/zlsamwang/job-application-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Progress: 7/7 days, 14/14 commits (100%)**. Built in public over 7 days; see the
[build log](docs/PROGRESS.md). Latest release:
[v0.1.0](https://github.com/zlsamwang/job-application-agent/releases/tag/v0.1.0)
([changelog](CHANGELOG.md)).

## Contents

- [Vision](#vision)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Safety principles](#safety-principles)
- [Quick start](#quick-start)
- [Configuration reference](#configuration-reference)
- [Example run (fictional)](#example-run-fictional)
- [Repository layout](#repository-layout)
- [Development](#development)
- [FAQ](#faq)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [License](#license)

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
2. **Find jobs** ([`find-jobs` skill](.claude/skills/find-jobs/SKILL.md)). Helper scripts parse public
   internship lists, filter by location, remote status and class year, drop graduate-only roles
   and skip jobs you have already applied to. The result is a shortlist for you to review.
3. **Apply** ([`apply-job` skill](.claude/skills/apply-job/SKILL.md)). You give the agent one posting
   URL. It opens the page in a dedicated Chrome profile, reads the job description, checks your
   application log for duplicates, and fills each form page using only your profile and answer
   bank, reading every value back after typing it.
4. **Checkpoints.** The agent stops and asks you whenever a value is missing, a question is legal,
   immigration, consent or signature related, a CAPTCHA appears, or the next click would submit.
5. **Log.** After you confirm submission, the agent appends a row to your local `applications.csv`.

## Architecture

```mermaid
flowchart LR
    subgraph private["Your machine (git-ignored)"]
        profile["profile.yaml<br/>(facts + optional policy:)"]
        answers["answers.md<br/>(approved answers)"]
        log["applications.csv<br/>(application log)"]
    end

    user(["You"])
    agent["Claude Code agent"]

    subgraph skills[".claude/skills/"]
        find["find-jobs<br/>(read-only)"]
        apply["apply-job<br/>(checkpointed)"]
    end

    subgraph tools["tools/"]
        parsers["parse_simplify.py<br/>parse_speedy.py<br/>joblists.py"]
        launcher["browser/start-chrome.ps1"]
        helpers["browser/cdp_helpers.py<br/>browser/ats_helpers.py"]
        scanner["check_no_secrets.py"]
    end

    chrome["Visible Chrome<br/>(dedicated profile,<br/>CDP on 127.0.0.1)"]
    ats["ATS sites<br/>Workday, iCIMS,<br/>SuccessFactors, Greenhouse"]
    lists["Public internship lists<br/>(local copy of README)"]

    user <-->|"requests, approvals,<br/>CAPTCHAs, final submit"| agent
    agent --> find --> parsers
    lists --> parsers
    parsers -->|shortlist| user
    agent --> apply --> helpers
    profile --> apply
    answers --> apply
    apply -->|"after you confirm"| log
    log -->|"de-duplication"| parsers
    launcher --> chrome
    helpers <-->|"Playwright over CDP"| chrome
    chrome <--> ats
    scanner -.->|"pre-commit hook + CI"| private
```

The scanner never reads your private files during a normal commit; it checks the staged diff so
that none of them, and none of your personal terms, can be committed by mistake.

## Safety principles

- **Human in the loop.** Nothing is submitted without your explicit confirmation.
- **No guessing.** Missing or `TODO` values mean "stop and ask", never "make something up".
- **Legal questions belong to you.** By default the agent stops on sponsorship, work authorization,
  background-check consent, e-signatures and similar questions. Any standing answers you choose
  to give it live in an optional `policy:` block in your own private profile
  (see [docs/CONFIGURATION.md](docs/CONFIGURATION.md#policy-optional)).
- **No CAPTCHA solving.** hCaptcha, reCAPTCHA and similar challenges are always completed by you.
- **No stored passwords.** Credentials are never written to files; when needed they are read from
  the `JOB_AGENT_PASSWORD` environment variable at runtime.
- **No LinkedIn or Handshake automation.** Those platforms are out of scope.
- **Private by default.** All personal data files are git-ignored, and every commit is scanned for
  personal data and credentials.

The full list of checkpoints, ethics notes and scanner usage is in [docs/SAFETY.md](docs/SAFETY.md).

## Quick start

Requirements: [Claude Code](https://docs.claude.com/en/docs/claude-code), Python 3.10+, Google
Chrome, and Windows PowerShell 5.1+ or PowerShell 7 for the launcher (on macOS or Linux, start
Chrome by hand as shown in [`tools/browser/README.md`](tools/browser/README.md)).

1. **Clone and install.**

   ```powershell
   git clone https://github.com/zlsamwang/job-application-agent.git
   cd job-application-agent
   python -m pip install -r tools/browser/requirements.txt
   ```

   No `playwright install` download is needed: the helpers attach to your own Chrome.

2. **Create your private data files** from the fictional templates. They are git-ignored.

   ```powershell
   Copy-Item examples/profile.example.yaml profile.yaml
   Copy-Item examples/answers.example.md answers.md
   Copy-Item examples/applications.example.csv applications.csv
   ```

   Replace every value with your own, delete the example rows from `applications.csv`, and leave
   anything you want to be asked about as `TODO`. Every field is explained in
   [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

3. **Protect your commits** (recommended if you fork the repository). Put your name, email,
   phone and other personal terms, one per line, in a private `.personal-terms.txt`, then:

   ```powershell
   git config --local core.hooksPath tools/hooks
   ```

4. **Find jobs.** Download the raw `README.md` of a public internship list, then either ask Claude
   Code to "use the find-jobs skill" or run a parser directly:

   ```powershell
   python -X utf8 tools/parse_simplify.py path/to/README.md --location Chicago --remote --class-year sophomore --applied applications.csv
   ```

5. **Start the visible browser** with a dedicated profile and a local debugging port:

   ```powershell
   .\tools\browser\start-chrome.ps1
   ```

6. **Apply to one job.** In Claude Code, from the repository root, say for example
   "Use the apply-job skill for https://jobs.example.com/12345". Watch the browser, answer the
   agent's questions, complete any CAPTCHA yourself, and say "submit" only when the review page is
   right.

## Configuration reference

| File | Purpose | Template | Reference |
| --- | --- | --- | --- |
| `profile.yaml` | The only source of facts about you: `personal`, `availability`, `class_standing`, `education`, `experience`, `projects`, `leadership`, `skills`, `certifications`, `resumes`, optional `eeo` and `policy` | [`profile.example.yaml`](examples/profile.example.yaml) | [CONFIGURATION.md](docs/CONFIGURATION.md#profileyaml) |
| `answers.md` | Approved skeleton answers to common open questions; `[TODO]` entries are never used | [`answers.example.md`](examples/answers.example.md) | [CONFIGURATION.md](docs/CONFIGURATION.md#answersmd) |
| `applications.csv` | Your application log, used for duplicate checks and by `--applied` | [`applications.example.csv`](examples/applications.example.csv) | [CONFIGURATION.md](docs/CONFIGURATION.md#applicationscsv) |
| `.personal-terms.txt` | Private terms the scanner must never let into a commit | none (write your own) | [SAFETY.md](docs/SAFETY.md#the-personal-data-scanner) |

Environment variables:

| Variable | Used by | Meaning |
| --- | --- | --- |
| `JOB_AGENT_PASSWORD` | `cdp_helpers.password_from_env` | A site password, read at runtime only and never written to a file. |
| `JOB_AGENT_SCAN_TERMS` | `check_no_secrets.py` | Extra private terms for the scanner, separated by `;` (alternative to `.personal-terms.txt`). |
| `JOB_AGENT_HOOK_TESTS` | `tools/hooks/pre-commit` | Set to `1` to also run the test suite before each commit. |

The `policy:` block defaults to `ask` for every key. Only set a key if you are sure you want the
same answer on every application; the agent lists every policy-based answer before you submit.

## Example run (fictional)

Everything below is made up: the person, the company and the posting. It shows the shape of a
session, not real output.

```text
You:    Use the apply-job skill for https://jobs.example.com/12345

Agent:  Checked applications.csv: no earlier application to Example Corp for this role.
        Read the posting: "Software Engineering Intern - Summer 2027", Springfield, ST.
        Fit check: dates 2027-06-01 to 2027-08-31 match your availability; open to sophomores.
        Using resume "software". The page is a Workday site; following docs/ats/workday.md.

Agent:  The site asks you to sign in or create an account. Please do that in the Chrome
        window, then tell me when you are on "My Information".

You:    Done.

Agent:  Filled "My Information" and read every value back:
          Legal first name  Alex        (profile.personal.legal_first_name)
          Last name         Example     (profile.personal.last_name)
          Email             alex.example@example.com
          Phone             +1 555-010-0000
        Saved and continued to "My Experience".

Agent:  The resume parser added "Example Robotics Lab" twice and set the end date to
        "Present". I removed the duplicate and set the end date from your profile.
        School "Example State University" was picked from the lazy-loaded list by exact match.

Agent:  Stopping. Page "Application Questions" asks:
          "Will you now or in the future require sponsorship?"
        Your profile has policy.sponsorship: ask, so I will not answer this. Please choose
        the answer yourself in the browser.

You:    Answered it. Continue.

Agent:  "Why do you want to work at Example Corp?" Draft, based on answers.md entry
        "why-company" and the job description:
          "I enjoy building tools that ... (2 sentences)"
        Approve, edit, or skip?

You:    Approve.

Agent:  A reCAPTCHA appeared. Please complete it in the browser.

You:    Done.

Agent:  On the review page. Summary:
          Resume: software. Every field came from profile.yaml or an approved answer.
          Answered by you: sponsorship question, CAPTCHA.
          Policy-based answers: none.
        Say "submit" to submit, or tell me what to change.

You:    submit

Agent:  The page shows "Application submitted". Logged to applications.csv:
          2027-01-10, Example Corp, Software Engineering Intern - Summer 2027, software, submitted
```

## Repository layout

```
.claude/skills/        Claude Code skills: apply-job, find-jobs
AGENTS.md              entry point for other AI agents (Codex, Cursor, ...)
tools/                 job-list parsers, personal-data scanner
tools/browser/         Chrome launcher, Playwright-over-CDP and ATS helpers
tools/hooks/           sample pre-commit hook
tests/                 unit tests and fake fixture files
docs/                  configuration, safety, build log
docs/ats/              playbooks for Workday, iCIMS, SAP SuccessFactors, Greenhouse
examples/              fictional "Alex Example" data files to copy and edit
.github/workflows/     CI: lint, scanner, tests on Python 3.10 and 3.13
```

## Development

```powershell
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
The browser tests are skipped when Playwright or Chrome is not available. See
[CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

## FAQ

**Does it submit applications on its own?**
No. The final submit always needs you to say "submit" in the current session, and
`click_button` refuses submit-like buttons unless that confirmation was given.

**Will it answer sponsorship, work-authorization or background-check questions?**
Not by default. It stops and asks. You can give standing answers in the optional `policy:` block of
your private profile; they are used only when a question clearly matches, with an exact option
match, and are listed before you submit.

**Can it solve CAPTCHAs or log in for me?**
No. You complete CAPTCHAs and sign-ins yourself in the visible window. If a site needs a password
during a session, it is read from `JOB_AGENT_PASSWORD` and never stored.

**Why not LinkedIn Easy Apply or Handshake?**
Their terms restrict automation, and they are where mass-apply bots do the most harm. They are
out of scope on purpose.

**Which job boards and ATS sites are supported?**
The parsers read the SimplifyJobs and SpeedyApply list formats. The apply flow is generic and
works on any form, with playbooks and helpers for Workday, iCIMS, SAP SuccessFactors and
Greenhouse.

**Does it only work with Claude Code?**
The skills were built and tested with Claude Code, which loads them from `.claude/skills/`
automatically. They are plain Markdown with no agent-specific tool names, so other local coding
agents (for example OpenAI Codex or Cursor) can follow them: [`AGENTS.md`](AGENTS.md) points them
to the right skill and repeats the hard rules. A chat-only assistant in a web page cannot run the
scripts or drive your local Chrome. The helper scripts are plain Python and work on their own.

**Do I need Windows?**
Only the launcher script is PowerShell. On macOS or Linux, start Chrome with the same flags by
hand (see [`tools/browser/README.md`](tools/browser/README.md)); everything else is Python.

**Is my data sent anywhere?**
Your files are read locally by Claude Code and by the scripts. The parsers never touch the
network. Your Claude Code session itself is subject to its own data policies, and the ATS sites
receive what you submit, as with any application.

## Limitations

- One application at a time, with you watching. It is slower than a mass-apply bot by design.
- ATS sites change often. The playbooks and helpers describe patterns seen so far and may need
  updates; when a page does not match, the agent should stop and ask rather than guess.
- The Greenhouse playbook is general guidance and has had less real-world checking than the
  Workday and iCIMS ones.
- The parsers depend on the current table formats of the public lists; a format change can break
  them until they are updated.
- The scanner catches common patterns and your listed terms, not every possible leak. Review your
  diffs before pushing.
- The agent's judgment (reading postings, matching questions to profile fields, drafting answers)
  comes from the model and can be wrong, which is why every answer is read back and drafts need
  your approval.

## Roadmap

Build plan (7 days, 14 commits):

| Day | Focus | Status |
| --- | --- | --- |
| 1 | Foundation: repo, ignore rules, README, example data | done |
| 2 | `apply-job` skill and configurable `policy:` section | done |
| 3 | `find-jobs` skill, job-list parsers and their tests | done |
| 4 | Browser runtime: Chrome launcher and Playwright-over-CDP helpers | done |
| 5 | ATS playbooks (Workday, iCIMS, SuccessFactors, Greenhouse) and helpers | done |
| 6 | `SAFETY.md`, personal-data scanner, pre-commit hook, CI workflow | done |
| 7 | Final docs, changelog, contributing guide, release v0.1.0 | done |

Ideas after v0.1.0:

- Playbooks for more ATS families (Lever, Ashby, SmartRecruiters, Taleo).
- A cross-platform launcher in Python to replace the PowerShell-only script.
- A dry-run mode that fills a saved copy of a form page for practice and testing.
- A small summary report of the application log (counts by status and track).

## License

[MIT](LICENSE). Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).
