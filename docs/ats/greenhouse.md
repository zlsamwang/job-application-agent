# Greenhouse playbook

Greenhouse job boards live at `boards.greenhouse.io/<company>/jobs/<id>` (older layout) or
`job-boards.greenhouse.io/<company>/jobs/<id>` (newer layout), and are often embedded in an
employer's careers page through an iframe (`grnhse_iframe`). No candidate account is needed.

## Entry flow

1. Open the posting. The application form is on the same page, below the description, or behind
   an "Apply" button that scrolls to it.
2. If the form is embedded, find the frame whose URL contains `greenhouse.io` and work inside it.
3. Fill the standard fields (first name, last name, email, phone, location), upload the resume
   (and cover letter if the user chose one), then fill education, links and the employer's custom
   questions.
4. Fill the optional voluntary self-identification section only from the profile's `eeo:` block;
   otherwise pick the "decline to self-identify" option or leave it for the user.
5. Stop before **Submit application**. Some boards then send a security code to the applicant's
   email that must be typed in before the submission completes; that code is a human step.

## Quirks

- **Two layouts.** The older layout uses native `<select>` elements for most questions; the newer
  layout uses searchable combobox widgets (type, then click an `[role=option]`). Check which one
  the page uses with a single field listing before filling.
- **Location autocomplete.** The location field is an autocomplete input: type the city, wait for
  suggestions, and click the exact suggestion. A typed value that is not selected from the list
  may be discarded.
- **Resume upload vs paste.** Most boards offer "Attach" (a file input) and "Enter manually"
  (a text box). Prefer the file input with the resume the user chose. Greenhouse does less
  aggressive parsing than other systems, but still read back any fields it pre-fills.
- **Education section.** School and degree are often searchable comboboxes with very long lists.
  Type enough of the name to get a short list, then match the full text exactly. If the school is
  missing, look for an "Other" option and ask the user before using it.
- **Custom questions.** Employers add free-text and yes/no questions. Free-text answers come from
  the answer bank or are drafted and approved by the user, per the `apply-job` skill.
- **Invisible reCAPTCHA.** Many boards run an invisible reCAPTCHA on submit. If a challenge
  appears, the user completes it.

## Exact-match pitfalls

- Yes/No questions sometimes have longer options ("Yes, I will require sponsorship now or in the
  future"). Never pick by the first word; match the full option text, and treat sponsorship and
  work-authorization questions as `policy:` checkpoints.
- Self-identification options include long phrases that overlap ("I am not a protected veteran"
  vs "I identify as one or more of the classifications of protected veteran"). Match exactly.

## Human steps

- Any CAPTCHA and any emailed security code.
- Legal, immigration, consent and signature questions without a `policy:` answer.
- The final **Submit application** click.
