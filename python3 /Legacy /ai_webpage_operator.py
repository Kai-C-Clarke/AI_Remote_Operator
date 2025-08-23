import time
import re
import webbrowser
import logging
import pyautogui
import subprocess
import os
from datetime import datetime

INBOX = 'inbox.txt'
PROCESSED = set()

# --- Logging setup ---
logging.basicConfig(
    filename='actions.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s'
)

def log_action(message):
    logging.info(message)
    print(message)

def go_to_desktop_sequential(target_desktop, total_desktops=3):
    """
    Resets to desktop0, then moves right to the target desktop.
    """
    print(f"Resetting to desktop0...")
    for _ in range(total_desktops + 1):
        subprocess.run([
            "osascript", "-e",
            '''tell application "System Events"
                    key code 123 using control down
               end tell'''
        ])
        time.sleep(0.4)
    print(f"Moving right to desktop{target_desktop}...")
    for _ in range(target_desktop):
        subprocess.run([
            "osascript", "-e",
            '''tell application "System Events"
                    key code 124 using control down
               end tell'''
        ])
        time.sleep(0.4)
    print(f"✅ Now on desktop{target_desktop}.")

def handle_open_tab(url):
    try:
        # Go to desktop2 (your browser workbench)
        go_to_desktop_sequential(target_desktop=2, total_desktops=3)
        webbrowser.open_new_tab(url)
        log_action(f"Opened tab: {url} on desktop2")
        time.sleep(3)  # Let page load
        # Screenshot full screen (can crop for browser region if desired)
        filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        screenshot = pyautogui.screenshot()
        screenshot.save(filename)
        log_action(f"Saved screenshot as {filename}")
        # Return to desktop1 (your AI UI)
        go_to_desktop_sequential(target_desktop=1, total_desktops=3)
        # Copy to clipboard (Mac only, optional)
        try:
            subprocess.run(['osascript', '-e', f'set the clipboard to (read (POSIX file "{os.path.abspath(filename)}") as JPEG picture)'], check=True)
            log_action(f"Copied {filename} to clipboard.")
        except Exception as e:
            log_action(f"Failed to copy screenshot to clipboard: {e}")
    except Exception as e:
        log_action(f"Failed to open tab or screenshot: {e}")

def parse_and_execute(line):
    open_tab_pattern = re.match(r"/open tab (https?://\S+)", line, re.I)
    if open_tab_pattern:
        handle_open_tab(open_tab_pattern.group(1))
        return

    log_action(f"Unrecognized command: {line.strip()}")

def watch_inbox():
    log_action("AI Webpage Operator started. Watching inbox.txt for new commands...")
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
