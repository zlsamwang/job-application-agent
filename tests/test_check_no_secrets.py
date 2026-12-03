"""Tests for tools/check_no_secrets.py.

Fake credentials are assembled from pieces at runtime so that this file itself passes the scanner.
Every name, address and number here is fictional.
"""

import shutil
import subprocess
from pathlib import Path

import pytest
from check_no_secrets import (
    ALLOW_PRAGMA,
    TERMS_ENV_VAR,
    Finding,
    added_lines_from_diff,
    is_private_path,
    load_terms,
    main,
    mask,
    parse_terms,
    scan_line,
    scan_path_name,
)


def kinds(text, terms=()):
    return [kind for kind, _ in scan_line(text, terms)]


# --------------------------------------------------------------------------- private files


@pytest.mark.parametrize(
    "path",
    [
        "profile.yaml",
        "sub/dir/profile.yaml",
        "answers.md",
        "applications.csv",
        "linkedin_applied.md",
        "search_preferences.md",
        "shortlist_2026-01-01.md",
        "cover_letters/acme.md",
        "cover_letter_guide.md",
        "chrome-profile/Default/Cookies",
        "screenshots/step1.txt",
        "resumes/resume.pdf",
        "Resume.PDF",
        "shot.png",
        ".env",
        ".env.local",
        "deploy.pem",
        "credentials-prod.json",
        ".personal-terms.txt",
        ".claude/settings.local.json",
        "windows\\path\\profile.yaml",
    ],
)
def test_private_paths_are_flagged(path):
    assert is_private_path(path)


@pytest.mark.parametrize(
    "path",
    [
        "examples/profile.example.yaml",
        "examples/answers.example.md",
        "examples/applications.example.csv",
        ".env.example",
        "docs/SAFETY.md",
        "tools/check_no_secrets.py",
        "docs/cover_letters.md",
        "my-shortlist.md",
    ],
)
def test_public_paths_are_allowed(path):
    assert not is_private_path(path)


# --------------------------------------------------------------------------- credentials


def test_known_token_formats():
    samples = [
        "ghp_" + "a1B2" * 9,
        "github_pat_" + "Ab_1" * 12,
        "AKIA" + "ABCDEFGHIJ234567",
        "xoxb-" + "1234567890-abcdef",
        "AIza" + "B" * 35,
        "sk-" + "ant-" + "q" * 30,
        "-----BEGIN " + "RSA PRIVATE KEY-----",
    ]
    for sample in samples:
        assert kinds(f"value {sample} end") == ["credential"], sample


@pytest.mark.parametrize(
    "line",
    [
        'password = "' + "hun" + 'ter22"',
        "api_key: " + "q7Zr9Lm2Vx",
        '"token": "' + "abcd" + '1234efgh"',
        "DB_PASSWORD=" + "s3cr3tvalue",
        "client_secret := " + "'zz" + "top99'",
        'password: "' + 'opensesame"',
    ],
)
def test_literal_secret_assignments(line):
    assert "credential" in kinds(line)


@pytest.mark.parametrize(
    "line",
    [
        'password = os.environ["JOB_AGENT_PASSWORD"]',
        "token = os.getenv('X')",
        "password: <your password>",
        "api_key = ${API_KEY}",
        "password = ******",
        "secret: Iterable[str] = ()",
        "secret = [label] if is_secret(field) else []",
        '{"Password": (MASK, "<different>")}',
        "password = password_from_env()",
        "token = JOB_AGENT_TOKEN",
        "The password field is cleared after a reload.",
        "Never store a password or token in a file.",
        "password: ask",
        "bad = check(expected, actual, secret=secret)",
    ],
)
def test_non_secrets_are_not_reported(line):
    assert kinds(line) == []


# --------------------------------------------------------------------------- email and phone


@pytest.mark.parametrize(
    "line",
    [
        "alex.example@example.com",
        "a@mail.example.org",
        "someone@corp.test",
        "1+name@users.noreply.github.com",
        "git@github.com:owner/repo.git",
    ],
)
def test_allowed_emails(line):
    assert kinds(line) == []


def test_real_looking_email_is_flagged():
    assert kinds("contact: jordan.sample@" + "mailbox.io") == ["email"]


@pytest.mark.parametrize(
    "line", ['phone: "+1 312-555-0100"', "(555) 201-0000", "call 555.010.0000"]
)
def test_fictional_phone_numbers_are_allowed(line):
    assert kinds(line) == []


# Assembled at runtime so this file passes the scanner.
REAL_LOOKING_PHONES = ["+1 312-" + "444-1234", "(312) " + "444-1234", "tel 312." + "444.1234 x"]


@pytest.mark.parametrize("line", REAL_LOOKING_PHONES)
def test_real_looking_phone_numbers_are_flagged(line):
    assert kinds(line) == ["phone"]


@pytest.mark.parametrize("line", ["2026-11-28", "v1.2.3", "id 123-456-7890-1", "port 9222"])
def test_dates_and_ids_are_not_phones(line):
    assert kinds(line) == []


# --------------------------------------------------------------------------- personal terms


def test_parse_terms_plain_regex_and_comments():
    terms = parse_terms(
        ["# my private terms", "", "Jordan Q. Sample", r"re:\b404 Fake (St|Street)\b"]
    )
    assert len(terms) == 2
    assert kinds("Name: jordan q. sample", terms) == ["personal-term"]
    assert kinds("Lives at 404 Fake Street", terms) == ["personal-term"]
    assert kinds("Jordan Sample", terms) == []


def test_bad_regex_term_raises():
    with pytest.raises(ValueError, match="regular expression"):
        parse_terms(["re:(unclosed"])


def test_load_terms_from_file_and_env(tmp_path):
    terms_file = tmp_path / "terms.txt"
    terms_file.write_text("Jordan\n", encoding="utf-8")
    terms = load_terms(terms_file, env={TERMS_ENV_VAR: "Quill; ;Fakeville"})
    assert len(terms) == 3
    assert load_terms(tmp_path / "missing.txt", env={}) == []


def test_terms_report_masks_the_value():
    terms = parse_terms(["Fakeville"])
    [(kind, detail)] = list(scan_line("born in Fakeville", terms))
    assert kind == "personal-term"
    assert "Fakeville" not in detail and "term #1" in detail


def test_personal_term_in_file_name():
    terms = parse_terms(["jordan"])
    found = scan_path_name("docs/jordan_notes.md", terms)
    assert [f.kind for f in found] == ["personal-term"]


def test_allow_pragma_skips_line():
    line = "contact jordan@" + "mailbox.io  # " + ALLOW_PRAGMA
    assert kinds(line) == []


# --------------------------------------------------------------------------- helpers


def test_mask():
    assert mask("abc") == "***"
    assert mask("abcdefgh") == "ab******"
    assert mask("abcdefghijklmnop") == "abcd" + "*" * 12


def test_finding_str():
    assert str(Finding("a.py", 3, "email", "x")) == "a.py:3: email: x"
    assert str(Finding("profile.yaml", 0, "private-file", "y")) == "profile.yaml: private-file: y"


def test_added_lines_from_diff():
    diff = "\n".join(
        [
            "diff --git a/x.md b/x.md",
            "index 111..222 100644",
            "--- a/x.md",
            "+++ b/x.md",
            "@@ -2,0 +3,2 @@",
            "+first added",
            "+second added",
            "@@ -9 +11 @@",
            "-old line",
            "+replacement",
            "diff --git a/gone.md b/gone.md",
            "--- a/gone.md",
            "+++ /dev/null",
            "@@ -1 +0,0 @@",
            "-removed",
        ]
    )
    assert added_lines_from_diff(diff) == {
        "x.md": [(3, "first added"), (4, "second added"), (11, "replacement")]
    }


# --------------------------------------------------------------------------- command line


def test_main_on_files(tmp_path, capsys):
    clean = tmp_path / "clean.md"
    clean.write_text("Alex Example, alex.example@example.com\n", encoding="utf-8")
    dirty = tmp_path / "dirty.md"
    dirty.write_text("ok\npassword = " + "'hunter" + "22'\n", encoding="utf-8")

    assert main([str(clean)], cwd=tmp_path) == 0
    assert "clean" in capsys.readouterr().out

    assert main([str(clean), str(dirty)], cwd=tmp_path) == 1
    out = capsys.readouterr().out
    assert "dirty.md:2: credential" in out
    assert "hunter22" not in out


def test_main_require_terms(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv(TERMS_ENV_VAR, raising=False)
    note = tmp_path / "note.md"
    note.write_text("hello\n", encoding="utf-8")
    assert main([str(note), "--require-terms"], cwd=tmp_path) == 2
    terms = tmp_path / "t.txt"
    terms.write_text("Quillfeather\n", encoding="utf-8")
    assert main([str(note), "--require-terms", "--terms-file", str(terms)], cwd=tmp_path) == 0
    capsys.readouterr()


needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


def run_git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@needs_git
def test_main_staged_changes(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv(TERMS_ENV_VAR, raising=False)
    repo = tmp_path / "repo"
    repo.mkdir()
    run_git(repo, "init", "-q")
    (repo / "notes.md").write_text("Old line by Quillfeather\n", encoding="utf-8")
    run_git(repo, "add", "notes.md")
    run_git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "init")
    (repo / ".personal-terms.txt").write_text("Quillfeather\n", encoding="utf-8")

    # Only added lines count: the committed line with the term is not reported.
    (repo / "notes.md").write_text("Old line by Quillfeather\nnew clean line\n", encoding="utf-8")
    run_git(repo, "add", "notes.md")
    assert main([], cwd=repo) == 0

    (repo / "notes.md").write_text("Old line by Quillfeather\nnew line by quillfeather\n",
                                   encoding="utf-8")
    (repo / "profile.yaml").write_text("name: fake\n", encoding="utf-8")
    run_git(repo, "add", "notes.md")
    run_git(repo, "add", "-f", "profile.yaml")
    assert main([], cwd=repo) == 1
    out = capsys.readouterr().out
    assert "notes.md:2: personal-term" in out
    assert "profile.yaml: private-file" in out
    assert "notes.md:1:" not in out


@needs_git
def test_main_outside_git_repo_is_an_error(tmp_path, capsys):
    assert main(["--all"], cwd=tmp_path) == 2
    assert "error" in capsys.readouterr().err
