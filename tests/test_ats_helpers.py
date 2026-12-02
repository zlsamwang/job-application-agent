"""Tests for tools/browser/ats_helpers.py.

Pure functions are tested without a browser. The browser test at the end drives a headless
Chrome (throwaway profile) over fake pages that imitate the playbook patterns: a custom
dropdown, a lazy-loaded search list, an iCIMS-style widget inside an iframe, and a progress bar
that contains the word "Submit". It is skipped when Playwright or Chrome is missing.
"""

import pytest
from ats_helpers import (
    PLAYBOOKS,
    AmbiguousOption,
    ConfirmationRequired,
    OptionNotFound,
    classify_page,
    click_button,
    css_string,
    detect_ats,
    find_resets,
    icims_selectors,
    is_submit_like,
    month_year,
    normalize_option,
    pick_exact_option,
    playbook_for,
    suffix_selector,
    wait_seconds_for,
)
from conftest import ROOT

# --------------------------------------------------------------------------- detect_ats


@pytest.mark.parametrize(
    "url, want",
    [
        ("https://example.wd5.myworkdayjobs.com/en-US/Careers/job/Intern_R1", "workday"),
        ("https://careers-example.icims.com/jobs/1234/intern/job", "icims"),
        ("https://career4.successfactors.com/career?company=Example", "successfactors"),
        ("https://example.jobs2web.com/job/Intern/1/", "successfactors"),
        ("https://boards.greenhouse.io/example/jobs/123", "greenhouse"),
        ("https://job-boards.greenhouse.io/example/jobs/123", "greenhouse"),
        ("https://careers.example.com/jobs?ref=greenhouse.io", None),
        ("https://notgreenhouse.io/jobs/1", None),
        ("not a url", None),
    ],
)
def test_detect_ats(url, want):
    assert detect_ats(url) == want


def test_playbook_paths_exist():
    for path in PLAYBOOKS.values():
        assert (ROOT / path).is_file()
    assert playbook_for("https://boards.greenhouse.io/x/jobs/1") == "docs/ats/greenhouse.md"
    assert playbook_for("https://example.com") is None


# --------------------------------------------------------------------------- exact options


def test_normalize_option():
    assert normalize_option("  Yes,\n I  agree ") == "yes, i agree"
    assert normalize_option(None) == ""


def test_pick_exact_option_never_matches_substrings():
    options = ["Female", "Male", "Decline to self-identify"]
    assert pick_exact_option(options, "Male") == 1
    assert pick_exact_option(options, " male ") == 1
    veteran = ["I identify as a veteran, just not a protected veteran", "I am not a veteran"]
    with pytest.raises(OptionNotFound, match="options seen"):
        pick_exact_option(veteran, "not a protected veteran")
    with pytest.raises(OptionNotFound):
        pick_exact_option(["Yes, I have a disability"], "Yes")


def test_pick_exact_option_ambiguous_and_empty():
    with pytest.raises(AmbiguousOption):
        pick_exact_option(["Georgia", "georgia "], "Georgia")
    with pytest.raises(ValueError):
        pick_exact_option(["A"], "  ")
    with pytest.raises(OptionNotFound):
        pick_exact_option([], "A")


# --------------------------------------------------------------------------- page status


def test_classify_page_submitted_closed_errors():
    s = classify_page("Thank you for applying!\nWe will be in touch.")
    assert s == {"submitted": True, "closed": False, "captcha": False, "errors": []}
    assert classify_page("This position has been filled.")["closed"] is True
    text = "Step 2 of 5\nEmail is required\nPhone: invalid format\nPlease select a country\nOK"
    assert classify_page(text)["errors"] == [
        "Email is required", "Phone: invalid format", "Please select a country"]


def test_classify_page_captcha_from_frames_and_error_cap():
    s = classify_page("", ["https://example.com/apply", "https://newassets.hcaptcha.com/x"])
    assert s["captcha"] is True
    assert classify_page("", ["https://example.com"])["captcha"] is False
    many = "\n".join(f"Field {i} is required" for i in range(9))
    assert len(classify_page(many)["errors"]) == 5


@pytest.mark.parametrize(
    "name, want",
    [
        ("Submit", True), ("Submit application", True), ("Submit - Finish", True),
        ("Finish", True), ("Apply", True), ("  apply ", True), ("Send application", True),
        ("Apply now", False), ("Apply Manually", False), ("Apply for this job online", False),
        ("Save and Continue", False), ("Next", False), ("", False),
    ],
)
def test_is_submit_like(name, want):
    assert is_submit_like(name) is want


# --------------------------------------------------------------------------- formats, selectors


@pytest.mark.parametrize(
    "raw, want",
    [("2025-06", "06/2025"), ("2025-6-15", "06/2025"), ("6/2025", "06/2025"),
     (" 12/2024 ", "12/2024")],
)
def test_month_year(raw, want):
    assert month_year(raw) == want


@pytest.mark.parametrize("raw", ["present", "2025", "2025-13", "13/2025", "", "June 2025"])
def test_month_year_rejects(raw):
    with pytest.raises(ValueError):
        month_year(raw)


def test_css_string_escapes_quotes_and_backslashes():
    assert css_string('a"b') == '"a\\"b"'
    assert css_string("a\\b") == '"a\\\\b"'


def test_icims_selectors():
    sel = icims_selectors("rcf3048", 'United States "US"')
    assert sel["anchor"] == '[id="rcf3048_icimsDropdown"]'
    assert sel["search"] == '[id="rcf3048_icimsDropdown_ctnr"] input.dropdown-search'
    assert sel["selected"] == '[id="rcf3048_fakeSelected_icimsDropdown"]'
    assert sel["option"] == '[id="rcf3048_dropdown-results"] li[title="United States \\"US\\""]'
    assert "option" not in icims_selectors("x")
    with pytest.raises(ValueError):
        icims_selectors("")


def test_suffix_selector():
    assert suffix_selector("--jobTitle") == 'input[id$="--jobTitle"]'
    assert suffix_selector("--startDate", tag="div") == 'div[id$="--startDate"]'
    with pytest.raises(ValueError):
        suffix_selector("")


def test_find_resets():
    before = {"How did you hear about us?": "Career fair", "Please specify": "Campus event",
              "Notes": ""}
    after = {"How did you hear about us?": "Website", "Please specify": "", "Notes": ""}
    assert find_resets(before, after) == {"Please specify": "Campus event"}
    assert find_resets({"A": "x"}, {}) == {"A": "x"}
    assert find_resets({"A": "x"}, {"A": "y"}) == {}


def test_wait_seconds_for():
    calls = []

    def ready():
        calls.append(1)
        return len(calls) >= 3

    assert wait_seconds_for(ready, timeout_s=2, interval_s=0.01) is True
    assert wait_seconds_for(lambda: False, timeout_s=0.05, interval_s=0.01) is False


def test_click_button_refuses_submit_without_confirmation():
    class NoPage:  # any page access would fail the test
        def __getattr__(self, name):
            raise AssertionError("page must not be touched")

    with pytest.raises(ConfirmationRequired):
        click_button(NoPage(), "Submit application")


# --------------------------------------------------------------------------- browser test

FAKE_PAGE = """
<!doctype html>
<div class="progress"><span>Info</span> <span>Questions</span> <span>Submit</span></div>
<h1>Fake application</h1>

<button id="gender" aria-haspopup="listbox">Select One</button>
<ul id="gender-list" role="listbox" style="display:none">
  <li role="option">Female</li><li role="option">Male</li>
  <li role="option">I do not wish to answer</li>
</ul>

<label for="school">School</label><input id="school" role="combobox">
<ul id="school-list" role="listbox"></ul>

<button type="button" id="next">Save and Continue</button>
<button type="button" id="final">Submit</button>
<p id="log"></p>

<iframe id="ats" srcdoc='
  <select id="rcf1" style="display:none"><option>United States</option></select>
  <a id="rcf1_icimsDropdown" href="#">Make a Selection</a>
  <div id="rcf1_icimsDropdown_ctnr" class="dropdown-invisible">
    <input class="dropdown-search">
    <ul id="rcf1_dropdown-results">
      <li title="Canada">Canada</li><li title="United States">United States</li>
      <li title="United States Minor Outlying Islands">United States Minor Outlying...</li>
    </ul>
  </div>
  <span id="rcf1_fakeSelected_icimsDropdown">Make a Selection</span>
  <script>
    const c = document.getElementById("rcf1_icimsDropdown_ctnr");
    document.getElementById("rcf1_icimsDropdown").onclick = (e) => {
      e.preventDefault(); c.className = "";
    };
    document.querySelectorAll("#rcf1_dropdown-results li").forEach((li) => li.onclick = () => {
      document.getElementById("rcf1_fakeSelected_icimsDropdown").innerText = li.title;
      c.className = "dropdown-invisible";
    });
  </script>'></iframe>

<script>
  const list = document.getElementById("gender-list");
  const btn = document.getElementById("gender");
  btn.onclick = () => { list.style.display = "block"; };
  btn.onkeydown = (e) => { if (e.key === "Escape") list.style.display = "none"; };
  list.querySelectorAll("li").forEach((li) => li.onclick = () => {
    btn.innerText = li.innerText; list.style.display = "none";
  });
  // Lazy list: options appear only after real key events, like many ATS search fields.
  const schools = ["Example State University", "Example University", "Sample College"];
  const box = document.getElementById("school");
  const out = document.getElementById("school-list");
  box.addEventListener("keyup", () => {
    out.innerHTML = "";
    schools.filter((s) => s.toLowerCase().includes(box.value.toLowerCase()))
      .forEach((s) => {
        const li = document.createElement("li");
        li.setAttribute("role", "option"); li.innerText = s;
        li.onclick = () => { box.value = s; out.innerHTML = ""; };
        out.appendChild(li);
      });
  });
  document.getElementById("next").onclick = () => {
    document.getElementById("log").innerText = "next clicked";
  };
  document.getElementById("final").onclick = () => {
    document.body.innerHTML = "<h1>Thank you for applying</h1>";
  };
</script>
"""


def test_browser_ats_patterns(headless_debug_chrome):
    from ats_helpers import (
        frame_with,
        icims_pick,
        page_status,
        pick_custom_option,
        type_and_pick,
        wait_until,
    )
    from cdp_helpers import attach

    with attach(port=headless_debug_chrome, new_tab=True) as page:
        page.set_content(FAKE_PAGE)
        status = page_status(page)
        assert status["submitted"] is False and status["captcha"] is False

        # Custom dropdown: exact match, never the substring.
        assert pick_custom_option(page, "#gender", "Male") == "Male"
        with pytest.raises(OptionNotFound):
            pick_custom_option(page, "#gender", "Decline")
        assert page.locator("#gender-list").is_visible() is False  # closed again

        # Lazy list: typing key by key loads options; the exact one is picked.
        assert type_and_pick(page, "#school", "example", "Example University") == (
            "Example University")
        assert page.locator("#school").input_value() == "Example University"

        # iCIMS-style widget inside an iframe.
        frame = frame_with(page, selector="#rcf1_icimsDropdown")
        assert frame is not None and frame != page.main_frame
        assert icims_pick(frame, "rcf1", "United States") == "United States"
        with pytest.raises(OptionNotFound):
            icims_pick(frame, "rcf1", "United")
        assert frame_with(page, selector="#does-not-exist") is None

        # Buttons: by role and exact name; the progress-bar text is never clicked.
        click_button(page, "Save and Continue")
        assert wait_until(page, "() => document.getElementById('log').innerText !== ''")
        with pytest.raises(ConfirmationRequired):
            click_button(page, "Submit")
        assert page_status(page)["submitted"] is False
        assert wait_until(page, "() => false", timeout_ms=200) is False

        # Only after explicit confirmation from the user may the caller submit.
        click_button(page, "Submit", user_confirmed=True)
        assert wait_until(page, "() => document.body.innerText.includes('Thank you')")
        assert page_status(page)["submitted"] is True
