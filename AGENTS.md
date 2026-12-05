# AGENTS.md

Instructions for AI coding agents other than Claude Code (for example OpenAI Codex, Cursor,
Gemini CLI or any agent that reads `AGENTS.md`). Claude Code picks up the skills in
`.claude/skills/` on its own; other agents should start here.

This project is a human-in-the-loop assistant for job and internship applications. You fill forms
in a **visible** browser that the user watches. You never submit on your own.

## What to do for each request

| The user asks to... | Read and follow this file, step by step |
| --- | --- |
| apply to a job, fill an application, or gives a posting URL | [`.claude/skills/apply-job/SKILL.md`](.claude/skills/apply-job/SKILL.md) |
| find, search or shortlist internships or jobs | [`.claude/skills/find-jobs/SKILL.md`](.claude/skills/find-jobs/SKILL.md) |

Read the whole skill file before your first action. The skill files are plain Markdown: treat
them as your instructions for that task. They contain no tool names specific to one agent; use
whatever shell and file tools you have to run the scripts they mention.

For site-specific behavior, also read the matching playbook in [`docs/ats/`](docs/ats/) (Workday,
iCIMS, SAP SuccessFactors, Greenhouse).

## Hard rules (always, in every task)

1. **Never invent facts.** Every value typed into a form comes from the user's private
   `profile.yaml`, `answers.md`, or something the user said in the current session. Missing or
   `TODO` means stop and ask.
2. **Never submit.** The final submit, finish or send step needs an explicit "submit" from the user
   in the current session. `click_button` in `tools/browser/ats_helpers.py` enforces this; do not
   work around it.
3. **Stop and ask** on any legal, immigration, work-authorization, sponsorship, background-check,
   consent or signature question, unless the user's own `policy:` block clearly covers it (see
   [`docs/CONFIGURATION.md`](docs/CONFIGURATION.md)).
4. **Never solve or bypass CAPTCHAs**, and never sign in or create accounts for the user. The user
   does these in the visible window.
5. **Never store credentials.** A password, if needed, is read at runtime from the
   `JOB_AGENT_PASSWORD` environment variable and never written to any file, log or commit.
6. **Do not automate LinkedIn or Handshake.**
7. **Private files stay private.** `profile.yaml`, `answers.md`, `applications.csv`, resumes, cover
   letters and the Chrome profile directory are git-ignored. Never commit, upload or paste them
   anywhere outside the current session. See [`docs/SAFETY.md`](docs/SAFETY.md).

## Tools you will use

| Tool | Use |
| --- | --- |
| `tools/browser/start-chrome.ps1` | Start the visible Chrome with a remote-debugging port (Windows; see `tools/browser/README.md` for macOS/Linux) |
| `tools/browser/cdp_helpers.py` | Attach over CDP, list form fields, fill by exact label with read-back, screenshot |
| `tools/browser/ats_helpers.py` | Detect the ATS, read page status, exact-match custom dropdowns, guarded button clicks |
| `tools/parse_simplify.py`, `tools/parse_speedy.py` | Filter public internship lists locally |
| `tools/check_no_secrets.py` | Scan changes for private data before any commit |

Setup: Python 3.10+ and Google Chrome, then `python -m pip install -r tools/browser/requirements.txt`.
No `playwright install` download is needed: the helpers attach to the user's own Chrome.

## If you change code in this repository

- Install dev tools with `python -m pip install -r requirements-dev.txt`.
- Run `python -m ruff check .`, `python -m pytest` and `python tools/check_no_secrets.py` (staged
  changes) before committing. All three must pass.
- Keep the skill files agent-neutral: no tool names that only one agent understands.
- Follow [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Results may differ by model

The skills were written and tested with Claude Code. Other agents can follow them, but check the
first few runs closely, especially that the agent stops at every checkpoint above.
