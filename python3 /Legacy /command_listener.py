import time
import re
import webbrowser
import logging
import pyautogui
from datetime import datetime
import pytesseract
from PIL import Image
import glob

# --- Setup logging ---
logging.basicConfig(
    filename='actions.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s'
)

INBOX = 'inbox.txt'
LOG   = 'actions.log'
PROCESSED = set()  # Remember processed lines to avoid repeats

def log_action(message):
    logging.info(message)
    print(message)

def handle_open_tab(url):
    try:
        webbrowser.open_new_tab(url)
        log_action(f"Opened tab: {url}")
    except Exception as e:
        log_action(f"Failed to open tab {url}: {e}")

def handle_screenshot():
    try:
        filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        screenshot = pyautogui.screenshot()
        screenshot.save(filename)
        log_action(f"Saved screenshot as {filename}")
    except Exception as e:
        log_action(f"Failed to take screenshot: {e}")

def handle_ocr():
    # Find the most recent screenshot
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
    # /open tab [url]
    open_tab_pattern = re.match(r"/open tab (https?://\S+)", line, re.I)
    if open_tab_pattern:
        handle_open_tab(open_tab_pattern.group(1))
        return

    # /screenshot
    if line.strip().lower() == "/screenshot":
        handle_screenshot()
        return

    # /ocr
    if line.strip().lower().startswith("/ocr"):
        handle_ocr()
        return

    log_action(f"Unrecognized command: {line.strip()}")

def watch_inbox():
    log_action("Command Listener started. Watching inbox.txt for new commands...")
    last_position = 0

    while True:
        try:
            with open(INBOX, 'r') as f:
                lines = f.readlines()
        except FileNotFoundError:
            with open(INBOX, 'w') as f:
                pass  # Create the file if it doesn't exist yet
            lines = []

        # Only process lines not already done
        for i, line in enumerate(lines):
            if i not in PROCESSED and line.strip():
                parse_and_execute(line)
                PROCESSED.add(i)

        time.sleep(2)

if __name__ == '__main__':
    watch_inbox()
