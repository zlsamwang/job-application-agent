"""Run the sample pre-commit hook (tools/hooks/pre-commit) in a throwaway git repository.

Skipped when git or a POSIX `sh` is not available. Every value here is fictional.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def find_sh() -> str | None:
    found = shutil.which("sh")
    if found:
        return found
    git = shutil.which("git")
    if git:  # Git for Windows: <install>/cmd/git.exe -> <install>/bin/sh.exe
        candidate = Path(git).resolve().parent.parent / "bin" / "sh.exe"
        if candidate.exists():
            return str(candidate)
    return None


SH = find_sh()
pytestmark = pytest.mark.skipif(
    SH is None or shutil.which("git") is None, reason="needs git and a POSIX sh"
)


def run(cmd, cwd, env=None):
    return subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    (repo / "tools" / "hooks").mkdir(parents=True)
    shutil.copy(ROOT / "tools" / "check_no_secrets.py", repo / "tools")
    shutil.copy(ROOT / "tools" / "hooks" / "pre-commit", repo / "tools" / "hooks")
    run(["git", "init", "-q"], repo)
    return repo


def hook(repo, **extra_env):
    env = {k: v for k, v in os.environ.items() if not k.startswith("JOB_AGENT_")}
    env.update(extra_env)
    # Put the interpreter running the tests first on PATH so the hook finds a working Python.
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    return run([SH, "tools/hooks/pre-commit"], repo, env)


def stage(repo, name, text):
    (repo / name).write_text(text, encoding="utf-8")
    run(["git", "add", "-f", name], repo)


def test_blocks_without_personal_terms(repo):
    stage(repo, "notes.md", "Alex Example\n")
    result = hook(repo)
    assert result.returncode == 1
    assert "no personal terms" in result.stderr


def test_passes_clean_change_with_terms(repo):
    stage(repo, "notes.md", "Alex Example, alex.example@example.com\n")
    result = hook(repo, JOB_AGENT_SCAN_TERMS="Quillfeather")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "clean" in result.stdout


def test_blocks_personal_term_and_private_file(repo):
    (repo / ".personal-terms.txt").write_text("Quillfeather\n", encoding="utf-8")
    stage(repo, "notes.md", "Signed, J. Quillfeather\n")
    assert hook(repo).returncode == 1

    run(["git", "rm", "-q", "--cached", "notes.md"], repo)
    stage(repo, "profile.yaml", "name: fake\n")
    result = hook(repo)
    assert result.returncode == 1
    assert "private-file" in result.stdout


def test_no_terms_override_runs_generic_checks(repo):
    stage(repo, "notes.md", "nothing personal\n")
    assert hook(repo, JOB_AGENT_HOOK_NO_TERMS="1").returncode == 0
    stage(repo, "contact.md", "write to jordan@" + "mailbox.io\n")
    assert hook(repo, JOB_AGENT_HOOK_NO_TERMS="1").returncode == 1
