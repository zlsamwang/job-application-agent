"""Attach to the debug Chrome over CDP with Playwright and fill forms with read-back.

Start the browser first with ``tools/browser/start-chrome.ps1`` (or the equivalent command in
``tools/browser/README.md``). Then, for example::

    from cdp_helpers import attach, list_fields, fill_by_label, format_fields

    with attach(url_part="careers") as page:
        print(format_fields(list_fields(page)))
        fill_by_label(page, "First Name", "Alex")

Design rules:

- The helpers never click a submit button and never solve CAPTCHAs.
- Every write is read back; a mismatch raises instead of passing silently.
- Labels are matched exactly (after whitespace and "required" markers are normalized).
  "Name" never matches "Last Name"; an ambiguous label raises.
- Passwords are never stored in files. ``password_from_env`` reads one from an environment
  variable at runtime, and password values are masked in every listing and error message.
- ``attach`` leaves your browser window open when it exits.

The functions above the "Browser functions" line are pure and are unit tested without a
browser. Playwright is imported only when a browser function needs it.
"""

from __future__ import annotations

import os
import re
import socket
from collections.abc import Iterable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

DEFAULT_PORT = 9222
DEFAULT_HOST = "127.0.0.1"
PASSWORD_ENV_VAR = "JOB_AGENT_PASSWORD"
MASK = "***"
INDEX_ATTR = "data-jaa-idx"

_REQUIRED_MARKERS = re.compile(r"\(\s*(required|optional)\s*\)", re.IGNORECASE)
_TRAILING_PUNCT = re.compile(r"[\s*:：]+$")
_LEADING_PUNCT = re.compile(r"^[\s*]+")
_UNSAFE_FILE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


class FieldNotFound(LookupError):
    """No visible field has the requested label."""


class AmbiguousField(LookupError):
    """More than one visible field has the requested label."""


class ReadBackMismatch(ValueError):
    """A value read back from the page differs from the value that was written."""


class MissingCredential(RuntimeError):
    """The environment variable that should hold a credential is not set."""


# --------------------------------------------------------------------------- pure functions


def cdp_url(port: int = DEFAULT_PORT, host: str = DEFAULT_HOST) -> str:
    """Return the CDP endpoint URL for a local debug Chrome."""
    if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
        raise ValueError(f"invalid port: {port!r}")
    if host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("the debug port must stay on this machine (127.0.0.1, localhost or ::1)")
    shown = f"[{host}]" if ":" in host else host
    return f"http://{shown}:{port}"


def is_port_open(port: int = DEFAULT_PORT, host: str = DEFAULT_HOST, timeout: float = 0.5) -> bool:
    """True if something accepts TCP connections on host:port."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def normalize_label(text: str | None) -> str:
    """Normalize a field label for exact comparison.

    Collapses whitespace, drops "(required)"/"(optional)" and leading or trailing ``*`` and
    ``:`` markers, and casefolds. "  First Name * " and "first name:" both become "first name".
    """
    if not text:
        return ""
    s = _REQUIRED_MARKERS.sub(" ", str(text))
    s = " ".join(s.split())
    s = _TRAILING_PUNCT.sub("", s)
    s = _LEADING_PUNCT.sub("", s)
    return s.strip().casefold()


def label_says_required(text: str | None) -> bool:
    """True if a label marks its field as required with ``*`` or "(required)".

    Many applicant tracking systems mark required fields only in the label text.
    """
    if not text:
        return False
    s = str(text).strip()
    return "*" in s or re.search(r"\(\s*required\s*\)", s, re.IGNORECASE) is not None


def is_secret_field(field: Mapping[str, Any]) -> bool:
    """True for password inputs, whose values must never be shown."""
    return str(field.get("type", "")).lower() == "password"


def mask_field(field: Mapping[str, Any]) -> dict[str, Any]:
    """Return a copy of a field description with a password value replaced by ``***``."""
    out = dict(field)
    if is_secret_field(out) and out.get("value"):
        out["value"] = MASK
    return out


def match_label(fields: Iterable[Mapping[str, Any]], label: str) -> Mapping[str, Any]:
    """Return the single field whose normalized label equals the normalized ``label``.

    Raises FieldNotFound if none match and AmbiguousField if several do. Matching is exact,
    so "Name" does not match "Last Name" and "Male" does not match "Female".
    """
    want = normalize_label(label)
    if not want:
        raise ValueError("label must not be empty")
    fields = list(fields)
    hits = [f for f in fields if normalize_label(f.get("label")) == want]
    if not hits:
        seen = sorted({str(f.get("label", "")) for f in fields if f.get("label")})[:20]
        raise FieldNotFound(f"no visible field labelled {label!r}; labels on page: {seen}")
    if len(hits) > 1:
        raise AmbiguousField(
            f"{len(hits)} visible fields are labelled {label!r}; narrow the scope "
            "(for example a section or iframe) or use the field index"
        )
    return hits[0]


def readback_mismatches(
    expected: Mapping[str, str], actual: Mapping[str, str | None], secret: Iterable[str] = ()
) -> dict[str, tuple[str, str]]:
    """Compare written values with values read back.

    Returns ``{key: (expected, actual)}`` for every difference, with values of keys in
    ``secret`` masked. Surrounding whitespace is ignored; everything else must match exactly.
    """
    secret = set(secret)
    out: dict[str, tuple[str, str]] = {}
    for key, want in expected.items():
        got = actual.get(key)
        if got is None or str(got).strip() != str(want).strip():
            if key in secret:
                out[key] = (MASK, "<different>" if got else "<empty>")
            else:
                out[key] = (str(want), "<missing>" if got is None else str(got))
    return out


def format_fields(fields: Iterable[Mapping[str, Any]], max_value: int = 40) -> str:
    """Render field descriptions as a compact plain-text table (passwords masked)."""
    rows = []
    for f in fields:
        f = mask_field(f)
        value = str(f.get("value") or "")
        if len(value) > max_value:
            value = value[: max_value - 3] + "..."
        flags = "required" if f.get("required") else ""
        rows.append(
            (str(f.get("index", "")), str(f.get("tag", "")).lower(), str(f.get("type", "")),
             str(f.get("label", "")), value, flags)
        )
    header = ("#", "tag", "type", "label", "value", "")
    widths = [max(len(r[i]) for r in [header, *rows]) for i in range(len(header))]
    lines = ["  ".join(c.ljust(w) for c, w in zip(r, widths, strict=True)).rstrip()
             for r in [header, *rows]]
    return "\n".join(lines)


def password_from_env(var: str = PASSWORD_ENV_VAR, env: Mapping[str, str] | None = None) -> str:
    """Read a password from an environment variable at runtime.

    Never hard-code a password or write it to a file. Raises MissingCredential (whose message
    names only the variable) when it is unset or empty.
    """
    env = os.environ if env is None else env
    value = env.get(var, "")
    if not value:
        raise MissingCredential(
            f"environment variable {var} is not set; set it in this shell session only, "
            "or sign in yourself in the browser window"
        )
    return value


def screenshot_path(name: str, directory: str | os.PathLike[str] = "screenshots") -> Path:
    """Return a safe ``.png`` path inside ``directory`` (git-ignored by default).

    The name is reduced to letters, digits, dot, dash and underscore, so it can never escape
    the directory. Forward and back slashes both count as path separators on every platform,
    so the result is the same on Windows, macOS and Linux.
    """
    base = str(name).replace("\\", "/").rsplit("/", 1)[-1]
    stem = _UNSAFE_FILE_CHARS.sub("_", Path(base).stem).strip("._") or "page"
    return Path(directory) / f"{stem[:80]}.png"


# --------------------------------------------------------------------------- browser functions

# Lists visible form controls in one round-trip and tags each with an index attribute so it
# can be located again. Password values never leave the page.
FIELDS_JS = r"""
(attr) => {
  const skip = new Set(['hidden', 'submit', 'button', 'reset', 'image']);
  const visible = (e) => {
    const r = e.getBoundingClientRect();
    const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
  };
  const text = (e) => (e ? (e.innerText || e.textContent || '').trim() : '');
  const labelOf = (e) => {
    if (e.id) {
      const l = document.querySelector('label[for="' + CSS.escape(e.id) + '"]');
      if (l && text(l)) return text(l);
    }
    const wrap = e.closest('label');
    if (wrap && text(wrap)) return text(wrap);
    const by = e.getAttribute('aria-labelledby');
    if (by) {
      const t = by.split(/\s+/).map((i) => text(document.getElementById(i))).join(' ').trim();
      if (t) return t;
    }
    return e.getAttribute('aria-label') || e.getAttribute('placeholder') || e.name || '';
  };
  const out = [];
  document.querySelectorAll('input, select, textarea').forEach((e) => {
    const type = (e.type || '').toLowerCase();
    if (skip.has(type) || !visible(e)) return;
    const index = out.length;
    e.setAttribute(attr, String(index));
    let value;
    if (type === 'password') value = e.value ? '***' : '';
    else if (type === 'checkbox' || type === 'radio') value = e.checked ? 'checked' : '';
    else if (e.tagName === 'SELECT') {
      value = e.selectedIndex >= 0 ? text(e.options[e.selectedIndex]) : '';
    }
    else value = e.value || '';
    out.push({
      index, tag: e.tagName, type, id: e.id || '', name: e.name || '',
      label: labelOf(e), value,
      required: !!(e.required || e.getAttribute('aria-required') === 'true'),
    });
  });
  return out;
}
"""


@contextmanager
def attach(
    url_part: str = "", port: int = DEFAULT_PORT, new_tab: bool = False, timeout_ms: int = 15000
) -> Iterator[Any]:
    """Attach to the running debug Chrome and yield a Playwright ``Page``.

    Picks the most recent tab whose URL contains ``url_part`` (or opens a new tab). The
    browser window stays open afterwards; only the Playwright connection is closed.
    """
    if not is_port_open(port):
        raise RuntimeError(
            f"no debug Chrome on port {port}; start it with tools/browser/start-chrome.ps1"
        )
    from playwright.sync_api import sync_playwright

    pw = sync_playwright().start()
    try:
        browser = pw.chromium.connect_over_cdp(cdp_url(port))
        ctx = browser.contexts[0] if browser.contexts else browser.new_context()
        if new_tab or not ctx.pages:
            page = ctx.new_page()
        else:
            pages = [p for p in ctx.pages if url_part in p.url] or ctx.pages
            page = pages[-1]
        page.set_default_timeout(timeout_ms)
        yield page
    finally:
        pw.stop()  # disconnects; the user's Chrome window keeps running


def open_page(page: Any, url: str) -> Any:
    """Navigate to ``url`` and wait for the DOM (not for network idle, which may never come)."""
    page.goto(url, wait_until="domcontentloaded")
    return page


def list_fields(scope: Any) -> list[dict[str, Any]]:
    """Return every visible form control in a page or frame with its label and current value.

    ``required`` is true when the control is marked required in HTML or ARIA, or when its
    label says so with ``*`` or "(required)".
    """
    fields = []
    for f in scope.evaluate(FIELDS_JS, INDEX_ATTR):
        f = mask_field(f)
        f["required"] = bool(f.get("required")) or label_says_required(f.get("label"))
        fields.append(f)
    return fields


def field_locator(scope: Any, field: Mapping[str, Any]) -> Any:
    """Locate a field returned by ``list_fields`` (valid until the page re-renders)."""
    return scope.locator(f'[{INDEX_ATTR}="{int(field["index"])}"]')


def read_value(scope: Any, field: Mapping[str, Any]) -> str:
    """Read the current value of one field (the selected option's text for a select)."""
    loc = field_locator(scope, field)
    tag = str(field.get("tag", "")).upper()
    ftype = str(field.get("type", "")).lower()
    if tag == "SELECT":
        return loc.evaluate(
            "e => e.selectedIndex >= 0 ? e.options[e.selectedIndex].text.trim() : ''"
        )
    if ftype in ("checkbox", "radio"):
        return "checked" if loc.is_checked() else ""
    return loc.input_value()


def fill_by_label(scope: Any, label: str, value: str) -> str:
    """Fill the one visible field labelled ``label`` and verify by reading it back.

    Text inputs and textareas are filled; native selects pick the option whose text equals
    ``value`` exactly. Raises FieldNotFound, AmbiguousField or ReadBackMismatch. Returns the
    value read back (masked for passwords). Checkboxes, radios and custom dropdowns are left
    to the ATS-specific helpers.
    """
    field = match_label(list_fields(scope), label)
    loc = field_locator(scope, field)
    tag = str(field.get("tag", "")).upper()
    ftype = str(field.get("type", "")).lower()
    if ftype in ("checkbox", "radio", "file"):
        raise ValueError(f"{label!r} is a {ftype} input; handle it explicitly")
    if tag == "SELECT":
        loc.select_option(label=value)
    else:
        loc.fill(value)
    got = read_value(scope, field)
    secret = [label] if is_secret_field(field) else []
    bad = readback_mismatches({label: value}, {label: got}, secret=secret)
    if bad:
        raise ReadBackMismatch(f"read-back mismatch: {bad}")
    return MASK if secret else got


def fill_many_by_label(scope: Any, values: Mapping[str, str]) -> dict[str, str]:
    """Fill several fields by label; stops at the first error. Returns values read back."""
    return {label: fill_by_label(scope, label, value) for label, value in values.items()}


def read_values(scope: Any) -> dict[str, str]:
    """Return ``{label: value}`` for every visible labelled field (passwords masked)."""
    return {f["label"]: f["value"] for f in list_fields(scope) if f.get("label")}


def screenshot(page: Any, name: str, directory: str | os.PathLike[str] = "screenshots") -> Path:
    """Save a full-page screenshot to a git-ignored folder and return its path.

    Screenshots can show personal data; keep them local and delete them when done.
    """
    path = screenshot_path(name, directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(path), full_page=True)
    return path
