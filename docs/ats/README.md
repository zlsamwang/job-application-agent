# ATS playbooks

Short, practical notes for the applicant tracking systems (ATS) the `apply-job` skill meets most
often. Each playbook covers the entry flow, known quirks, option-selection pitfalls and the steps
that a human must always do.

| System | Typical URL pattern | Account needed | Playbook |
| --- | --- | --- | --- |
| Workday | `*.myworkdayjobs.com/...` | Yes, per employer tenant | [workday.md](workday.md) |
| iCIMS | `careers-*.icims.com/jobs/...` or an employer page that embeds iCIMS | Usually | [icims.md](icims.md) |
| SAP SuccessFactors | `career*.successfactors.com/...` or `jobs.sap.com`-style pages | Yes | [successfactors.md](successfactors.md) |
| Greenhouse | `boards.greenhouse.io/...` or `job-boards.greenhouse.io/...` | No | [greenhouse.md](greenhouse.md) |

The notes are generic. Every employer configures its own tenant, so option texts, step order and
required questions vary. Treat each note as "check for this", never as "assume this".

## Patterns that apply everywhere

1. **Probe the page state first.** Before every action, read the page: the user may have clicked
   ahead, submitted, or signed in while the agent was waiting. Never click a button twice because
   the agent's picture of the page is stale.
2. **Custom dropdowns.** Most ATS dropdowns are not native `<select>` elements. Open the widget,
   wait for its options, and click the option whose **full text equals** the wanted value.
   Substring matching picks wrong answers ("Male" is inside "Female"; "not a protected veteran"
   is inside "I identify as a veteran, just not a protected veteran"). Read the value back.
3. **Lazy-loaded options.** Some lists load options only after you type. Type character by
   character (keyboard events), not with a single programmatic fill, then pick the exact option.
4. **Iframes.** Some systems render the whole form, or one section of it (often the voluntary
   self-identification section), inside an iframe. Find the frame that contains the form before
   listing fields.
5. **Resume parsing is unreliable.** Uploading a resume often pre-fills the form with mistakes:
   names split wrongly, phone numbers with stray characters, projects or clubs turned into jobs,
   wrong countries, empty job titles. Prefer the manual path when one exists, and always read
   back every pre-filled field against the profile.
6. **Ids change.** Adding a row (experience, education, certificate) renumbers element ids.
   Re-query fields after every structural change.
7. **Hidden duplicates.** Some pages contain hidden copies of fields. Fill only visible ones.
8. **Click buttons by role.** A progress bar can contain the word "Submit" as plain text. Locate
   the real `button` (or `input[type=submit]`) element.
9. **Waits.** Use condition-based waits (an element appears, a text changes) and
   `domcontentloaded`. Avoid fixed sleeps and `networkidle`, which may never settle on pages that
   keep background requests open.
10. **Values reset.** Changing one answer can clear a dependent one (for example a "How did you
    hear about us?" answer resets its "Please specify" follow-up), and returning to an earlier
    step can clear checkboxes. Read the whole page back before moving on.

[`tools/browser/ats_helpers.py`](../../tools/browser/ats_helpers.py) implements these patterns
(`page_status`, `pick_custom_option`, `type_and_pick`, `icims_pick`, `frame_with`,
`click_button`, `find_resets`, `wait_until`); see [`tools/browser/README.md`](../../tools/browser/README.md).

## Steps a human must always do

These are the same on every system and are enforced by the `apply-job` checkpoint table:

- Complete any CAPTCHA (hCaptcha, reCAPTCHA, or similar). The agent never solves or bypasses one.
- Sign in, create an account, set a password, verify an email address, or enter a one-time code.
- Answer legal, immigration, consent and signature questions, unless the user has given a
  standing answer in the optional `policy:` block of their private profile.
- Review the final page and decide whether to submit.

## Contributing a note

When a site behaves in a new way, add a short note to the matching playbook: what you saw, what
worked, and which step needs a human. Do not include personal data, employer names from your own
applications, or account details.
