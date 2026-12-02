# iCIMS playbook

iCIMS portals live at `careers-<company>.icims.com/jobs/<id>/...` or are embedded in an employer's
own careers page. The application form is usually rendered inside an **iframe**.

## Entry flow

1. Click **Apply for this job online** (wording varies).
2. Enter an email address and accept the privacy notice. Many portals show an **hCaptcha** here:
   this is a **human step**.
3. If the email already has a profile, the portal asks for the password (human step). New
   emails lead to a profile-creation page; the final "Submit Profile" or "Create Account" click
   belongs to the user.
4. Work through the steps: contact information, resume, experience and education, screening
   questions, voluntary self-identification (EEO and veteran forms), and a final review.
5. Stop before the final button. On many portals the last self-identification form's button
   (for example "Submit - Finish") **is** the final submission. Treat it like Submit.

## Quirks

- **Iframes.** Find the frame whose URL contains `icims.com/jobs` and query fields inside it. The
  self-identification forms may live in a second frame (a `/forms` URL). Search every frame for
  the selector you need.
- **`icimsDropdown` widgets.** Country, state and many screening answers use a custom dropdown
  next to a hidden native `<select>`. The hidden select may hold only some of the options, so
  `select_option` on it is unreliable. Instead:
  1. click the visible anchor `#<field id>_icimsDropdown` (only if its container is closed);
  2. type the wanted text into the dropdown's search box **character by character**
     (a programmatic fill does not trigger the filter);
  3. click `#<field id>_dropdown-results li[title="<exact text>"]`;
  4. read back `#<field id>_fakeSelected_icimsDropdown`.
- **Resume parsing.** Parsed resumes often create extra experience rows from projects or clubs and
  set the wrong country. Delete extra rows (the delete button is usually labelled
  "Delete Experience (n)") and correct the rest against the profile.
- **Dependent questions reset.** Changing "How did you hear about us?" clears its "Please specify"
  follow-up. Reselect it after every change to the parent.
- **Reloads.** After a page reload, the password field is cleared and consent radios (for example
  "receive text messages") can return to their default. Read the page back after any reload.
- **Buttons without ids.** On some self-identification forms the submit button has no id; locate
  it as `input[name="icims_submit"]`.
- **Authorization question wording.** Work-authorization questions are sometimes a list of
  statuses instead of Yes/No. This is an immigration question: answer only from the user's
  `policy:` block with an exact option match, otherwise stop and ask.
- **Organization-specific questions.** Some employers add required questions about personal
  beliefs, affiliations or self-ratings. Only the user can answer them; never infer an answer.

## Exact-match pitfalls

- Use the `title` attribute of the result `li` for an exact match; visible text can be truncated.
- Veteran and disability options often contain each other's words. Match the full text.

## Human steps

- hCaptcha at the entry page.
- Password entry, profile or account creation (some portals block automated clicks on this step).
- Legal, immigration, consent and signature questions without a `policy:` answer.
- The final submit button, whatever its label.
