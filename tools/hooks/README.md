# hooks

Sample git hooks. They are not active until you install them.

| Hook | What it does |
| --- | --- |
| [`pre-commit`](pre-commit) | Runs [`../check_no_secrets.py`](../check_no_secrets.py) on the staged changes with `--require-terms`, then `ruff check` on the staged Python files. Set `JOB_AGENT_HOOK_TESTS=1` to also run the unit tests. |

Install it once per clone, from the repository root:

```
git config --local core.hooksPath tools/hooks
```

or copy it into `.git/hooks/` (on macOS and Linux also `chmod +x .git/hooks/pre-commit`). Git for
Windows runs the hook with its bundled `sh`, so the same file works on Windows.

Before your first commit, create the private, git-ignored `.personal-terms.txt` in the repository
root with your own name, email user name, phone number, street address and any other strings
that must never be published (see [`docs/SAFETY.md`](../../docs/SAFETY.md#the-personal-data-scanner)).
Without it the hook blocks the commit. `JOB_AGENT_HOOK_NO_TERMS=1` runs only the generic checks.

The same lint, scanner and test steps run in CI on every push
([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)); CI cannot know your personal terms,
so the local hook is the check that protects your name and address.
