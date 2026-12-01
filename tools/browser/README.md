# tools/browser

The browser runtime for the [`apply-job` skill](../../.claude/skills/apply-job/SKILL.md). The agent
works in a **visible** Chrome window that you can watch and take over at any time. It attaches to
that window with [Playwright](https://playwright.dev/python/) over the Chrome DevTools Protocol
(CDP).

| File | Purpose |
| --- | --- |
| [`start-chrome.ps1`](start-chrome.ps1) | Start Chrome with a remote-debugging port and a dedicated profile (Windows PowerShell 5.1+ or PowerShell 7). |
| Planned (Day 4, Part B) | A small Python helper library for attaching over CDP and filling forms with read-back. |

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
- The agent does not type passwords from files. Sign in yourself in the window, or see the
  helper library (Day 4, Part B) for the environment-variable option.
- CAPTCHAs are always yours to complete. The agent stops and waits.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `chrome.exe not found` | Pass `-ChromePath "C:\path\to\chrome.exe"`. |
| Port did not open | Another Chrome process already uses the same profile directory without the debug flag. Close it, or use a different `-ProfileDir`. |
| Port already in use by another program | Pick a different `-Port` and pass the same port to the helpers. |
| Script is blocked | Use the `-ExecutionPolicy Bypass -File` form shown above. |
