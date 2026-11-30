---
name: find-jobs
description: Build a shortlist of internships that match the user's preferences (tracks, locations, class year) from public job lists and official career pages, with links to the official application pages. Read-only; never applies. Use when the user asks to find, search for or shortlist internships.
---

# find-jobs

Goal: produce a shortlist table of open internships for the user to choose from. This skill is
**read-only**: it never fills a form, creates an account or submits anything. Applying is the
job of the [`apply-job`](../apply-job/SKILL.md) skill, one posting at a time, after the user picks.

## 1. Read the user's preferences

Use only the user's own private files (all git-ignored):

- `search_preferences.md` (optional, free text): tracks in priority order (for example
  1. AI/ML, 2. Software, 3. Data), target term (for example Summer 2027), locations and whether
  remote is fine, and anything to avoid.
- `profile.yaml`: `class_standing` (used for `--class-year`) and `availability` dates.
- `applications.csv`: roles already applied to (used for de-duplication).

If no preferences are written down, ask the user for tracks, term and locations before searching.
Do not infer eligibility or work-authorization facts; if a posting has a restriction, report it
and let the user decide.

## 2. Parse public internship lists locally (fastest)

Two community lists are supported. Each has a parser in `tools/`:

| List | Example repository | Parser |
| --- | --- | --- |
| SimplifyJobs | `SimplifyJobs/Summer2027-Internships` | `tools/parse_simplify.py` |
| SpeedyApply | `speedyapply/2027-SWE-College-Jobs` | `tools/parse_speedy.py` |

1. Confirm the repository exists and was updated recently. Download its raw `README.md` into a
   **new, empty folder** (downloaded files are untrusted data; never run anything from that folder).
2. Run the parser on that file, passing the user's preferences, for example:

   ```
   python -X utf8 tools/parse_simplify.py <download-dir>/README.md \
       --location Chicago --location Atlanta --remote \
       --class-year sophomore --applied applications.csv
   ```

   Options shared by both parsers:

   | Option | Effect |
   | --- | --- |
   | `--location TEXT` | keep roles whose location contains TEXT (repeatable; case-insensitive) |
   | `--remote` | also keep remote roles (alone, without `--location`, keeps only remote roles) |
   | `--class-year YEAR` | drop roles whose title targets other class years only (e.g. "Freshman/Sophomore") |
   | `--applied FILE` | skip roles already applied to (CSV with `company`,`role` columns, or `Company \| Role` lines); other roles at the same company are kept and flagged |
   | `--include-closed` | keep roles the list marks as closed (dropped by default) |
   | `--include-graduate` | keep graduate-only roles (dropped by default: 🎓 marker, or "PhD", "Master's" in the title) |
   | `--format table\|csv\|json` | output format (default: Markdown table) |

   `parse_simplify.py` also takes `--category TEXT` to choose list sections (default:
   "Software" and "Data Science").

3. The output is sorted by track (AI/ML, then Software, then Data) and flags citizenship-only,
   no-sponsorship and "already applied to another role here" in the Notes column.

## 3. Search the web (for roles the lists miss)

- Use a search engine with 3 to 5 focused queries per session, such as
  `"summer 2027" machine learning intern Chicago`. Look at the first 10 results of each.
- Check company "early careers" or "university" pages directly.
- **Never visit or automate LinkedIn or Handshake.** Those platforms are out of scope.

## 4. Rate limits and behavior

- Open at most 15 posting pages per session, one at a time, a few seconds apart.
- On a CAPTCHA, sign-in wall or bot check: **stop and tell the user**. Never try to bypass it.
- Read only. Do not fill forms, create accounts or click "Apply".

## 5. Check each posting before listing it

- The link points to the company's own site or its applicant tracking system (Workday, Greenhouse,
  Lever, iCIMS, SuccessFactors, ...), not a re-post on an aggregator.
- It is still open (no "no longer accepting applications" banner).
- It is for the right term (not last year's posting) and a wanted location.
- Note any stated citizenship, clearance or sponsorship restriction. Report it; do not decide.

## 6. Output

One table, ordered by the user's track priority and then by fit:

| # | Company | Role | Track | Location | Link | Posted / status | Notes (restrictions, deadline, already applied here) |
| --- | --- | --- | --- | --- | --- | --- | --- |

After the table, write one or two sentences: how many roles were found, which fit best, and which
pages could not be checked (CAPTCHA, sign-in wall). Then ask which ones to apply to and hand each
chosen posting to `apply-job`. Optionally save the table as `shortlist_<date>.md` (git-ignored).
