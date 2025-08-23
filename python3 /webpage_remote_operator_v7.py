#!/usr/bin/env python3
"""
Webpage Remote Operator v2.0 - Correct 3-Desktop Flow
K-Spk Autonomous AI-Computer Interface

Correct Flow:
Desktop0 → Desktop1 (type prompt, get command) → Desktop2 (browser) → Desktop1 (paste result) → repeat
"""

import subprocess
import time
import os
import re
from PIL import Image
import pytesseract

class WebpageRemoteOperator:
    def __init__(self):
        import pyautogui
        # Set FAILSAFE like K-Spk does
        pyautogui.FAILSAFE = False
        
        self.current_desktop = 0
        self.last_message_content = ""
        self.operation_in_progress = False
        
    def log(self, message):
        """Enhanced logging with timestamps"""
        timestamp = time.strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")
        
    def take_screenshot(self):
        """Take screenshot of current desktop - FIXED for macOS"""
        screenshot_path = "/tmp/current_screen.png"
        # Use macOS screencapture instead of gnome-screenshot
        subprocess.run(["screencapture", "-x", screenshot_path], 
                      capture_output=True)
        return screenshot_path
        
    def switch_desktop(self, desktop_num):
        """Switch to specific desktop using macOS AppleScript (from K-Spk 8-bit)"""
        if self.current_desktop != desktop_num:
            self.log(f"Switching from desktop {self.current_desktop} to desktop {desktop_num}")
            
            # Use AppleScript for macOS desktop switching (from kspk_8bit_fixed.py)
            try:
                # Calculate number of right arrow presses needed
                presses_needed = desktop_num - self.current_desktop
                if presses_needed > 0:
                    key_direction = "124"  # Right arrow
                else:
                    key_direction = "123"  # Left arrow
                    presses_needed = abs(presses_needed)
                
                # Execute desktop switch
                for _ in range(presses_needed):
                    subprocess.run([
                        "osascript", "-e",
                        f'''tell application "System Events"
                            key code {key_direction} using control down
                        end tell'''
                    ], check=True)
                    time.sleep(0.3)  # Brief pause between presses
                
                self.current_desktop = desktop_num
                time.sleep(1.5)  # Allow desktop switch to complete
                self.log(f"✅ Successfully switched to desktop {desktop_num}")
                
            except Exception as e:
                self.log(f"❌ Desktop switch failed: {e}")
                
        else:
            self.log(f"Already on desktop {desktop_num}")
    
    def send_initial_prompt_to_ai(self):
        """
        Go to desktop1 and send prompt to Claude - FIXED
        """
        self.log("📝 Sending initial prompt to Claude on desktop1...")
        self.switch_desktop(1)
        
        # Give time for desktop switch to complete
        time.sleep(2)
        
        # Click on Claude's input area first (adjust coordinates as needed)
        import pyautogui
        
        # Try to click in the message input area (you may need to adjust these coordinates)
        # These are common locations for Claude's input box
        try:
            # First, try to find and click the input area
            pyautogui.click(1548, 1012)  # Adjust these coordinates for your screen
            time.sleep(0.5)
            
            # Clear any existing text
            pyautogui.hotkey('cmd', 'a')  # Select all
            time.sleep(0.2)
            
            # Type the prompt
            prompt = "Ready for your next webpage operation command! Use K-Spk format: 🖥️ → D2: [specific URL to open]"
            
            # Use pyautogui for more reliable typing
            pyautogui.typewrite(prompt, interval=0.02)  # Small interval between characters
            time.sleep(1)
            
            # Send the message - try multiple methods
            self.log("📤 Attempting to send message...")
            
            # Method 1: Try Enter key
            pyautogui.press('enter')
            time.sleep(0.5)
            
            # Method 2: Try Cmd+Enter (common for many chat apps)
            pyautogui.hotkey('cmd', 'enter')
            time.sleep(0.5)
            
            # Method 3: Try to click send button (adjust coordinates)
            # Look for send button location on your Claude interface
            # pyautogui.click(1200, 800)  # Uncomment and adjust coordinates if needed
            
            self.log("✅ Prompt sent to Claude")
            
        except Exception as e:
            self.log(f"❌ Error sending prompt: {e}")
            # Fallback method using AppleScript
            try:
                escaped_prompt = prompt.replace('"', '\\"')
                subprocess.run([
                    "osascript", "-e",
                    f'''tell application "System Events"
                        keystroke "{escaped_prompt}"
                        delay 0.5
                        key code 36
                    end tell'''
                ], check=True)
                self.log("✅ Prompt sent via AppleScript fallback")
            except Exception as e2:
                self.log(f"❌ AppleScript fallback also failed: {e2}")
        
        time.sleep(3)  # Give time for message to be processed
    
    def wait_for_claude_command(self, timeout=60):
        """
        Wait on desktop1 for Claude's response with command
        """
        self.log("👂 Waiting for Claude's command on desktop1...")
        self.switch_desktop(1)
        
        start_time = time.time()
        last_screen_content = ""
        
        while time.time() - start_time < timeout:
            screenshot_path = self.take_screenshot()
            try:
                text = pytesseract.image_to_string(Image.open(screenshot_path))
                
                # Check if there's new content (Claude responded)
                if text != last_screen_content and len(text) > len(last_screen_content):
                    # Look for K-Spk command patterns
                    command_patterns = [
                        r"🖥️.*→.*D2:.*",
                        r"→D2:.*",
                        r"EXECUTE.*D2.*",
                        r"desktop.*2.*screenshot",
                        r"browser.*screenshot"
                    ]
                    
                    for pattern in command_patterns:
                        if re.search(pattern, text, re.IGNORECASE):
                            self.log("🎯 Claude command detected!")
                            return True, text
                    
                    # Update last content
                    last_screen_content = text
                
            except Exception as e:
                self.log(f"Error reading Claude's response: {e}")
                
            time.sleep(2)  # Check every 2 seconds
            
        self.log("⏰ Timeout waiting for Claude's command")
        return False, None
    
    def wait_for_browser_ready(self, timeout=20):
        """
        Wait for browser to be ready on desktop2
        """
        self.log(f"⏳ Waiting for browser to load on desktop2...")
        start_time = time.time()
        
        target_indicators = ["Google", "Search", "www.google.com", "search"]
        
        while time.time() - start_time < timeout:
            screenshot_path = self.take_screenshot()
            try:
                text = pytesseract.image_to_string(Image.open(screenshot_path))
                
                # Check if browser is loaded
                indicators_found = 0
                for indicator in target_indicators:
                    if indicator.lower() in text.lower():
                        indicators_found += 1
                
                if indicators_found >= 1:  # At least one indicator found
                    self.log(f"✅ Browser ready! Found {indicators_found} indicators")
                    return True
                        
                self.log("🔄 Browser still loading...")
                time.sleep(1.5)
                
            except Exception as e:
                self.log(f"Error checking browser: {e}")
                time.sleep(2)
                
        self.log("⚠️ Browser ready timeout - proceeding anyway")
        return False
    
    def execute_browser_operation(self):
        """
        Execute browser operation on desktop2
        """
        self.log("🌐 Executing browser operation on desktop2...")
        self.switch_desktop(2)
        
        # Launch browser with specific URL (more reliable)
        self.log("🚀 Opening Firefox with specific URL...")
        subprocess.Popen(["open", "-a", "Firefox", "https://www.google.com"], 
                        stdout=subprocess.DEVNULL, 
                        stderr=subprocess.DEVNULL)
        
        # Wait for browser to be ready
        browser_ready = self.wait_for_browser_ready()
        
        if browser_ready:
            # Additional time for full page interaction
            self.log("⏳ Ensuring page is fully interactive...")
            time.sleep(4)
        
        # Take screenshot
        self.log("📸 Taking screenshot...")
        screenshot_path = self.take_screenshot()
        
        return screenshot_path
    
    def send_screenshot_to_claude(self, screenshot_path):
        """
        Return to desktop1 and send screenshot to Claude
        """
        self.log("📤 Returning to desktop1 to send screenshot to Claude...")
        self.switch_desktop(1)
        
        try:
            # Copy screenshot to clipboard using K-Spk's method
            applescript = f'''
            set the clipboard to (read (POSIX file "{screenshot_path}") as «class PNGf»)
            '''
            subprocess.run(["osascript", "-e", applescript])
            
            self.log("📋 Screenshot copied to clipboard")
            time.sleep(1)
            
            # Use K-Spk's exact paste_and_send_claude method
            import pyautogui
            pyautogui.hotkey('shift','x')     # Clear/select
            time.sleep(0.3)
            pyautogui.hotkey('command','v')   # Paste
            time.sleep(2.0)  # Wait for paste like K-Spk
            pyautogui.press('end')           # Position at end
            time.sleep(0.2)
            pyautogui.typewrite(" ◉")        # Add marker like K-Spk
            time.sleep(0.3)
            pyautogui.hotkey('command','enter')  # Cmd+Enter
            time.sleep(0.2)
            pyautogui.press('enter')         # Extra enter
            
            self.log("✅ Screenshot sent to Claude!")
            
        except Exception as e:
            self.log(f"❌ Error sending screenshot to Claude: {e}")
    
    def run_operation_cycle(self):
        """
        Complete operation cycle: D1 → D2 → D1
        """
        self.log("🔄 Starting complete operation cycle...")
        
        # Step 1: Send prompt to Claude (Desktop1)
        self.send_initial_prompt_to_ai()
        
        # Step 2: Wait for Claude's command (Desktop1)
        command_received, command_text = self.wait_for_claude_command()
        
        if not command_received:
            self.log("❌ No command received from Claude")
            return False
        
        # Step 3: Execute browser operation (Desktop2)
        screenshot_path = self.execute_browser_operation()
        
        # Step 4: Send result back to Claude (Desktop1)
        self.send_screenshot_to_claude(screenshot_path)
        
        self.log("🎉 Operation cycle complete!")
        return True
    
    def run_continuous_monitoring(self):
        """
        Main loop - continuous operation cycles
        """
        self.log("🚀 Webpage Remote Operator v2.0 Starting...")
        self.log("Flow: Desktop0(terminal) → Desktop1(Claude) → Desktop2(browser) → Desktop1(result)")
        
        cycle_count = 0
        
        while True:
            try:
                cycle_count += 1
                self.log(f"🔄 Starting cycle #{cycle_count}")
                
                success = self.run_operation_cycle()
                
                if success:
                    self.log(f"✅ Cycle #{cycle_count} completed successfully!")
                else:
                    self.log(f"❌ Cycle #{cycle_count} failed")
                
                # Brief pause before next cycle
                self.log("⏸️ Waiting before next cycle...")
                time.sleep(5)
                
            except KeyboardInterrupt:
                self.log("👋 Shutting down Remote Operator...")
                # Return to desktop0 (terminal)
                self.switch_desktop(0)
                break
            except Exception as e:
                self.log(f"❌ Error in cycle #{cycle_count}: {e}")
                time.sleep(10)

if __name__ == "__main__":
    operator = WebpageRemoteOperator()
    operator.run_continuous_monitoring()
