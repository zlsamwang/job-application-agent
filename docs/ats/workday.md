# Workday playbook

Workday hosts one tenant per employer (`<tenant>.wd<N>.myworkdayjobs.com/...`). Accounts are per
tenant: an account made for one employer does not work for another.

## Entry flow

1. On the job page, click **Apply**. Workday offers several paths, typically "Autofill with
   Resume", "Apply Manually" and sometimes "Use My Last Application".
2. Prefer **Apply Manually**. Autofill from a resume often parses badly and costs more time to
   correct than to type.
3. Sign in or create an account. This is a **human step**: the user types the password (or the
   agent reads it from the `JOB_AGENT_PASSWORD` environment variable only if the user set it
   for this session). Some tenants require clicking an email verification link before the first
   sign-in; until then sign-in fails with a "verify your account" message.
4. Work through the steps shown in the progress bar. A common order is: My Information, My
   Experience, Application Questions, Voluntary Disclosures, Self Identify, Review.
5. Stop on the **Review** step. Read the whole page back for the user. The user decides whether
   to click **Submit**.

## Quirks

- **Custom dropdowns.** Dropdowns are buttons that open a listbox. Click the button, wait for
  visible `[role=option]` elements, then click the option whose full text equals the wanted value.
  Read the button text back afterwards.
- **Multi-level menus.** Some prompts (for example "How did you hear about us?") open a two-level
  menu: pick a category, then an item inside it.
- **Search-then-select fields.** Fields such as "Field of Study", "School" or "Language" are
  search boxes. Type a few letters, press **Enter** to filter, then click the exact option.
- **Option texts vary by tenant.** A degree may be "Bachelor's Degree", "Bachelors" or "B.S.";
  a language proficiency scale may have 3, 4 or 5 levels with labels like "4 - Fluent". Map the
  profile value to the tenant's exact text, and ask the user when no option clearly matches.
- **Dates.** Work experience dates are often month and year only (`MM/YYYY`), typed into
  separate segments.
- **Repeating rows.** Each added experience or education row gets a new numeric id
  (`workExperience-<n>`). Locate the newest row by a suffix match such as
  `input[id$="--jobTitle"]` and re-query after each added row.
- **Session resets.** After a session refresh or a browser "back", Workday can return to step 1.
  Some answers survive and some (consent checkboxes, individual dropdowns) do not. Save each step,
  then read the whole step back before continuing.
- **Required markers.** Required fields are marked with `*` in the label. Errors appear at the
  top of the step only after clicking **Save and Continue**; read them and fix every one.

## Exact-match pitfalls

- "Male" vs "Female", "Yes" vs "Yes, I have a disability", and veteran options that contain each
  other's words are the usual traps. Never use substring or "contains" matching.
- If no option equals the wanted text exactly, do not pick the closest one. List the options and
  ask the user.

## Human steps

- Account creation, sign-in, password and email verification.
- Any CAPTCHA.
- Voluntary self-identification of disability (often a government form with a signature date):
  answer only from the profile's `eeo:` block, and stop if the form asks for a signature.
- Legal, immigration and consent questions, unless covered by the user's `policy:` block.
- The final **Submit**. Before acting, probe the page state: the user may already have submitted.
