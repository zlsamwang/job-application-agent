# Safety and responsible use

This project lets an AI agent type into job applications on your behalf. That is useful, and it
is also easy to misuse. This page describes the rules the skills and helpers follow, the places
where a human must act, and what you are responsible for as the user.

The short version: **the agent prepares, you decide.** It never submits, signs, consents or
answers a legal question for you unless you have told it exactly how, and it never pretends to be
you to get past a check that exists to detect automation.

## Human-in-the-loop checkpoints

The [`apply-job` skill](../.claude/skills/apply-job/SKILL.md) stops and waits for you at each of
these points. They are not configurable, except where the last column says so.

| Checkpoint | What the agent does | Configurable? |
| --- | --- | --- |
| Final submit | Shows a summary of every answer and waits for an explicit "submit". `click_button` refuses submit-like buttons unless `user_confirmed=True`. | No |
| Missing or `TODO` value | Stops and asks; never invents a value. | No |
| Open-ended answer (essay, "why us") | Drafts it, shows it, waits for approval or edits. | No |
| Legal, immigration, consent or signature question | Stops and asks. | Only through your own optional `policy:` block (see [CONFIGURATION.md](CONFIGURATION.md)); NDAs and non-competes always ask |
| CAPTCHA (hCaptcha, reCAPTCHA, puzzles) | Stops; you complete it in the visible window. | No |
| Sign-in, account creation, email verification, one-time codes | Stops; you do it. A password may be read from the `JOB_AGENT_PASSWORD` environment variable only if you set it for that session. | No |
| Unclear fit (dates, eligibility, graduate-only) | Reports the mismatch and asks whether to continue. | No |
| Read-back mismatch | Stops when a value read back from the page differs from what was typed. | No |
| Duplicate application | Warns when your log already has the same company and role. | No |

When the agent is unsure whether a checkpoint applies, it treats it as if it does.

## What the tool will never do

- **Solve or bypass CAPTCHAs** or any other bot-detection, by itself or through a third-party
  solving service.
- **Store passwords, tokens or cookies in files.** Credentials come from an environment variable
  at runtime, are masked in every listing and error message, and the browser profile folder is
  git-ignored.
- **Automate LinkedIn or Handshake.** Their terms prohibit automated access; the
  [`find-jobs` skill](../.claude/skills/find-jobs/SKILL.md) only reads public lists and company
  career pages.
- **Mass-apply.** One application at a time, each one reviewed by you.
- **Answer for you on legal matters** (work authorization, sponsorship, background-check consent,
  e-signatures) unless you wrote that answer yourself in the `policy:` block of your private
  profile. Accuracy attestations are checked only when your profile shows them to be true, and
  they are listed in the summary you review before submitting.
- **Make up facts.** Every value comes from your `profile.yaml`, your `answers.md`, or you.

## Terms of service and ethics

- **Read the site's terms.** Some employers and applicant tracking systems forbid automated form
  filling. If a site says so, do not use the agent there. You are responsible for how you use this
  tool.
- **Be honest.** The agent is a typing assistant, not a ghostwriter for claims you would not make
  yourself. Review every answer, especially generated text, before you submit it. Many employers
  ask you to attest that an application is accurate and your own; you sign that, not the agent.
- **Be gentle on servers.** The `find-jobs` skill rate-limits its requests and prefers local
  copies of public lists. Do not run it in a loop or in parallel against the same site.
- **Respect the visible-browser design.** The browser stays visible so you can watch and stop it
  at any time. Running it headless against real applications removes your main safety check.
- **Accessibility and fairness.** Voluntary self-identification questions (EEO) are optional. The
  agent fills them only from your own `eeo:` block and otherwise asks you.

## Keeping your data private

- Your real data lives only in git-ignored files: `profile.yaml`, `answers.md`,
  `applications.csv`, shortlists, cover letters, resumes (PDF) and the dedicated Chrome profile.
  The repository ships only fictional "Alex Example" templates in [`examples/`](../examples/).
- Screenshots go to the git-ignored `screenshots/` folder; they can contain personal data, so do
  not share them.
- If you fork this project, run the scanner before every commit (next section).

## The personal-data scanner

[`tools/check_no_secrets.py`](../tools/check_no_secrets.py) checks what you are about to commit:

```
python tools/check_no_secrets.py            # lines added in the staged diff, and staged file names
python tools/check_no_secrets.py --all      # every tracked file
python tools/check_no_secrets.py FILE ...   # specific files
```

It reports private files (even when force-added past `.gitignore`), well-known token formats,
literal values assigned to names like `password`, `token` or `secret`, real-looking email
addresses and phone numbers (reserved example domains and fictional 555 numbers are allowed), and
your own personal terms.

A public repository cannot contain your real name, so the personal terms live in a private,
git-ignored file, `.personal-terms.txt` in the repository root, or in the `JOB_AGENT_SCAN_TERMS`
environment variable (separated by `;`). For example, for the fictional Alex Example:

```
# .personal-terms.txt (never committed)
Alex Example
alex.example
re:555[ .-]?010[ .-]?0000
123 Sample Street
```

Plain lines match case-insensitively; lines starting with `re:` are regular expressions. Use
`--require-terms` in hooks and scripts so a missing terms file fails loudly instead of being
silently skipped. Findings are printed with the matched value masked. A line that contains
`check-no-secrets: allow` is skipped; use it only for false positives you have reviewed.

To run it automatically, install the sample hook with
`git config --local core.hooksPath tools/hooks` (see [`tools/hooks/`](../tools/hooks/README.md)).
CI runs the generic checks on every tracked file for every push; only your local hook knows your
personal terms.

The scanner is a safety net, not a guarantee. It cannot recognize every way personal data can be
written, so still read your diff before you commit.

## Reporting a problem

If you find a way the agent can submit, consent or leak data without the checks above, please
open an issue describing the behavior (without including anyone's personal data).
