#!/usr/bin/env python3
"""LASTxOS Visual Compare — detect changes between screenshots and find UI elements.

Uses image comparison to understand what changed on screen and locate
buttons, menus, dialogs, and other UI elements visually.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

SCREENSHOT_DIR = Path.home() / "Pictures" / "lastxos-agent"


def take_screenshot(path=None):
    path = path or str(SCREENSHOT_DIR / f"compare-{int(time.time())}.png")
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    for tool, args in [("scrot", ["-o", path]), ("import", ["-window", "root", path])]:
        if shutil.which(tool):
            r = subprocess.run([tool] + args, capture_output=True, timeout=10)
            if r.returncode == 0 and Path(path).exists():
                return path
    return None


def compare_screenshots(img1_path, img2_path):
    """Compare two screenshots and describe differences."""
    try:
        from PIL import Image, ImageChops
        img1 = Image.open(img1_path).convert("RGB")
        img2 = Image.open(img2_path).convert("RGB")

        if img1.size != img2.size:
            img2 = img2.resize(img1.size)

        diff = ImageChops.difference(img1, img2)
        bbox = diff.getbbox()

        if bbox is None:
            return {"identical": True, "diff_percent": 0.0}

        # Calculate diff percentage
        diff_gray = diff.convert("L")
        diff_pixels = sum(1 for p in diff_gray.getdata() if p > 30)
        total_pixels = img1.size[0] * img1.size[1]
        diff_percent = (diff_pixels / total_pixels) * 100

        return {
            "identical": False,
            "diff_percent": round(diff_percent, 2),
            "changed_area": {"x": bbox[0], "y": bbox[1], "w": bbox[2]-bbox[0], "h": bbox[3]-bbox[1]},
            "center": {"x": (bbox[0]+bbox[2])//2, "y": (bbox[1]+bbox[3])//2},
        }
    except ImportError:
        return {"error": "Pillow not installed. Run: pip3 install Pillow"}


def find_ui_elements(screenshot_path=None):
    """Detect UI elements on screen (buttons, dialogs, menus)."""
    screenshot_path = screenshot_path or take_screenshot()
    if not screenshot_path:
        return []

    elements = []
    try:
        from PIL import Image
        img = Image.open(screenshot_path)
        pixels = img.load()
        width, height = img.size

        # Find common UI colors (buttons, dialogs)
        ui_colors = {
            "blue_button": (50, 100, 200),
            "green_button": (50, 180, 80),
            "red_button": (200, 50, 50),
            "gray_button": (180, 180, 180),
            "dark_bg": (30, 30, 30),
            "white_bg": (255, 255, 255),
            "dialog_bg": (240, 240, 240),
        }

        for name, color in ui_colors.items():
            regions = []
            for y in range(0, height, 20):
                for x in range(0, width, 20):
                    r, g, b = pixels[x, y][:3]
                    if (abs(r - color[0]) < 40 and abs(g - color[1]) < 40 and abs(b - color[2]) < 40):
                        regions.append({"x": x, "y": y})
            if regions:
                # Cluster nearby points
                center_x = sum(r["x"] for r in regions) // len(regions)
                center_y = sum(r["y"] for r in regions) // len(regions)
                elements.append({
                    "type": name,
                    "center": {"x": center_x, "y": center_y},
                    "points": len(regions),
                })

        return elements
    except Exception:
        return []


def wait_for_change(timeout=30):
    """Wait for the screen to change (useful for detecting loading completion)."""
    before = take_screenshot()
    if not before:
        return False

    start = time.time()
    while time.time() - start < timeout:
        time.sleep(1)
        after = take_screenshot()
        if after:
            diff = compare_screenshots(before, after)
            if diff.get("diff_percent", 0) > 5:
                return True
    return False


def find_button_by_color(screenshot_path=None, color_type="blue_button"):
    """Find clickable buttons by color."""
    elements = find_ui_elements(screenshot_path)
    for el in elements:
        if color_type in el["type"]:
            return el["center"]
    return None


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "compare":
        img1 = sys.argv[2] if len(sys.argv) > 2 else take_screenshot()
        time.sleep(2)
        img2 = sys.argv[3] if len(sys.argv) > 3 else take_screenshot()
        result = compare_screenshots(img1, img2)
        print(json.dumps(result, indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "elements":
        result = find_ui_elements()
        print(json.dumps(result, indent=2))
    elif len(sys.argv) > 1 and sys.argv[1] == "wait":
        changed = wait_for_change()
        print(f"Screen changed: {changed}")
    else:
        print("Usage: lastxos-visual {compare|elements|wait}")
