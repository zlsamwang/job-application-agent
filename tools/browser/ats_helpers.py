"""Helpers for the patterns described in the ATS playbooks (``docs/ats/``).

They build on ``cdp_helpers`` and cover what ``fill_by_label`` deliberately leaves out:

- ``detect_ats``: which playbook applies to a URL.
- ``page_status``: the cheap state probe to run before every action (the user may have clicked
  ahead, submitted, or hit a CAPTCHA).
- ``wait_until``: condition-based waiting instead of fixed sleeps.
- ``frame_with``: find the iframe that holds a form (iCIMS, embedded Greenhouse boards).
- ``pick_custom_option``: open a custom dropdown and click the option whose full text matches
  exactly ("Male" never picks "Female"), then read the result back.
- ``type_and_pick``: type into a search-then-select field key by key, then pick exactly.
- ``icims_pick``: the iCIMS ``icimsDropdown`` widget.
- ``click_button``: click a real button by its exact accessible name, never plain text.
- ``find_resets``: compare two ``read_values`` snapshots to spot answers a page cleared.

Like ``cdp_helpers``, nothing here clicks a final submit button on its own, solves a CAPTCHA,
or stores credentials. ``click_button`` refuses submit-like names unless the caller passes
``user_confirmed=True`` after the user has said yes in the conversation.

Functions above the "Browser functions" line are pure and unit tested without a browser.
"""

from __future__ import annotations

import re
import time
from collections.abc import Iterable, Mapping, Sequence
from typing import Any
from urllib.parse import urlparse

PLAYBOOKS = {
    "workday": "docs/ats/workday.md",
    "icims": "docs/ats/icims.md",
    "successfactors": "docs/ats/successfactors.md",
    "greenhouse": "docs/ats/greenhouse.md",
}

_HOST_RULES: tuple[tuple[str, str], ...] = (
    ("myworkdayjobs.com", "workday"),
    ("myworkdaysite.com", "workday"),
    ("workday.com", "workday"),
    ("icims.com", "icims"),
    ("successfactors.com", "successfactors"),
    ("successfactors.eu", "successfactors"),
    ("jobs2web.com", "successfactors"),
    ("greenhouse.io", "greenhouse"),
)

SUBMITTED_PHRASES = (
    "application submitted",
    "application has been submitted",
    "submitted successfully",
    "successfully applied",
    "successfully submitted",
    "thank you for applying",
    "thanks for applying",
    "we have received your application",
    "we've received your application",
)
CLOSED_PHRASES = (
    "no longer accepting applications",
    "no longer accepting",
    "no longer available",
    "position has been filled",
    "job is closed",
    "this job has expired",
)
CAPTCHA_URL_MARKERS = ("hcaptcha", "recaptcha", "captcha", "turnstile", "arkoselabs")
ERROR_WORDS = re.compile(r"\b(required|error|invalid|must be|please (enter|select|complete))\b",
                         re.IGNORECASE)
SUBMIT_WORDS = re.compile(
    r"\bsubmit\b|\bfinish\b|^apply$|\bsend (my )?application\b|\bcomplete (my )?application\b",
    re.IGNORECASE,
)


class OptionNotFound(LookupError):
    """No option's full text equals the wanted value."""


class AmbiguousOption(LookupError):
    """Several options have the same normalized text."""


class ConfirmationRequired(PermissionError):
    """The action would submit something and the user has not confirmed it."""


# --------------------------------------------------------------------------- pure functions


def detect_ats(url: str) -> str | None:
    """Return "workday", "icims", "successfactors", "greenhouse" or None for a URL.

    Only the host name is checked, so a query string that mentions a system does not count.
    Employer careers pages that embed a system in an iframe return None; check the frames.
    """
    host = (urlparse(url).hostname or "").lower()
    for suffix, name in _HOST_RULES:
        if host == suffix or host.endswith("." + suffix):
            return name
    return None


def playbook_for(url: str) -> str | None:
    """Return the repository path of the playbook that applies to ``url``, if any."""
    name = detect_ats(url)
    return PLAYBOOKS.get(name) if name else None


def normalize_option(text: str | None) -> str:
    """Collapse whitespace and casefold an option text for exact comparison."""
    return " ".join(str(text or "").split()).casefold()


def pick_exact_option(options: Sequence[str], wanted: str) -> int:
    """Return the index of the option whose full text equals ``wanted``.

    Comparison ignores case and repeated whitespace, nothing else: "Male" never matches
    "Female", "Yes" never matches "Yes, I have a disability". Raises OptionNotFound (listing
    what was seen) or AmbiguousOption.
    """
    want = normalize_option(wanted)
    if not want:
        raise ValueError("wanted option text must not be empty")
    hits = [i for i, o in enumerate(options) if normalize_option(o) == want]
    if not hits:
        seen = [str(o).strip() for o in options][:20]
        raise OptionNotFound(f"no option equals {wanted!r}; options seen: {seen}")
    if len(hits) > 1:
        raise AmbiguousOption(f"{len(hits)} options equal {wanted!r}; narrow the dropdown scope")
    return hits[0]


def classify_page(text: str, frame_urls: Iterable[str] = ()) -> dict[str, Any]:
    """Summarize page text into a status dict.

    Keys: ``submitted`` and ``closed`` (from known phrases), ``captcha`` (a CAPTCHA frame is
    present) and ``errors`` (up to five short lines that look like validation messages).
    """
    low = " ".join(str(text or "").split()).casefold()
    errors = []
    for line in str(text or "").splitlines():
        line = line.strip()
        if line and len(line) <= 160 and ERROR_WORDS.search(line):
            errors.append(line)
        if len(errors) == 5:
            break
    return {
        "submitted": any(p in low for p in SUBMITTED_PHRASES),
        "closed": any(p in low for p in CLOSED_PHRASES),
        "captcha": any(m in str(u).lower() for u in frame_urls for m in CAPTCHA_URL_MARKERS),
        "errors": errors,
    }


def is_submit_like(name: str) -> bool:
    """True if a button name looks like a final submit.

    "Submit", "Submit application", "Submit - Finish", "Finish" and a bare "Apply" count.
    Entry buttons such as "Apply now", "Apply Manually" or "Apply for this job online" do not.
    """
    return bool(SUBMIT_WORDS.search(" ".join(str(name or "").split())))


def month_year(value: str) -> str:
    """Convert "2025-06", "2025-06-15" or "06/2025" to Workday's "06/2025" form.

    Raises ValueError for anything else, including "present" (leave end dates for current
    roles empty and tick the "I currently work here" box instead).
    """
    s = str(value or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})(?:-\d{1,2})?", s)
    if m:
        year, month = int(m.group(1)), int(m.group(2))
    else:
        m = re.fullmatch(r"(\d{1,2})/(\d{4})", s)
        if not m:
            raise ValueError(f"not a month and year: {value!r}")
        month, year = int(m.group(1)), int(m.group(2))
    if not 1 <= month <= 12:
        raise ValueError(f"month out of range: {value!r}")
    return f"{month:02d}/{year:04d}"


def css_string(value: str) -> str:
    """Quote ``value`` for use inside a CSS attribute selector, e.g. ``[id="..."]``."""
    return '"' + str(value).replace("\\", "\\\\").replace('"', '\\"') + '"'


def icims_selectors(field_id: str, option_text: str | None = None) -> dict[str, str]:
    """Selectors for one iCIMS ``icimsDropdown`` widget built on the hidden select ``field_id``."""
    if not field_id:
        raise ValueError("field_id must not be empty")
    sel = {
        "anchor": f"[id={css_string(field_id + '_icimsDropdown')}]",
        "container": f"[id={css_string(field_id + '_icimsDropdown_ctnr')}]",
        "search": f"[id={css_string(field_id + '_icimsDropdown_ctnr')}] input.dropdown-search",
        "results": f"[id={css_string(field_id + '_dropdown-results')}]",
        "selected": f"[id={css_string(field_id + '_fakeSelected_icimsDropdown')}]",
    }
    if option_text is not None:
        sel["option"] = f"{sel['results']} li[title={css_string(option_text)}]"
    return sel


def suffix_selector(suffix: str, tag: str = "input") -> str:
    """Selector for elements whose id ends with ``suffix`` (Workday's renumbered rows).

    Use ``.last`` on the resulting locator to reach the newest row.
    """
    if not suffix:
        raise ValueError("suffix must not be empty")
    return f"{tag}[id$={css_string(suffix)}]"


def find_resets(before: Mapping[str, str], after: Mapping[str, str]) -> dict[str, str]:
    """Return ``{label: old value}`` for answers that were set before and are empty now.

    Use with two ``cdp_helpers.read_values`` snapshots, e.g. around changing a parent answer
    or returning to an earlier step.
    """
    out = {}
    for label, old in before.items():
        if str(old or "").strip() and not str(after.get(label) or "").strip():
            out[label] = old
    return out


# --------------------------------------------------------------------------- browser functions

VISIBLE_OPTIONS_JS = r"""
(sel) => [...document.querySelectorAll(sel)]
  .filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
  .map((e) => (e.innerText || e.textContent || '').trim())
"""


def page_status(page: Any) -> dict[str, Any]:
    """Probe the page before acting: URL, title, submitted, closed, CAPTCHA, visible errors.

    Reads the longest body text across frames (forms are often in an iframe), skipping
    CAPTCHA frames.
    """
    text, urls = "", []
    for f in page.frames:
        urls.append(f.url)
        if any(m in f.url.lower() for m in CAPTCHA_URL_MARKERS):
            continue
        try:
            t = f.inner_text("body", timeout=2000)
        except Exception:  # noqa: BLE001 - detached or cross-origin frames are skipped
            continue
        if len(t) > len(text):
            text = t
    status = classify_page(text, urls)
    status.update(url=page.url[:200], title=page.title()[:120])
    return status


def wait_until(scope: Any, predicate_js: str, timeout_ms: int = 12000, arg: Any = None) -> bool:
    """Wait until a JavaScript predicate is truthy. Returns False on timeout instead of raising."""
    try:
        scope.wait_for_function(predicate_js, arg=arg, timeout=timeout_ms)
        return True
    except Exception:  # noqa: BLE001 - Playwright raises its own TimeoutError type
        return False


def frame_with(page: Any, selector: str | None = None, url_contains: str | None = None) -> Any:
    """Return the first frame matching ``url_contains`` and containing ``selector``, or None."""
    if not selector and not url_contains:
        raise ValueError("give a selector, a URL fragment, or both")
    for f in page.frames:
        if url_contains and url_contains not in f.url:
            continue
        try:
            if selector and not f.query_selector(selector):
                continue
        except Exception:  # noqa: BLE001
            continue
        return f
    return None


def visible_option_texts(scope: Any, option_selector: str = "[role=option]") -> list[str]:
    """Texts of the visible options matching ``option_selector`` in a page or frame."""
    return scope.evaluate(VISIBLE_OPTIONS_JS, option_selector)


def _click_exact_option(scope: Any, wanted: str, option_selector: str, timeout_ms: int) -> str:
    try:
        scope.locator(option_selector).first.wait_for(state="visible", timeout=timeout_ms)
    except Exception:  # noqa: BLE001
        pass  # an empty list is reported by pick_exact_option below
    texts = visible_option_texts(scope, option_selector)
    index = pick_exact_option(texts, wanted)
    visible = scope.locator(f"{option_selector} >> visible=true")
    visible.nth(index).click()
    return texts[index]


def pick_custom_option(
    scope: Any,
    opener_selector: str,
    wanted: str,
    option_selector: str = "[role=option]",
    readback_selector: str | None = None,
    timeout_ms: int = 6000,
) -> str:
    """Open a custom dropdown, click the option whose full text equals ``wanted``, read back.

    The read-back element (``readback_selector``, default the opener) must then show exactly
    the chosen option's text. Returns that text. Raises OptionNotFound (after pressing
    Escape) when no option matches exactly, and ValueError when the read-back differs.
    """
    opener = scope.locator(opener_selector).first
    opener.click()
    try:
        chosen = _click_exact_option(scope, wanted, option_selector, timeout_ms)
    except (OptionNotFound, AmbiguousOption):
        opener.press("Escape")
        raise
    shown_el = scope.locator(readback_selector).first if readback_selector else opener
    shown = shown_el.inner_text().strip() or shown_el.get_attribute("value") or ""
    if normalize_option(chosen) != normalize_option(shown):
        raise ValueError(f"read-back mismatch: picked {chosen!r}, dropdown shows {shown!r}")
    return shown


def type_and_pick(
    scope: Any,
    input_selector: str,
    query: str,
    wanted: str,
    option_selector: str = "[role=option]",
    press_enter: bool = False,
    delay_ms: int = 60,
    timeout_ms: int = 6000,
) -> str:
    """Type ``query`` key by key into a search-then-select field and pick ``wanted`` exactly.

    Key-by-key typing fires the events that lazy-loaded lists listen for; a programmatic fill
    often does not. Set ``press_enter`` for fields that filter only on Enter (some Workday
    fields). Returns the option text that was clicked.
    """
    box = scope.locator(input_selector).first
    box.click()
    box.press("Control+A")
    box.press("Delete")
    box.press_sequentially(query, delay=delay_ms)
    if press_enter:
        box.press("Enter")
    return _click_exact_option(scope, wanted, option_selector, timeout_ms)


def icims_pick(frame: Any, field_id: str, text: str, delay_ms: int = 60) -> str:
    """Select ``text`` in an iCIMS ``icimsDropdown`` widget and return the displayed value.

    Opens the widget only if it is closed, types into its search box key by key, clicks the
    result whose ``title`` equals ``text`` and reads back the displayed selection.
    """
    sel = icims_selectors(field_id, text)
    anchor = frame.locator(sel["anchor"]).first
    anchor.scroll_into_view_if_needed()
    container_class = frame.locator(sel["container"]).first.get_attribute("class") or ""
    if "dropdown-invisible" in container_class or not container_class:
        anchor.click()
    search = frame.locator(sel["search"])
    if search.count() and search.first.is_visible():
        search.first.click()
        search.first.press("Control+A")
        search.first.press("Delete")
        search.first.press_sequentially(text, delay=delay_ms)
    option = frame.locator(sel["option"])
    if not option.count():
        raise OptionNotFound(f"iCIMS dropdown {field_id!r} has no option titled {text!r}")
    option.first.click()
    shown = frame.locator(sel["selected"]).first.inner_text().strip()
    if normalize_option(shown) != normalize_option(text):
        raise ValueError(f"read-back mismatch: wanted {text!r}, widget shows {shown!r}")
    return shown


def click_button(scope: Any, name: str, user_confirmed: bool = False) -> None:
    """Click the one visible button whose accessible name equals ``name`` exactly.

    Plain text such as a "Submit" step in a progress bar is never clicked. Submit-like names
    ("Submit", "Apply", "Finish") raise ConfirmationRequired unless ``user_confirmed`` is True,
    which the caller may set only after the user has said yes in the conversation.
    """
    if is_submit_like(name) and not user_confirmed:
        raise ConfirmationRequired(
            f"{name!r} looks like a submit button; ask the user before clicking it"
        )
    buttons = scope.get_by_role("button", name=name, exact=True)
    visible = [i for i in range(buttons.count()) if buttons.nth(i).is_visible()]
    if len(visible) != 1:
        raise LookupError(f"expected one visible button named {name!r}, found {len(visible)}")
    buttons.nth(visible[0]).click()


def wait_seconds_for(predicate: Any, timeout_s: float = 10.0, interval_s: float = 0.25) -> bool:
    """Poll a Python callable until it returns truthy (for checks that are not page JS)."""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval_s)
    return bool(predicate())
