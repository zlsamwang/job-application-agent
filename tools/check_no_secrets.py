"""Scan changes for personal data and credentials before they are committed.

This is the check every commit in this project must pass. By default it scans the lines added in
the staged diff (``git diff --cached``) and the names of staged files:

    python tools/check_no_secrets.py              # staged changes (use before every commit)
    python tools/check_no_secrets.py --all        # every tracked file
    python tools/check_no_secrets.py FILE ...     # specific files

It reports four kinds of findings:

- ``private-file``: a file that must never be committed (``profile.yaml``, ``answers.md``,
  ``applications.csv``, shortlists, cover letters, the browser profile, PDFs, images, env and
  key files). These are git-ignored, so this catches ``git add -f`` mistakes.
- ``credential``: well-known token formats (GitHub, AWS, Slack, Google, OpenAI/Anthropic-style
  ``sk-`` keys, private-key blocks) and literal values assigned to names such as ``password``,
  ``token``, ``secret`` or ``api_key``. Placeholders and environment-variable lookups are not
  reported.
- ``email`` / ``phone``: real-looking email addresses and North American phone numbers. Reserved
  example domains (``example.com``, ``*.example``, ``*.test``, ...), GitHub no-reply addresses and
  fictional 555 numbers are allowed.
- ``personal-term``: your own name, address, email user name and other identifying strings. These
  cannot live in a public repository, so you keep them in a private, git-ignored file
  (``.personal-terms.txt`` in the repository root by default, or ``--terms-file``) and/or the
  ``JOB_AGENT_SCAN_TERMS`` environment variable (terms separated by ``;``). One term per line,
  matched case-insensitively; a line starting with ``re:`` is a regular expression; ``#`` starts
  a comment line.

A line that contains ``check-no-secrets: allow`` is skipped (use sparingly, for reviewed false
positives). Matched values are masked in the output so the report itself does not leak them.

Exit status: 0 when clean, 1 when anything was found, 2 on a usage or git error. Only the Python
standard library is used, and nothing is sent over the network.
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import re
import subprocess
import sys
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

TERMS_ENV_VAR = "JOB_AGENT_SCAN_TERMS"
DEFAULT_TERMS_FILE = ".personal-terms.txt"
ALLOW_PRAGMA = "check-no-secrets: allow"

# File names and paths that must never be committed (matched against the full path and the
# base name). Keep in sync with .gitignore. Example files such as profile.example.yaml are fine.
PRIVATE_FILE_PATTERNS = (
    "profile.yaml",
    "answers.md",
    "applications.csv",
    "linkedin_applied.md",
    "search_preferences.md",
    "shortlist_*.md",
    "cover_letter_guide.md",
    "cover_letters/*",
    "chrome-profile/*",
    "screenshots/*",
    "*.pdf",
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.webp",
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "credentials*.json",
    "*.cookies",
    "cookies.*",
    ".personal-terms.txt",
    ".claude/settings.local.json",
)
ALLOWED_PRIVATE_LOOKALIKES = (".env.example",)

# Well-known credential formats.
TOKEN_PATTERNS = (
    ("private key block", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("sk- API key", re.compile(r"\bsk-(?:[A-Za-z0-9_-]{4,}-)?[A-Za-z0-9_-]{20,}")),
)

# A name containing password, secret, token, api_key, ... followed by `=`, `:` or `:=` and a
# literal value of four or more characters.
SECRET_NAME = r"(?:password|passwd|pwd|passphrase|secret|token|api[_-]?key|access[_-]?key|auth)"
ASSIGNMENT = re.compile(
    r"(?i)\b[\w-]*" + SECRET_NAME + r"[\w-]*[\"']?\s*(?::|=|:=)\s*"
    r"(?P<quote>[\"']?)(?P<value>[^\s\"',;)}\]]{4,})(?P=quote)"
)
# Values that are clearly not secrets: placeholders, env lookups, code references.
PLACEHOLDER = re.compile(
    r"(?i)^(?:<.*|\$\{?.*|%.*%|\*+|x+|\.\.\.+|changeme|change-me|placeholder|example\w*|dummy\w*|"
    r"fake\w*|test\w*|redacted|none|null|true|false|todo|ask|required|optional|"
    r"os\.environ.*|os\.getenv.*|env\..*|process\.env.*|getpass.*|secrets\..*|\w+\(.*|"
    r"str|int|bool|bytes|\w+\.\w+.*|\w+\[.*|[(\[{].*|(?-i:[A-Z][A-Z0-9_]+))$"
)

CODE_NAME = re.compile(r"[a-z_]+")

EMAIL = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@(?P<domain>[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
ALLOWED_EMAIL_DOMAINS = re.compile(
    r"(?i)^(?:(?:[\w-]+\.)*example\.(?:com|org|net)|(?:[\w-]+\.)*(?:example|test|invalid|localhost)"
    r"|users\.noreply\.github\.com)$"
)
ALLOWED_EMAILS = {"git@github.com", "noreply@github.com", "noreply@anthropic.com"}

PHONE = re.compile(
    r"(?<![\w.-])(?:\+?1[\s.-]?)?(?:\((?P<area1>\d{3})\)\s?|(?P<area2>\d{3})[\s.-])"
    r"(?P<exchange>\d{3})[\s.-](?P<line>\d{4})(?![\w-])"
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int  # 0 for findings about the file itself
    kind: str
    detail: str

    def __str__(self) -> str:
        where = f"{self.path}:{self.line}" if self.line else self.path
        return f"{where}: {self.kind}: {self.detail}"


def mask(value: str) -> str:
    """Hide most of a matched value so the report does not repeat it."""
    value = value.strip()
    if len(value) <= 4:
        return "*" * len(value)
    keep = 2 if len(value) < 12 else 4
    return value[:keep] + "*" * (len(value) - keep)


# --------------------------------------------------------------------------- terms


@dataclass(frozen=True)
class Term:
    label: str
    pattern: re.Pattern[str]


def parse_terms(lines: Iterable[str]) -> list[Term]:
    """Parse private scan terms: plain text (case-insensitive) or ``re:<regex>``."""
    terms = []
    for raw in lines:
        text = raw.strip()
        if not text or text.startswith("#"):
            continue
        if text.startswith("re:"):
            source = text[3:]
            try:
                pattern = re.compile(source, re.IGNORECASE)
            except re.error as exc:
                raise ValueError(f"bad regular expression in scan terms: {exc}") from None
        else:
            pattern = re.compile(re.escape(text), re.IGNORECASE)
        terms.append(Term(label=f"term #{len(terms) + 1}", pattern=pattern))
    return terms


def load_terms(terms_file: Path | None, env: dict[str, str] | None = None) -> list[Term]:
    """Load terms from the private file (if it exists) and the environment variable."""
    env = os.environ if env is None else env
    lines: list[str] = []
    if terms_file is not None and terms_file.is_file():
        lines.extend(terms_file.read_text(encoding="utf-8").splitlines())
    lines.extend(env.get(TERMS_ENV_VAR, "").split(";"))
    return parse_terms(lines)


# --------------------------------------------------------------------------- checks


def is_private_path(path: str) -> bool:
    """True if a repository path names a file that must never be committed."""
    posix = PurePosixPath(path.replace("\\", "/"))
    name = posix.name
    if name in ALLOWED_PRIVATE_LOOKALIKES:
        return False
    full = posix.as_posix()
    for pattern in PRIVATE_FILE_PATTERNS:
        if pattern.endswith("/*"):  # a private folder anywhere in the path
            if pattern[:-2] in posix.parts[:-1]:
                return True
        elif "/" in pattern:
            if full == pattern or full.endswith("/" + pattern):
                return True
        elif fnmatch.fnmatch(name.lower(), pattern.lower()):
            return True
    return False


def is_allowed_email(address: str, domain: str) -> bool:
    return address.lower() in ALLOWED_EMAILS or bool(ALLOWED_EMAIL_DOMAINS.match(domain))


def is_fictional_phone(match: re.Match[str]) -> bool:
    """555 exchanges (555-0100 to 555-0199 are reserved for fiction) and 555 area codes."""
    area = match.group("area1") or match.group("area2")
    return match.group("exchange") == "555" or area == "555"


def scan_line(text: str, terms: Sequence[Term] = ()) -> Iterator[tuple[str, str]]:
    """Yield ``(kind, masked detail)`` for every problem on one line of text."""
    if ALLOW_PRAGMA in text:
        return
    for label, pattern in TOKEN_PATTERNS:
        for m in pattern.finditer(text):
            yield "credential", f"{label} {mask(m.group(0))}"
    for m in ASSIGNMENT.finditer(text):
        value = m.group("value")
        if not m.group("quote") and CODE_NAME.fullmatch(value):
            continue  # an unquoted lowercase name is a variable reference, not a literal
        if not PLACEHOLDER.match(value):
            yield "credential", f"literal value assigned to a secret-like name: {mask(value)}"
    for m in EMAIL.finditer(text):
        if not is_allowed_email(m.group(0), m.group("domain")):
            yield "email", mask(m.group(0))
    for m in PHONE.finditer(text):
        if not is_fictional_phone(m):
            yield "phone", mask(m.group(0))
    for term in terms:
        for m in term.pattern.finditer(text):
            yield "personal-term", f"{term.label} matched {mask(m.group(0))}"


def scan_text(
    path: str, lines: Iterable[tuple[int, str]], terms: Sequence[Term] = ()
) -> list[Finding]:
    findings = []
    for number, text in lines:
        for kind, detail in scan_line(text, terms):
            findings.append(Finding(path, number, kind, detail))
    return findings


def scan_path_name(path: str, terms: Sequence[Term] = ()) -> list[Finding]:
    """Check a file's own name: private files, and personal terms in the path."""
    findings = []
    if is_private_path(path):
        findings.append(Finding(path, 0, "private-file", "this file must never be committed"))
    for term in terms:
        if term.pattern.search(path):
            findings.append(Finding(path, 0, "personal-term", f"{term.label} in the file name"))
    return findings


# --------------------------------------------------------------------------- diff parsing


HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(?P<start>\d+)(?:,\d+)? @@")


def added_lines_from_diff(diff: str) -> dict[str, list[tuple[int, str]]]:
    """Map each file in a unified diff (``git diff -U0``) to its added ``(line, text)`` pairs."""
    result: dict[str, list[tuple[int, str]]] = {}
    current: str | None = None
    number = 0
    for line in diff.splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            current = None if target == "/dev/null" else target.removeprefix("b/")
            if current is not None:
                result.setdefault(current, [])
            continue
        if line.startswith(("--- ", "diff --git ", "index ")):
            continue
        hunk = HUNK.match(line)
        if hunk:
            number = int(hunk.group("start"))
            continue
        if current is None:
            continue
        if line.startswith("+"):
            result[current].append((number, line[1:]))
            number += 1
        elif line.startswith(" "):
            number += 1
    return result


# --------------------------------------------------------------------------- git


def git(args: Sequence[str], cwd: Path) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"git {' '.join(args)} failed")
    return proc.stdout


def repo_root(start: Path) -> Path:
    return Path(git(["rev-parse", "--show-toplevel"], start).strip())


def scan_staged(root: Path, terms: Sequence[Term]) -> list[Finding]:
    findings: list[Finding] = []
    names = git(["diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"], root)
    for name in filter(None, names.split("\0")):
        findings.extend(scan_path_name(name, terms))
    diff = git(["diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--text"], root)
    for path, lines in added_lines_from_diff(diff).items():
        findings.extend(scan_text(path, lines, terms))
    return findings


def read_lines(path: Path) -> list[tuple[int, str]] | None:
    """Return numbered lines of a text file, or None for a binary file."""
    data = path.read_bytes()
    if b"\0" in data[:8192]:
        return None
    text = data.decode("utf-8", errors="replace")
    return list(enumerate(text.splitlines(), start=1))


def scan_files(paths: Iterable[Path], root: Path, terms: Sequence[Term]) -> list[Finding]:
    findings: list[Finding] = []
    for path in paths:
        try:
            shown = path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            shown = path.as_posix()
        findings.extend(scan_path_name(shown, terms))
        if not path.is_file():
            continue
        lines = read_lines(path)
        if lines is not None:
            findings.extend(scan_text(shown, lines, terms))
    return findings


# --------------------------------------------------------------------------- CLI


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Scan staged changes (default), all tracked files or given files for "
        "personal data and credentials."
    )
    parser.add_argument(
        "paths", nargs="*", type=Path, help="files to scan instead of staged changes"
    )
    parser.add_argument("--all", action="store_true", help="scan every file tracked by git")
    parser.add_argument(
        "--terms-file",
        type=Path,
        help=f"private file of personal terms (default: {DEFAULT_TERMS_FILE} in the repo root)",
    )
    parser.add_argument(
        "--require-terms",
        action="store_true",
        help="fail if no personal terms were loaded (a missing terms file is not ignored)",
    )
    return parser


def main(argv: Sequence[str] | None = None, cwd: Path | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    cwd = Path.cwd() if cwd is None else cwd
    try:
        root = repo_root(cwd) if (args.all or not args.paths) else cwd
        terms_file = args.terms_file or root / DEFAULT_TERMS_FILE
        terms = load_terms(terms_file)
        if args.require_terms and not terms:
            print(f"error: no personal terms loaded from {terms_file} or {TERMS_ENV_VAR}",
                  file=sys.stderr)
            return 2
        if args.paths:
            findings = scan_files(args.paths, root, terms)
            scope = f"{len(args.paths)} file(s)"
        elif args.all:
            tracked = [root / p for p in git(["ls-files", "-z"], root).split("\0") if p]
            findings = scan_files(tracked, root, terms)
            scope = f"{len(tracked)} tracked file(s)"
        else:
            findings = scan_staged(root, terms)
            scope = "staged changes"
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    for finding in findings:
        print(finding)
    if findings:
        print(
            f"check_no_secrets: {len(findings)} finding(s) in {scope}. Fix them before committing.",
            file=sys.stderr,
        )
        return 1
    print(f"check_no_secrets: clean ({scope}, {len(terms)} personal term(s)).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
