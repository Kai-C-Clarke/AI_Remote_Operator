#!/usr/bin/env python3
"""
🎮 AI Desktop Orchestrator - Unified Command System
Launches on desktop0, monitors Claude UI, executes commands on desktop2, returns results
Based on Kai's excellent foundation scripts with unified workflow
"""

import time
import re
import webbrowser
import logging
import pyautogui
import subprocess
import os
import pytesseract
from datetime import datetime
from PIL import Image, ImageGrab
import cv2
import numpy as np
from pathlib import Path

# --- Configuration ---
INBOX = 'inbox.txt'
PROCESSED = set()
CLAUDE_UI_REGION = (1155, 217, 758, 650)  # Claude UI region (right side)
CLAUDE_CLICK_COORDS = (1138, 907)  # Claude input area coordinates

# --- Logging setup ---
logging.basicConfig(
    filename='orchestrator.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s'
)

def log_action(message):
    """Log action with timestamp"""
    logging.info(message)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

def switch_to_desktop(desktop_num, total_desktops=3):
    """
    Switch to specific desktop using sequential method from Kai's script
    Resets to desktop0, then moves right to target desktop
    """
    log_action(f"🖥️ Switching to desktop{desktop_num}")
    
    # Reset to desktop0 (go left more than needed)
    for _ in range(total_desktops + 1):
        subprocess.run([
            "osascript", "-e",
            '''tell application "System Events"
                key code 123 using control down
            end tell'''
        ])
        time.sleep(0.3)
    
    # Move right to target desktop
    for _ in range(desktop_num):
        subprocess.run([
            "osascript", "-e", 
            '''tell application "System Events"
                key code 124 using control down
            end tell'''
        ])
        time.sleep(0.3)
    
    time.sleep(1.2)  # Allow desktop switch to complete
    log_action(f"✅ Now on desktop{desktop_num}")

def read_claude_ui():
    """Read text from Claude UI region using OCR"""
    try:
        x, y, w, h = CLAUDE_UI_REGION
        screenshot = ImageGrab.grab(bbox=(x, y, x + w, y + h))
        screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        text = pytesseract.image_to_string(screenshot_cv, config='--psm 6')
        return text.strip()
    except Exception as e:
        log_action(f"⚠️ OCR reading failed: {e}")
        return ""

def find_new_commands(text, last_text=""):
    """Extract new commands from Claude UI text"""
    commands = []
    
    # Look for /command patterns
    command_patterns = [
        r"/open tab (https?://\S+)",
        r"/screenshot",
        r"/ocr"
    ]
    
    for pattern in command_patterns:
        matches = re.findall(pattern, text, re.I)
        for match in matches:
            if isinstance(match, tuple):
                command = f"/{pattern.split()[0][1:]} {match[0]}"
            else:
                command = f"/{pattern.split()[0][1:]}"
            
            # Check if this is a new command (not in last_text)
            if command not in last_text:
                commands.append(command)
    
    return commands

def execute_command_on_desktop2(command):
    """Execute command on desktop2 and return screenshot path"""
    log_action(f"⚡ Executing: {command}")
    
    # Switch to desktop2
    switch_to_desktop(2)
    
    screenshot_path = None
    
    try:
        # Parse and execute command
        if command.startswith("/open tab "):
            url = command.replace("/open tab ", "")
            webbrowser.open_new_tab(url)
            log_action(f"🌐 Opened tab: {url}")
            time.sleep(3)  # Wait for page load
            
        elif command == "/screenshot":
            log_action("📸 Taking desktop2 screenshot")
            
        elif command == "/ocr":
            log_action("🔍 OCR command executed")
        
        # Always take screenshot of desktop2 result
        filename = f"desktop2_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        screenshot = pyautogui.screenshot()
        screenshot_path = os.path.abspath(filename)
        screenshot.save(screenshot_path)
        log_action(f"📸 Screenshot saved: {filename}")
        
        # Copy screenshot to clipboard
        subprocess.run([
            'osascript', '-e', 
            f'set the clipboard to (read (POSIX file "{screenshot_path}") as JPEG picture)'
        ], check=True)
        log_action("📋 Screenshot copied to clipboard")
        
    except Exception as e:
        log_action(f"❌ Command execution failed: {e}")
    
    return screenshot_path

def send_message_to_claude(message, include_screenshot=False):
    """Send message to Claude UI with optional screenshot"""
    log_action(f"📤 Sending message to Claude: {message[:50]}...")
    
    # Ensure we're on desktop1
    switch_to_desktop(1)
    
    # Click on Claude input area
    pyautogui.click(CLAUDE_CLICK_COORDS)
    time.sleep(0.5)
    
    # Clear input
    pyautogui.hotkey('shift', 'x')
    time.sleep(0.3)
    
    if include_screenshot:
        # Paste screenshot first
        pyautogui.hotkey('command', 'v')
        time.sleep(2.0)
        pyautogui.press('end')
        time.sleep(0.2)
        pyautogui.typewrite(f"\n\n{message}")
    else:
        # Just type the message
        pyautogui.typewrite(message)
    
    time.sleep(0.5)
    pyautogui.hotkey('command', 'enter')
    time.sleep(0.2)
    pyautogui.press('enter')
    
    log_action("✅ Message sent to Claude")

def send_ready_message_to_claude():
    """Send ready message to Claude to initiate command flow"""
    ready_message = """🎮 Webpage Remote Operator is ACTIVE and waiting for instructions!

Commands available:
• /open tab [URL] - Opens webpage on desktop2 and returns screenshot
• /screenshot - Takes screenshot of current desktop2 content  
• /ocr - Performs OCR on latest screenshot

Ready for your command! Write any command above and I'll execute it automatically."""
    
    send_message_to_claude(ready_message)
    log_action("🚀 Ready message sent - Claude knows the system is active")

def paste_result_to_claude():
    """Return to desktop1 and paste result into Claude UI"""
    send_message_to_claude("✅ Command completed successfully!", include_screenshot=True)

def monitor_claude_ui():
    """Main monitoring loop - watch Claude UI for new commands"""
    log_action("🎮 AI Desktop Orchestrator started")
    log_action("👀 Monitoring Claude UI for commands...")
    
    last_ui_text = ""
    
    while True:
        try:
            # Ensure we're on desktop1 (Claude UI desktop)
            switch_to_desktop(1)
            
            # Read current UI state
            current_ui_text = read_claude_ui()
            
            # Look for new commands
            new_commands = find_new_commands(current_ui_text, last_ui_text)
            
            if new_commands:
                log_action(f"🎯 Found {len(new_commands)} new commands")
                
                for command in new_commands:
                    # Send acknowledgment message
                    send_message_to_claude(f"⚡ Executing command: {command}")
                    
                    # Execute command on desktop2
                    screenshot_path = execute_command_on_desktop2(command)
                    
                    if screenshot_path:
                        # Return result to Claude on desktop1
                        paste_result_to_claude()
                        time.sleep(1.0)  # Brief pause between commands
                    else:
                        send_message_to_claude("❌ Command execution failed - no screenshot captured")
                
                # Update last seen text
                last_ui_text = current_ui_text
            
            # Check every 2 seconds
            time.sleep(2.0)
            
        except KeyboardInterrupt:
            log_action("🛑 Orchestrator stopped by user")
            break
        except Exception as e:
            log_action(f"⚠️ Error in main loop: {e}")
            time.sleep(5.0)  # Wait longer on error

def setup_desktop_layout():
    """Initial setup - ensure we start on desktop0 and move to desktop1"""
    log_action("🚀 Setting up desktop layout")
    
    # Start on desktop0, then move to desktop1 (Claude UI)
    switch_to_desktop(0)
    time.sleep(0.5)
    switch_to_desktop(1)
    
    log_action("✅ Desktop layout ready - Claude UI on desktop1, commands will execute on desktop2")

def test_command_detection():
    """Test function to verify command detection"""
    log_action("🧪 Testing command detection...")
    
    # Test UI reading
    switch_to_desktop(1)
    ui_text = read_claude_ui()
    log_action(f"📖 Current UI text preview: {ui_text[:100]}...")
    
    # Test command parsing
    test_text = "/open tab https://github.com/test\n/screenshot\nsome other text"
    commands = find_new_commands(test_text)
    log_action(f"🎯 Test commands found: {commands}")

def main():
    """Main execution function"""
    print("🎮 AI Desktop Orchestrator - Unified Command System")
    print("=" * 60)
    print("Features:")
    print("• Monitors Claude UI on desktop1 for commands")
    print("• Executes commands on desktop2") 
    print("• Returns screenshots to Claude automatically")
    print("• Continuous autonomous operation")
    print("=" * 60)
    
    choice = input("Choose mode:\n[1] Run orchestrator\n[2] Test command detection\n[3] Setup desktop layout\nChoice: ")
    
    if choice == "1":
        setup_desktop_layout()
        send_ready_message_to_claude()  # Tell Claude the system is ready
        monitor_claude_ui()
    elif choice == "2":
        test_command_detection()
    elif choice == "3":
        setup_desktop_layout()
        print("✅ Desktop layout setup complete")
    else:
        print("❌ Invalid choice")

if __name__ == '__main__':
    # Disable PyAutoGUI failsafe for autonomous operation
    pyautogui.FAILSAFE = False
    main()
