#!/usr/bin/env python3
"""LASTxOS Browser Automation — control web browsers like a human.

Uses Playwright for full browser control: navigate, click, type, fill forms,
scrape data, take screenshots, and handle multi-tab workflows.
"""

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


def playwright_available():
    try:
        import playwright
        return True
    except ImportError:
        return False


def install_playwright():
    """Install Playwright and browser binaries."""
    print("Installing Playwright (this may take a few minutes)...")
    subprocess.run([sys.executable, "-m", "pip", "install", "--user", "playwright"],
                   capture_output=True, timeout=120)
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"],
                   capture_output=True, timeout=300)
    return playwright_available()


class BrowserAgent:
    """Control a web browser for automation tasks."""

    def __init__(self):
        self.page = None
        self.browser = None
        self.context = None

    def start(self, headless=False):
        if not playwright_available():
            if not install_playwright():
                raise RuntimeError("Playwright install failed")
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(headless=headless)
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 720})
        self.page = self.context.new_page()
        return True

    def goto(self, url):
        self.page.goto(url, wait_until="networkidle")
        return self.page.url

    def click(self, selector=None, text=None, x=None, y=None):
        if selector:
            self.page.click(selector)
        elif text:
            self.page.get_by_text(text).first.click()
        elif x is not None and y is not None:
            self.page.mouse.click(x, y)

    def type(self, text, selector=None):
        if selector:
            self.page.fill(selector, text)
        else:
            self.page.keyboard.type(text)

    def press(self, key):
        self.page.keyboard.press(key)

    def get_text(self, selector="body"):
        return self.page.inner_text(selector)

    def get_html(self):
        return self.page.content()

    def screenshot(self, path=None):
        path = path or str(Path.home() / "Pictures" / "lastxos-agent" / f"browser-{int(time.time())}.png")
        self.page.screenshot(path=path, full_page=True)
        return path

    def find(self, text):
        elements = self.page.get_by_text(text).all()
        results = []
        for el in elements[:5]:
            box = el.bounding_box()
            if box:
                results.append({"text": el.inner_text()[:100], "x": box["x"], "y": box["y"]})
        return results

    def form_fill(self, form_data):
        """Fill a form: {"field_selector": "value", ...}"""
        for selector, value in form_data.items():
            self.page.fill(selector, value)

    def wait_for(self, selector=None, text=None, timeout=10000):
        if selector:
            self.page.wait_for_selector(selector, timeout=timeout)
        elif text:
            self.page.get_by_text(text).wait_for(timeout=timeout)

    def multi_tab(self, urls):
        """Open multiple tabs and return their content."""
        results = {}
        for url in urls:
            new_page = self.context.new_page()
            new_page.goto(url, wait_until="networkidle")
            results[url] = new_page.inner_text("body")[:500]
            new_page.close()
        return results

    def scrape(self, url, selectors=None):
        """Scrape data from a URL."""
        self.goto(url)
        if selectors:
            return {s: self.page.inner_text(s)[:200] for s in selectors}
        return {"title": self.page.title(), "url": self.page.url, "text": self.get_text()[:2000]}

    def close(self):
        if self.browser:
            self.browser.close()
        if self._pw:
            self._pw.stop()


def web_task(task, url=None):
    """Execute a web task using the browser."""
    agent = BrowserAgent()
    try:
        agent.start(headless=False)
        if url:
            agent.goto(url)
        return agent
    except Exception as e:
        print(f"Browser error: {e}")
        return None


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="LASTxOS Browser Automation")
    ap.add_argument("action", nargs="?", default="test")
    ap.add_argument("--url", help="URL to navigate to")
    ap.add_argument("--text", help="Text to search for")
    ap.add_argument("--click", help="Text to click on")
    ap.add_argument("--type", help="Text to type")
    args = ap.parse_args()

    agent = BrowserAgent()
    if not agent.start(headless=False):
        print("Failed to start browser")
        sys.exit(1)

    if args.url:
        print(f"Navigating to: {args.url}")
        agent.goto(args.url)

    if args.click:
        print(f"Clicking: {args.click}")
        agent.click(text=args.click)

    if args.type:
        agent.type(args.type)

    if args.text:
        results = agent.find(args.text)
        for r in results:
            print(f"  Found: {r['text']} at ({r['x']},{r['y']})")

    if args.action == "screenshot":
        path = agent.screenshot()
        print(f"Screenshot: {path}")

    print(f"\nPage title: {agent.page.title()}")
    agent.close()
