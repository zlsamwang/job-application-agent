"""Shared test setup.

Makes `tools/` and `tools/browser/` importable, exposes the fixture folder, and provides a
headless Chrome with a throwaway profile for the browser tests (skipped when Playwright or
Chrome is missing).
"""

import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "browser"))

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture
def fixtures() -> Path:
    return FIXTURES


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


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
    """Start a headless Chrome on a free debug port with a throwaway profile; yield the port."""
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
        while time.time() < deadline and not _port_open(port):
            time.sleep(0.2)
        if not _port_open(port):
            pytest.skip("headless Chrome did not open its debug port")
        yield port
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
