"""
Helpers for running the responsive web app on BrowserStack real devices via
Playwright's CDP connection to BrowserStack's remote browsers.

Assumption: mobile testing targets the responsive web app (no native app
package was provided in the assignment) — see README "Key assumptions".
"""
import os
import yaml
from pathlib import Path
from playwright.sync_api import sync_playwright

CONFIG_PATH = Path(__file__).parent.parent.parent / "config" / "browserstack.yml"


def _bstack_credentials():
    user = os.environ["BROWSERSTACK_USERNAME"]
    key = os.environ["BROWSERSTACK_ACCESS_KEY"]
    return user, key


def load_mobile_devices():
    with open(CONFIG_PATH) as f:
        cfg = yaml.safe_load(f)
    return cfg["mobile_real_devices"]


def connect_mobile_browser(playwright, device: dict, build_name: str):
    """Returns a Playwright Browser connected to a BrowserStack real device."""
    user, key = _bstack_credentials()
    caps = {
        "browser": device["browser"],
        "device": device["device"],
        "os_version": device["os_version"],
        "project": "WorkFlowPro-QA",
        "build": build_name,
        "name": f"{device['device']} - {device['browser']}",
    }
    cdp_url = (
        f"wss://cdp.browserstack.com/playwright?"
        f"caps={_encode_caps(caps)}&username={user}&key={key}"
    )
    return playwright.chromium.connect(cdp_url)


def _encode_caps(caps: dict) -> str:
    import json
    import urllib.parse
    return urllib.parse.quote(json.dumps(caps))
