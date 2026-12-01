# tools/browser

The browser runtime for the [`apply-job` skill](../../.claude/skills/apply-job/SKILL.md). The agent
works in a **visible** Chrome window that you can watch and take over at any time. It attaches to
that window with [Playwright](https://playwright.dev/python/) over the Chrome DevTools Protocol
(CDP).

| File | Purpose |
| --- | --- |
| [`start-chrome.ps1`](start-chrome.ps1) | Start Chrome with a remote-debugging port and a dedicated profile (Windows PowerShell 5.1+ or PowerShell 7). |
| [`cdp_helpers.py`](cdp_helpers.py) | Python helpers: attach with Playwright over CDP, list form fields, fill by label, read values back, take screenshots. |
| [`requirements.txt`](requirements.txt) | Python dependency for the helpers (Playwright). |

## Start the debug Chrome

From the repository root:

```powershell
.\tools\browser\start-chrome.ps1
```

This opens a normal Chrome window and prints the CDP URL, `http://127.0.0.1:9222`.
If a debug Chrome is already listening on the port, the script reuses it instead of starting a
second one.

Options:

| Parameter | Default | Meaning |
| --- | --- | --- |
| `-Port` | `9222` | Remote-debugging port (bound to `127.0.0.1` only). |
| `-ProfileDir` | `<repo>/chrome-profile` | Dedicated profile directory. Git-ignored. Created if missing. |
| `-ChromePath` | auto-detected | Full path to `chrome.exe`. |
| `-Url` | `about:blank` | First page to open. |
| `-TimeoutSeconds` | `15` | How long to wait for the port to open. |
| `-DryRun` | off | Print the resolved command line and exit. |

If your execution policy blocks local scripts, run it for this one call only:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\browser\start-chrome.ps1
```

On macOS or Linux, the equivalent command is:

```
google-chrome --remote-debugging-port=9222 --remote-debugging-address=127.0.0.1 \
  --user-data-dir="$PWD/chrome-profile" --no-first-run about:blank
```

## Python helpers

Install once:

```
python -m pip install -r tools/browser/requirements.txt
```

No `playwright install` browser download is needed: the helpers attach to the Chrome you
started with `start-chrome.ps1`. Then, with `tools/browser` on your `PYTHONPATH`:

```python
from cdp_helpers import attach, fill_many_by_label, format_fields, list_fields

with attach(url_part="careers") as page:          # most recent tab whose URL contains "careers"
    print(format_fields(list_fields(page)))       # one round-trip: every visible field
    fill_many_by_label(page, {"First Name": "Alex", "Last Name": "Example"})
```

| Function | What it does |
| --- | --- |
| `attach(url_part="", port=9222, new_tab=False)` | Context manager that yields a Playwright `Page` from the running debug Chrome. Leaves the window open on exit. Fails with a clear message if the port is closed. |
| `open_page(page, url)` | Navigate and wait for `domcontentloaded` (not network idle). |
| `list_fields(page_or_frame)` | Every visible `input`, `select` and `textarea` with index, label, type, value and a `required` flag (HTML, ARIA, `*` or "(required)" in the label). Password values are masked. |
| `fill_by_label(scope, label, value)` | Fill the one field with that exact label (text, textarea or native select by exact option text), then read it back. Raises `FieldNotFound`, `AmbiguousField` or `ReadBackMismatch`. |
| `fill_many_by_label(scope, {label: value})` | The same for several fields; stops at the first error. |
| `read_values(scope)` | `{label: value}` for every visible labelled field, for a review before submit. |
| `screenshot(page, name)` | Full-page screenshot into the git-ignored `screenshots/` folder, with a sanitized file name. |
| `password_from_env(var="JOB_AGENT_PASSWORD")` | Read a password from an environment variable at runtime; never from a file. |

Labels match **exactly** after normalizing whitespace, case and `*`, `:` or "(required)"
markers, so `"Name"` never fills "Last Name". Checkboxes, radio buttons, file uploads and custom
(non-`<select>`) dropdowns are deliberately not handled by `fill_by_label`; ATS-specific helpers
for them follow on Day 5. The helpers never click submit and never touch CAPTCHAs.

If a site needs a password and you choose not to type it yourself in the window, set
`JOB_AGENT_PASSWORD` for the current shell session only, without echoing it to the screen.
Never put it in a file, a script or your shell history.

Tests: `tests/test_cdp_helpers.py` covers the pure functions without a browser. Two more tests
drive a **headless** Chrome with a throwaway profile and a fake form; they run when Playwright
and Chrome are installed and are skipped otherwise.

## Why a dedicated profile

- **Separation.** The agent never sees your everyday cookies, history or saved passwords.
- **Required by Chrome.** Chrome 136 and later ignore `--remote-debugging-port` when it is used
  with the default profile directory.
- **Persistent sessions.** Sign-ins you complete yourself in this window stay in the dedicated
  profile, so you do not have to sign in to the same applicant portal every time.

## Safety notes

- The debugging port gives full control of the browser to any local program that connects to it.
  It is bound to `127.0.0.1`; do not forward or expose it. Close the window when you are done.
- `chrome-profile/` contains cookies and sessions. It is git-ignored; never commit, share or
  upload it.
- The agent does not type passwords from files. Sign in yourself in the window, or use
  `password_from_env` (see above).
- `screenshots/` is git-ignored because screenshots can show personal data. Delete them when
  you are done.
- CAPTCHAs are always yours to complete. The agent stops and waits.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `chrome.exe not found` | Pass `-ChromePath "C:\path\to\chrome.exe"`. |
| Port did not open | Another Chrome process already uses the same profile directory without the debug flag. Close it, or use a different `-ProfileDir`. |
| Port already in use by another program | Pick a different `-Port` and pass the same port to the helpers (`attach(port=...)`). |
| `no debug Chrome on port 9222` | Start Chrome with `start-chrome.ps1` first. |
| `AmbiguousField` | Two visible fields share a label. Pass a frame or a narrower locator as the scope. |
| Script is blocked | Use the `-ExecutionPolicy Bypass -File` form shown above. |
