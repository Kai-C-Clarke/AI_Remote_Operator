import time
import re
import webbrowser
import logging
import pyautogui
import subprocess
import os
from datetime import datetime
from PIL import Image
import pytesseract
import glob

# --- Logging setup ---
logging.basicConfig(
    filename='actions.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s'
)

INBOX = 'inbox.txt'
PROCESSED = set()

def log_action(message):
    logging.info(message)
    print(message)

def switch_to_desktop(desktop_num):
    keycode_map = {1: 18, 2: 19, 3: 20, 4: 21}
    keycode = keycode_map.get(desktop_num)
    if keycode is None:
        log_action("Unsupported desktop_num for switch!")
        return
    try:
        subprocess.run([
            "osascript", "-e",
            f'''tell application "System Events"
                key code {keycode} using control down
            end tell'''
        ], check=True)
        time.sleep(1.2)
        log_action(f"Switched to desktop {desktop_num}")
    except Exception as e:
        log_action(f"❌ Desktop switch failed: {e}")

def handle_open_tab(url):
    try:
        switch_to_desktop(2)
        webbrowser.open_new_tab(url)
        log_action(f"Opened tab: {url} on desktop2")
        time.sleep(3)  # Wait for page to load
        # Take screenshot of full screen (or crop for region if you want)
        filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        screenshot = pyautogui.screenshot()
        screenshot.save(filename)
        log_action(f"Saved screenshot as {filename}")
        # Switch back to desktop1
        switch_to_desktop(1)
        # (Optional) Copy to clipboard (Mac only)
        try:
            subprocess.run(['osascript', '-e', f'set the clipboard to (read (POSIX file "{os.path.abspath(filename)}") as JPEG picture)'], check=True)
            log_action(f"Copied {filename} to clipboard.")
        except Exception as e:
            log_action(f"Failed to copy screenshot to clipboard: {e}")
    except Exception as e:
        log_action(f"Failed to open tab or screenshot: {e}")

def handle_ocr():
    screenshots = sorted(glob.glob("screenshot_*.png"))
    if not screenshots:
        log_action("No screenshots found for OCR.")
        return
    latest = screenshots[-1]
    try:
        text = pytesseract.image_to_string(Image.open(latest))
        log_action(f"OCR result from {latest}:\n{text.strip()}")
    except Exception as e:
        log_action(f"Failed OCR on {latest}: {e}")

def parse_and_execute(line):
    open_tab_pattern = re.match(r"/open tab (https?://\S+)", line, re.I)
    if open_tab_pattern:
        handle_open_tab(open_tab_pattern.group(1))
        return

    if line.strip().lower() == "/ocr":
        handle_ocr()
        return

    log_action(f"Unrecognized command: {line.strip()}")

def watch_inbox():
    log_action("AI Remote Operator started. Watching inbox.txt for new commands...")
    last_position = 0
    while True:
        try:
            with open(INBOX, 'r') as f:
                lines = f.readlines()
        except FileNotFoundError:
            with open(INBOX, 'w') as f:
                pass
            lines = []
        for i, line in enumerate(lines):
            if i not in PROCESSED and line.strip():
                parse_and_execute(line)
                PROCESSED.add(i)
        time.sleep(2)

if __name__ == '__main__':
    watch_inbox()
