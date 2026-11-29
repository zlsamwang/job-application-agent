# Configuration

The agent reads three private files from the project root. All three are git-ignored and must
never be committed. Start from the fictional templates in [`examples/`](../examples/):

```powershell
Copy-Item examples/profile.example.yaml profile.yaml
Copy-Item examples/answers.example.md answers.md
Copy-Item examples/applications.example.csv applications.csv
```

Then replace every value with your own and delete the example rows from `applications.csv`.

## General rules

- `profile.yaml` is the **only** source of facts about you. The agent never invents a value.
- `TODO`, an empty value, or a missing key all mean **stop and ask**.
- `ask` (used in `eeo:` and `policy:`) also means stop and ask, every time.
- Quote values that YAML could misread, such as `"Yes"`, `"No"` and phone numbers.
- Dates use `YYYY-MM` (month) or `YYYY-MM-DD` (full date). If a form wants a full date and you
  only gave a month, the agent asks.

## `profile.yaml`

### `personal`

| Key | Used for |
| --- | --- |
| `legal_first_name`, `last_name` | Name fields. The agent never reorders or abbreviates them. |
| `preferred_name` | "Preferred name" fields only. |
| `email` | Contact email and, when a site needs one, the account email. |
| `phone` | Phone fields. Formatted to whatever the form expects. |
| `address` | Address fields. If a form splits street, city, state and ZIP, the agent splits it. |
| `linkedin`, `website`, `github` | Optional link fields. Leave out any you do not want shared. |

### `availability`

| Key | Used for |
| --- | --- |
| `willing_to_relocate` | Relocation questions, and the fit check in step 3 of `apply-job`. |
| `available_start`, `available_end` | Fit check: the agent warns you **before** filling a form if the internship starts earlier or ends later. |
| `salary_expectation` | Salary fields. Use `TODO` to be asked each time. |

### `class_standing`

The exact answer for "class year" or "current year" questions (for example `Sophomore`). It is
also used to skip roles that exclude your year.

### `education` (list)

Each entry: `school`, `location`, `degree`, `major`, `start`, `end` (expected graduation for
current studies), `gpa` (`TODO` to be asked each time), and optional `coursework`.

### `experience` (list)

Paid work or research only. Each entry: `org`, `title`, `location`, `start`, `end` (`present` for
a current role), and `bullets`. Only these entries go into "Work experience" or "Employment
history" sections; the agent deletes extra rows a resume parser invents.

### `projects`, `leadership` (lists)

Same shape as `experience`. Used only when a form has a Projects, Activities or Leadership
section, and as source material for open-ended answers.

### `skills`, `certifications`

`skills.languages` and `skills.tools` are lists of strings. `certifications` is a list of
entries with `name`, `issuer` and `date`. The agent adds a certification only after reading the
certificate page and confirming those three facts.

### `resumes`

A map from track name to a local resume path (PDFs are git-ignored). `general` is required and is
the fallback. Other keys (`software`, `data`, `ai`, or your own) are chosen by the job's track.

### `eeo` (optional)

Voluntary self-identification answers: `gender`, `race_ethnicity`, `hispanic_or_latino`,
`veteran_status`, `disability_status`. Each value is the exact option text you want selected
(for example `Decline to answer`), or `ask`. Option labels differ between sites; the agent picks
by exact match and asks if your wording does not appear. The **signature** on these forms is
controlled by `policy.eeo_form_signature`, not by this block.

### `policy` (optional)

Standing answers for questions with legal weight. **The default for every key is `ask`**, which
makes the agent stop and ask you each time. A missing key, an empty value or a missing `policy:`
block all behave like `ask`.

Only set a fixed answer if you have personally decided it is always true for you. These are
statements made in your name; the agent does not choose them, does not reason about your legal
situation, and does not give legal or immigration advice.

| Key | Questions it covers | Allowed values |
| --- | --- | --- |
| `work_authorization` | "Are you legally authorized to work in this country?" | `ask`, or the exact answer text |
| `sponsorship_required` | "Will you now or in the future require sponsorship?" | `ask`, `"Yes"`, `"No"` |
| `relatives_at_company` | Relatives or household members employed by the company or its affiliates | `ask`, `"Yes"`, `"No"` |
| `background_check_consent` | Willingness or consent to background checks, drug tests, reference checks | `ask`, `"Yes"`, `"No"` |
| `e_signature` | Boxes "equivalent to a handwritten signature", typed-name signatures | `ask`, `"auto"` |
| `eeo_form_signature` | Signature box at the bottom of voluntary self-identification forms | `ask`, `"auto"` |
| `non_compete_or_nda` | Signing non-compete, confidentiality or similar agreements | `ask` (recommended; see below) |
| `government_official_relation` | Relationships with government officials | `ask`, `"Yes"`, `"No"` |
| `notes` | Free-text instructions, e.g. "never answer salary questions" | any string |

How the agent applies a policy answer:

1. It matches the question to a key **only when the meaning is clear**. If a question mixes
   topics (for example authorization and sponsorship in one sentence) or the wording is unusual,
   it asks instead.
2. If the form offers options, it selects the one that **exactly** matches your answer. If no
   option matches, it asks.
3. Every policy answer it used is listed in the pre-submit summary, so you can review it.
4. Agreements such as non-competes and NDAs are always shown to you, whatever this key says.

## `answers.md`

A Markdown file of reusable answers. Each `## Heading` is a question; the text below it is the
answer or a template.

- Placeholders in `{braces}` (for example `{company}`) are filled from the job posting.
- Entries containing `[TODO]` are never used; the agent asks instead.
- For open-ended questions the agent drafts from the closest entry plus the job description and
  **shows you the draft before filling it in**.
- A heading can describe a behavior instead of an answer (for example "check `applications.csv`
  instead of using a fixed answer").

## `applications.csv`

The application log, used for duplicate checks and appended after each application.

| Column | Meaning |
| --- | --- |
| `date` | `YYYY-MM-DD` of the last action. |
| `company`, `role` | As written on the posting. Used for the duplicate check. |
| `track` | The resume track used (`general`, `software`, ...). |
| `link` | The posting URL. |
| `resume_used` | The `resumes:` key that was uploaded. |
| `status` | `submitted`, `draft` (stopped part way) or `skipped` (not eligible or declined). |
| `notes` | Short free text, for example why it was skipped. |

## Credentials

Credentials never go in any of these files. By default you sign in yourself in the visible
browser window. A helper script that needs a credential must read it from an environment
variable at runtime and must not print or log it.
