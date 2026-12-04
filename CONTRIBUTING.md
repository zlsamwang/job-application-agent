# Contributing

Thanks for your interest in improving job-application-agent. This project helps people apply to
jobs carefully, with a human in control, so contributions are judged first on safety and privacy,
then on usefulness.

## Ground rules

These are not negotiable; pull requests that weaken them will not be merged.

- **Human in the loop.** Nothing may submit an application, accept terms, sign, or answer legal,
  immigration or consent questions without the user's explicit confirmation. The default for
  every `policy:` key stays `ask`.
- **No CAPTCHA solving or bot-detection bypass** of any kind.
- **No stored credentials.** Passwords come only from an environment variable at runtime.
- **No LinkedIn or Handshake automation**, and no mass-apply features.
- **No real personal data.** Use only fictional data ("Alex Example", `example.com`/`example.org`
  domains, `555-01xx` phone numbers, fictional companies) in code, docs, fixtures and tests.

See [docs/SAFETY.md](docs/SAFETY.md) for the full list.

## Set up a development clone

```powershell
git clone https://github.com/zlsamwang/job-application-agent.git
cd job-application-agent
python -m pip install -r requirements-dev.txt
python -m pip install -r tools/browser/requirements.txt   # optional: runs the browser tests
git config --local core.hooksPath tools/hooks
```

Create a private, git-ignored `.personal-terms.txt` with your own name, email user name, phone
number and address, one per line, so the pre-commit hook can stop them from being committed
([details](tools/hooks/README.md)).

## Before you open a pull request

Run the same checks as CI:

```powershell
python -m ruff check .
python -m pytest
python tools/check_no_secrets.py --all
```

- Add or update tests for any change to `tools/`. Tests must use only fake fixtures and must not
  touch the network or real job sites; browser tests use a throwaway headless Chrome profile and
  a local fake page (see `tests/conftest.py`).
- Keep the parsers standard-library only. Only `tools/browser/` may use Playwright.
- Update the docs that describe your change: the skill files, `docs/CONFIGURATION.md` for new
  profile fields (with a fictional value in `examples/profile.example.yaml`), `docs/ats/` for new
  ATS behaviour, and the `[Unreleased]` section of [CHANGELOG.md](CHANGELOG.md).
- Write in clear, plain English.

## Good first contributions

- A playbook for another ATS family (Lever, Ashby, SmartRecruiters, Taleo), following the four
  sections used in [docs/ats/](docs/ats/README.md): entry flow, quirks, exact-match pitfalls and
  human steps. Describe patterns, not specific employers.
- Parser support for a format change in a public internship list, with a new fake fixture.
- Corrections to a playbook when a site's behaviour has changed.

## Reporting bugs and safety problems

Open an issue with steps to reproduce, using fictional data only. Never paste your profile,
answers, application log, cookies or screenshots of filled forms. If you find a way the agent
could act without the user's confirmation or leak private data, say so clearly in the issue title
so it is handled first.

## License

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
