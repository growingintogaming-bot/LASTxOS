#!/usr/bin/env python3
"""LASTxOS Vision — screen understanding for the agent.

Provides OCR, UI element detection, and visual reasoning so the agent
can see what's on screen and decide what to do next.
"""

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCREENSHOT_DIR = Path.home() / "Pictures" / "lastxos-agent"


def take_screenshot(path=None):
    """Capture the screen and return the file path."""
    path = path or str(SCREENSHOT_DIR / f"vision-{int(time.time())}.png")
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    for tool, args in [
        ("scrot", ["-o", path]),
        ("import", ["-window", "root", path]),
        ("xfce4-screenshooter", ["-f", "-s", path]),
        ("gnome-screenshot", ["-f", path]),
    ]:
        if shutil.which(tool):
            r = subprocess.run([tool] + args, capture_output=True, timeout=10)
            if r.returncode == 0 and Path(path).exists():
                return path
    return None


def extract_text_ocr(image_path):
    """Extract text from a screenshot using OCR."""
    if not shutil.which("tesseract"):
        return ""
    try:
        r = subprocess.run(
            ["tesseract", image_path, "stdout", "--psm", "6"],
            capture_output=True, text=True, timeout=30,
        )
        return r.stdout.strip()
    except Exception:
        return ""


def find_text_on_screen(search_text):
    """Find where specific text appears on screen. Returns coordinates."""
    screenshot = take_screenshot()
    if not screenshot:
        return None

    # Use OCR with bounding boxes
    if shutil.which("tesseract"):
        try:
            r = subprocess.run(
                ["tesseract", screenshot, "stdout", "--psm", "6", "tsv"],
                capture_output=True, text=True, timeout=30,
            )
            for line in r.stdout.splitlines():
                parts = line.split("\t")
                if len(parts) >= 12:
                    text = parts[11].strip()
                    if search_text.lower() in text.lower():
                        x = int(parts[6]) + int(parts[8]) // 2
                        y = int(parts[7]) + int(parts[9]) // 2
                        return {"x": x, "y": y, "text": text}
        except Exception:
            pass

    return None


def analyze_screen_with_vision_model(image_path=None):
    """Use local vision LLM (llava) to understand what's on screen."""
    screenshot = image_path or take_screenshot()
    if not screenshot:
        return None

    # Try Ollama vision model
    try:
        import urllib.request

        with open(screenshot, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()

        payload = {
            "model": "llava:7b",
            "prompt": "Describe what is on this screen in detail. What apps are open? What is visible? What buttons or menus can be clicked? Be specific about locations.",
            "images": [img_b64],
            "stream": False,
        }

        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode())
        return result.get("response", "")
    except Exception:
        return None


def get_screen_resolution():
    """Get current screen resolution."""
    for tool in ["xrandr", "xdpyinfo"]:
        if shutil.which(tool):
            try:
                if tool == "xrandr":
                    r = subprocess.run(["xrandr"], capture_output=True, text=True, timeout=5)
                    m = re.search(r'current (\d+) x (\d+)', r.stdout)
                    if m:
                        return int(m.group(1)), int(m.group(2))
                else:
                    r = subprocess.run(["xdpyinfo"], capture_output=True, text=True, timeout=5)
                    m = re.search(r'dimensions:\s+(\d+)x(\d+)', r.stdout)
                    if m:
                        return int(m.group(1)), int(m.group(2))
            except Exception:
                pass
    return 1920, 1080


def find_color_region(rgb_target, tolerance=30):
    """Find regions of a specific color on screen. Useful for finding UI elements."""
    screenshot = take_screenshot()
    if not screenshot or not shutil.which("python3"):
        return []

    try:
        from PIL import Image
        img = Image.open(screenshot)
        pixels = img.load()
        width, height = img.size
        regions = []
        for y in range(0, height, 10):
            for x in range(0, width, 10):
                r, g, b = pixels[x, y][:3]
                if (abs(r - rgb_target[0]) < tolerance and
                    abs(g - rgb_target[1]) < tolerance and
                    abs(b - rgb_target[2]) < tolerance):
                    regions.append({"x": x, "y": y})
        return regions
    except Exception:
        return []


def get_active_window():
    """Get the title and position of the active window."""
    for tool in ["xdotool", "xprop"]:
        if shutil.which(tool):
            try:
                if tool == "xdotool":
                    r = subprocess.run(
                        ["xdotool", "getactivewindow", "getwindowname"],
                        capture_output=True, text=True, timeout=5,
                    )
                    title = r.stdout.strip()
                    r2 = subprocess.run(
                        ["xdotool", "getactivewindow", "getwindowgeometry"],
                        capture_output=True, text=True, timeout=5,
                    )
                    m = re.search(r'Position:\s+(\d+),(\d+)', r2.stdout)
                    pos = {"x": int(m.group(1)), "y": int(m.group(2))} if m else {}
                    m2 = re.search(r'Geometry:\s+(\d+)x(\d+)', r2.stdout)
                    size = {"w": int(m2.group(1)), "h": int(m2.group(2))} if m2 else {}
                    return {"title": title, "position": pos, "size": size}
            except Exception:
                pass
    return {}


def list_windows():
    """List all visible windows."""
    if not shutil.which("xdotool"):
        return []
    try:
        r = subprocess.run(
            ["xdotool", "search", "--onlyvisible", "--name", ""],
            capture_output=True, text=True, timeout=5,
        )
        windows = []
        for wid in r.stdout.strip().split():
            try:
                wr = subprocess.run(
                    ["xdotool", "getwindowname", wid],
                    capture_output=True, text=True, timeout=3,
                )
                title = wr.stdout.strip()
                if title:
                    windows.append({"id": wid, "title": title})
            except Exception:
                pass
        return windows
    except Exception:
        return []


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "screenshot":
        p = take_screenshot()
        print(f"Screenshot: {p}")
    elif len(sys.argv) > 1 and sys.argv[1] == "ocr":
        p = take_screenshot()
        text = extract_text_ocr(p)
        print(text)
    elif len(sys.argv) > 1 and sys.argv[1] == "analyze":
        p = take_screenshot()
        result = analyze_screen_with_vision_model(p)
        print(result or "Vision model not available")
    elif len(sys.argv) > 1 and sys.argv[1] == "find":
        text = " ".join(sys.argv[2:])
        result = find_text_on_screen(text)
        print(json.dumps(result, indent=2) if result else "Not found")
    elif len(sys.argv) > 1 and sys.argv[1] == "windows":
        for w in list_windows():
            print(f"  [{w['id']}] {w['title']}")
    else:
        print("Usage: lastxos-vision {screenshot|ocr|analyze|find <text>|windows}")
