# SAP SuccessFactors playbook

SuccessFactors Recruiting pages appear under `career<N>.successfactors.com/...`, `*.jobs2web.com`,
or an employer's branded careers domain. Applications need a candidate account.

## Entry flow

1. On the job page, find the **visible** "Apply now" button. Some pages contain a hidden copy
   first in the DOM; clicking the first match does nothing.
2. A small menu may open with "Apply Now" and "Start apply with LinkedIn". Choose **Apply Now**
   (LinkedIn automation is out of scope for this project).
3. Sign in or create a candidate account (human step). If the email already exists, the user signs
   in or resets the password.
4. Fill the single long application page (or a few steps): contact details, resume and cover
   letter, education, experience, certificates, screening questions, self-identification.
5. At the bottom there are usually one or more acknowledgement checkboxes and an **Apply** button.
   Stop there for the user.

## Quirks

- **Document library.** The account keeps documents from earlier applications. A new cover letter
  or resume may need the old one removed first. Removing a document is a deletion: ask the user,
  and suggest they download a copy first. Upload through the "Upload from Device" option, which
  exposes a normal file input.
- **Custom dropdowns.** Dropdowns are buttons with ids ending in `:_selectButton`. Click the
  button, then click the exact option text; read the button text back.
- **Date inputs.** Locate dates by label (for example `get_by_label("Start Date")`). Some layouts
  pair every date with a hidden helper element, so a label can resolve to two elements; use the
  visible input.
- **Changing ids.** Adding a row (education, experience, certificate) renumbers controls. Re-query
  after every added row.
- **Concurrent clicks.** The user may click **Apply** while the agent is still reviewing. Probe the
  page state before every action and never click Apply twice.

## Exact-match pitfalls

- Country and state lists contain near-duplicates ("Georgia" the US state vs the country). Match
  the full text within the right field.
- Degree and field-of-study lists differ by tenant; map to the tenant's exact text or ask.

## Human steps

- Sign-in, account creation and password resets.
- Deleting stored documents from the account.
- Acknowledgement checkboxes that grant consent (for example to a background check, drug test or
  interview process) and "my information is accurate" attestations: these are consent and
  signature questions, so the user ticks them unless their `policy:` block covers them.
- Any CAPTCHA, and the final **Apply** click.
