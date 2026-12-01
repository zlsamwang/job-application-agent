"""Tests for tools/browser/cdp_helpers.py.

The pure functions are tested without a browser. The browser tests at the end run only when
Playwright and a local Chrome are available (they use a headless Chrome with a throwaway
profile and a fake form) and are skipped otherwise.
"""

import shutil
import socket
import subprocess
import time
from pathlib import Path

import pytest
from cdp_helpers import (
    MASK,
    AmbiguousField,
    FieldNotFound,
    MissingCredential,
    ReadBackMismatch,
    cdp_url,
    format_fields,
    is_port_open,
    is_secret_field,
    label_says_required,
    mask_field,
    match_label,
    normalize_label,
    password_from_env,
    readback_mismatches,
    screenshot_path,
)

# --------------------------------------------------------------------------- cdp_url / port


def test_cdp_url_default_and_custom_port():
    assert cdp_url() == "http://127.0.0.1:9222"
    assert cdp_url(9333, "localhost") == "http://localhost:9333"
    assert cdp_url(9222, "::1") == "http://[::1]:9222"


@pytest.mark.parametrize("port", [0, 70000, -1, "9222", True, 9222.0])
def test_cdp_url_rejects_bad_ports(port):
    with pytest.raises(ValueError):
        cdp_url(port)


def test_cdp_url_refuses_remote_hosts():
    with pytest.raises(ValueError, match="this machine"):
        cdp_url(9222, "192.0.2.10")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_is_port_open_true_for_listening_socket():
    with socket.socket() as srv:
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        assert is_port_open(srv.getsockname()[1])


def test_is_port_open_false_for_closed_port():
    assert not is_port_open(free_port(), timeout=0.2)


# --------------------------------------------------------------------------- labels


@pytest.mark.parametrize(
    "raw, want",
    [
        ("First Name", "first name"),
        ("  First   Name * ", "first name"),
        ("First Name:", "first name"),
        ("* Email", "email"),
        ("Phone (required)", "phone"),
        ("Website (Optional)", "website"),
        ("City\n*", "city"),
        ("", ""),
        (None, ""),
    ],
)
def test_normalize_label(raw, want):
    assert normalize_label(raw) == want


@pytest.mark.parametrize(
    "raw, want",
    [("First Name *", True), ("* Email", True), ("Phone (Required)", True),
     ("Website (optional)", False), ("Last Name", False), ("", False), (None, False)],
)
def test_label_says_required(raw, want):
    assert label_says_required(raw) is want


FIELDS = [
    {"index": 0, "tag": "INPUT", "type": "text", "label": "First Name *", "value": ""},
    {"index": 1, "tag": "INPUT", "type": "text", "label": "Last Name", "value": ""},
    {"index": 2, "tag": "SELECT", "type": "select-one", "label": "Gender", "value": ""},
    {"index": 3, "tag": "INPUT", "type": "password", "label": "Password", "value": "hunter2"},
]


def test_match_label_exact_after_normalizing():
    assert match_label(FIELDS, "first name")["index"] == 0
    assert match_label(FIELDS, "Last Name:")["index"] == 1


def test_match_label_never_matches_substrings():
    with pytest.raises(FieldNotFound) as err:
        match_label(FIELDS, "Name")
    assert "Last Name" in str(err.value)


def test_match_label_ambiguous_raises():
    dup = [*FIELDS, {"index": 9, "label": "Last Name"}]
    with pytest.raises(AmbiguousField):
        match_label(dup, "Last Name")


def test_match_label_empty_label_raises():
    with pytest.raises(ValueError):
        match_label(FIELDS, "  * ")


# --------------------------------------------------------------------------- secrets and masking


def test_mask_field_hides_password_values_only():
    assert mask_field(FIELDS[3])["value"] == MASK
    assert FIELDS[3]["value"] == "hunter2"  # original not modified
    assert mask_field({"type": "password", "value": ""})["value"] == ""
    assert mask_field({"type": "text", "value": "Alex"})["value"] == "Alex"
    assert is_secret_field({"type": "PASSWORD"})


def test_format_fields_masks_passwords_and_truncates():
    long = {"index": 4, "tag": "TEXTAREA", "type": "textarea", "label": "Why us?",
            "value": "x" * 100, "required": True}
    text = format_fields([*FIELDS, long], max_value=20)
    assert "hunter2" not in text
    assert MASK in text
    assert "x" * 17 + "..." in text and "x" * 18 not in text
    assert "required" in text
    assert text.splitlines()[0].split()[:3] == ["#", "tag", "type"]


def test_password_from_env_reads_variable():
    assert password_from_env("X_PW", env={"X_PW": "s3"}) == "s3"


@pytest.mark.parametrize("env", [{}, {"X_PW": ""}])
def test_password_from_env_missing_names_only_the_variable(env):
    with pytest.raises(MissingCredential) as err:
        password_from_env("X_PW", env=env)
    assert "X_PW" in str(err.value)


# --------------------------------------------------------------------------- read-back


def test_readback_no_mismatch_ignores_surrounding_whitespace():
    assert readback_mismatches({"City": "Springfield"}, {"City": " Springfield "}) == {}


def test_readback_reports_differences_and_missing():
    bad = readback_mismatches({"A": "1", "B": "2", "C": "3"}, {"A": "1", "B": "20"})
    assert bad == {"B": ("2", "20"), "C": ("3", "<missing>")}


def test_readback_is_case_sensitive():
    assert readback_mismatches({"State": "IL"}, {"State": "il"}) == {"State": ("IL", "il")}


def test_readback_masks_secret_keys():
    bad = readback_mismatches({"Password": "abc"}, {"Password": "abd"}, secret=["Password"])
    assert bad == {"Password": (MASK, "<different>")}
    assert "abc" not in repr(bad) and "abd" not in repr(bad)


# --------------------------------------------------------------------------- screenshot paths


@pytest.mark.parametrize(
    "name, want",
    [
        ("workday step 2", "workday_step_2.png"),
        ("../../etc/passwd", "passwd.png"),
        ("..\\..\\x", "x.png"),
        ("review.png", "review.png"),
        ("", "page.png"),
        ("***", "page.png"),
    ],
)
def test_screenshot_path_is_safe(name, want, tmp_path):
    p = screenshot_path(name, tmp_path)
    assert p.parent == tmp_path
    assert p.name == want


# --------------------------------------------------------------------------- browser (optional)

FAKE_FORM = """
<form>
  <label for="fn">First Name *</label><input id="fn" required>
  <label for="ln">Last Name</label><input id="ln">
  <label>Email <input id="em" type="email"></label>
  <input id="ph" aria-label="Phone (required)">
  <label for="st">State</label>
  <select id="st"><option></option><option>Illinois</option><option>Indiana</option></select>
  <label for="pw">Password</label><input id="pw" type="password">
  <input type="hidden" name="csrf" value="ignored">
  <input id="gone" aria-label="Hidden duplicate" style="display:none">
  <button type="submit">Submit</button>
</form>
"""


def _find_chrome() -> str | None:
    for c in (
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ):
        if Path(c).exists():
            return c
    return shutil.which("google-chrome") or shutil.which("chrome") or shutil.which("chromium")


@pytest.fixture
def headless_debug_chrome(tmp_path):
    pytest.importorskip("playwright.sync_api")
    exe = _find_chrome()
    if not exe:
        pytest.skip("Chrome not installed")
    port = free_port()
    proc = subprocess.Popen(
        [exe, "--headless=new", f"--remote-debugging-port={port}",
         f"--user-data-dir={tmp_path / 'profile'}", "--no-first-run", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.time() + 20
        while time.time() < deadline and not is_port_open(port):
            time.sleep(0.2)
        if not is_port_open(port):
            pytest.skip("headless Chrome did not open its debug port")
        yield port
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_browser_fill_and_read_back(headless_debug_chrome, tmp_path):
    from cdp_helpers import (
        attach,
        fill_by_label,
        fill_many_by_label,
        list_fields,
        read_values,
        screenshot,
    )

    with attach(port=headless_debug_chrome, new_tab=True) as page:
        page.set_content(FAKE_FORM)
        fields = list_fields(page)
        labels = [f["label"] for f in fields]
        assert labels == ["First Name *", "Last Name", "Email", "Phone (required)", "State",
                          "Password"]
        assert [f["required"] for f in fields] == [True, False, False, True, False, False]

        got = fill_many_by_label(page, {"First Name": "Alex", "Last Name": "Example",
                                        "Email": "alex@example.com", "Phone": "555-0100",
                                        "State": "Illinois"})
        assert got["State"] == "Illinois"
        assert fill_by_label(page, "Password", "not-a-real-password") == MASK

        values = read_values(page)
        assert values["Last Name"] == "Example"
        assert values["Password"] == MASK
        assert "not-a-real-password" not in repr(list_fields(page))

        with pytest.raises(FieldNotFound):
            fill_by_label(page, "Name", "Alex")
        with pytest.raises(FieldNotFound):
            fill_by_label(page, "Hidden duplicate", "x")
        with pytest.raises(Exception):  # noqa: B017  # "Ill" is not an exact option
            fill_by_label(page, "State", "Ill")

        page.set_content('<label for="z">Zip</label><input id="z" maxlength="3">')
        with pytest.raises(ReadBackMismatch):
            fill_by_label(page, "Zip", "12345")

        shot = screenshot(page, "fake form", tmp_path / "shots")
        assert shot.exists() and shot.name == "fake_form.png"


def test_attach_without_debug_chrome_gives_clear_error():
    from cdp_helpers import attach

    with pytest.raises(RuntimeError, match="start-chrome.ps1"):
        with attach(port=free_port()):
            pass
