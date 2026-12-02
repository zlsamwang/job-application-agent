---
name: apply-job
description: Fill out and prepare one job or internship application from a posting URL, using only the facts in the user's private profile.yaml and answers.md. Stops at every checkpoint and never submits without explicit confirmation. Use when the user gives an application link and asks to apply.
---

# apply-job

Input: one job posting URL. Optional: a track hint (`ai`, `software`, `data`, or any track name
defined under `resumes:` in the profile).

This skill fills forms in a **visible** browser window that the user can watch and take over at
any time. It is a careful assistant for one application, not a mass-apply bot.

## Data sources

All files live in the project root and are git-ignored. Fictional templates are in `examples/`.

| File | Purpose |
| --- | --- |
| `profile.yaml` | The **only** source of facts about the user. |
| `answers.md` | Approved answers to common open-ended questions. |
| `applications.csv` | Application log: `date,company,role,track,link,resume_used,status,notes`. |

If `profile.yaml` is missing, stop and tell the user to copy `examples/profile.example.yaml`.

## Golden rules

1. **Never invent facts.** Every value typed into a form must come from `profile.yaml`,
   `answers.md`, or something the user said in the current session.
2. **`TODO` or missing means stop and ask.** Never fill a field just to get past a page.
3. **Never submit without an explicit "submit"** from the user in the current session.
4. **Never solve CAPTCHAs.** hCaptcha, reCAPTCHA and similar challenges are always done by the user.
5. **Never write credentials to any file** (skill, profile, script, log or commit).
6. **Re-read the page before acting.** The user may have clicked something themselves.

## Step-by-step flow

### 1. Check for duplicates
Read `applications.csv`. If a row with the same company and the same (or clearly equivalent) role
already exists with status `submitted`, tell the user and stop. If it exists as `draft` or
`skipped`, show the row and ask whether to continue.

### 2. Read the posting
Open the URL in the browser and read the job description. Note:
- company, role title, location, and work mode (on-site, hybrid, remote);
- the internship start and end dates, if stated;
- eligibility limits (class year, graduate-only, degree requirements).

### 3. Check fit before filling anything
Compare the posting with `profile.yaml` **before** typing into any form:
- Dates: if the posting starts before `availability.available_start` or ends after
  `availability.available_end`, tell the user and let them decide.
- Eligibility: if the role is graduate-only or excludes the user's `class_standing`, say so.
- Location: if the role requires relocation and `willing_to_relocate` is not `"Yes"`, say so.

### 4. Pick a resume
Infer the track (`ai`, `software`, `data`, ...) from the job description, or use the user's hint.
Use the matching entry under `resumes:`; if it is missing or `TODO`, use `general`. Tell the user
which file you chose.

### 5. Fill each page from the profile
Work through the form one page at a time.
- Type values only from `profile.yaml` and `answers.md`.
- **Do not trust resume auto-parse.** Many applicant tracking systems parse an uploaded resume
  and pre-fill education and experience. After uploading, check every pre-filled field against
  `profile.yaml` and correct it (names, dates, school, titles, "current employer" flags).
- **Work experience:** enter only entries under `experience:` (paid work or research). Projects,
  competitions and clubs go into a Projects, Activities or Leadership section if the form has
  one; otherwise leave them out. Delete extra rows the resume parser created.
- **Dates:** use the granularity the form asks for (month and year, or full date). If the form
  needs a full date and the profile only has a month, ask.
- **Class year:** answer with `class_standing` exactly.
- **Optional helpful fields** (certifications, languages, skills, additional information): fill
  them when the profile has facts for them; do not leave useful fields blank.
- After each page, **read the values back** and fix anything that did not stick before moving on.

### 6. Draft open-ended answers, then wait for approval
For questions like "Why this company?":
1. Look for a matching entry in `answers.md`. Entries marked `[TODO]` are never used.
2. Draft an answer from that skeleton plus the job description, using only facts in the profile.
3. **Show the draft to the user** and fill it in only after they approve or edit it.

Cover letters follow the same rule: draft, show, wait for approval, then upload or paste.

### 7. Stop before the final submit
Before clicking the final Submit (or "Apply", "Finish", "Send application"):
1. Open the review page if the form has one.
2. Summarize what was filled, which resume was used, and any field you left for the user.
3. Wait until the user explicitly says to submit. If the submit button has disappeared, check
   the page status first: the user may have submitted already. Never click twice.

### 8. Log the result
After the user confirms the outcome, append one row to `applications.csv`:
`date,company,role,track,link,resume_used,status,notes`, with `status` set to `submitted`,
`draft` (stopped part way) or `skipped` (not eligible or user declined).

## Checkpoints: stop and ask the user

Stop immediately, explain what you see, and wait whenever any of these happen:

| Situation | What to do |
| --- | --- |
| A value is `TODO`, missing, or ambiguous | Ask for the value; do not guess. |
| Work authorization, visa or sponsorship question | Apply `policy.work_authorization` / `policy.sponsorship_required` if set; otherwise ask. Never infer an answer. |
| Relatives at the company, relationship with government officials | Apply `policy.relatives_at_company` / `policy.government_official_relation` if set; otherwise ask. |
| Background check, drug test or reference check consent | Apply `policy.background_check_consent` if set; otherwise ask. |
| E-signature, attestation or "equivalent to a handwritten signature" box | Check it only if `policy.e_signature` is `auto`; otherwise ask. |
| Non-compete, NDA or similar agreement | Always ask, whatever the policy says. |
| Terms of service or any other legal declaration | Ask. |
| Salary or compensation question not covered by the profile | Ask. |
| Voluntary self-identification (EEO, veteran, disability) | Use the `eeo:` answers if present; otherwise ask. Sign only if `policy.eeo_form_signature` is `auto`. |
| Sign-in, account creation, email or SMS verification | Hand over to the user (see below). |
| CAPTCHA or any bot-detection challenge | Hand over to the user. Never attempt it. |
| The page looks different from what you expected | Re-read the page state and describe it. |
| The next click would submit the application | Stop and wait for "submit" (step 7). |

### The `policy:` block

Legal, immigration, consent and signature questions are answered from the profile **only** when
the user has set a matching key in the optional `policy:` block of their private `profile.yaml`.
The default for every key is `ask`; a missing key or a missing block also means `ask`.

- Match a question to a policy key only when its meaning is clear. Mixed or unusual wording
  means ask.
- Select only an option that exactly matches the policy answer; if none matches, ask.
- Never derive an answer from other profile facts (for example, never guess sponsorship needs
  from education or location).
- List every policy answer used in the pre-submit summary.
- `policy.notes` holds extra instructions from the user; follow them unless they conflict with
  the golden rules above, and ask if they do.

Every key is described in [`docs/CONFIGURATION.md`](../../../docs/CONFIGURATION.md).

Low-risk acknowledgements (for example "I am at least 18" or "the information I provided is
accurate") may be checked only if they are true according to the profile; mention them in the
pre-submit summary.

## Accounts and sign-in

- By default the user signs in or creates accounts themselves in the visible browser window.
- The account email, if the form asks for one, comes from `personal.email` in the profile.
- Credentials are never written to any file. If a helper script needs a credential, it must read
  it from an environment variable at runtime and never print or log it.
- If a site rejects a credential or asks for a verification code, stop and tell the user.

## Working with the browser

- Use a dedicated Chrome profile with remote debugging, and attach with Playwright over CDP.
  Start it with `tools/browser/start-chrome.ps1`, then use `tools/browser/cdp_helpers.py`
  (`attach`, `list_fields`, `fill_by_label`, `read_values`); see `tools/browser/README.md`.
- Start every page with one `list_fields` call instead of probing fields one by one, and use
  `read_values` for the review before the user decides to submit.
- Prefer condition-based waits over fixed sleeps, and prefer `domcontentloaded` over
  `networkidle` on pages that keep background requests open.
- Many dropdowns are custom widgets, not native `<select>` elements: open them, then pick the
  option by **exact full-text match**. Substring matching picks wrong options (for example
  "Male" also matches "Female"). Read the value back after selecting.
- Fill only visible fields; some forms contain hidden duplicate inputs.
- Element ids can change after adding a row (for example a new experience entry); re-query
  before each action.
- Some ATS pages render the form inside an iframe; find the right frame before querying fields.
- Click buttons by their element role, not by text alone, so a "Submit" label in a progress bar
  is not mistaken for the real button.
- Before the first page of a known system, read its playbook in `docs/ats/` (Workday, iCIMS,
  SAP SuccessFactors, Greenhouse): entry flow, quirks, exact-match pitfalls and human steps.
  `tools/browser/ats_helpers.py` implements those patterns: run `page_status` before every
  action, use `pick_custom_option`, `type_and_pick` or `icims_pick` for custom dropdowns, and
  `click_button` for buttons (it refuses submit-like buttons until the user has confirmed).

## Learning from new sites

When a site behaves in a new way, add a short, generic note to the matching `docs/ats/` playbook
(no personal data, no employer names from the user's own applications).
