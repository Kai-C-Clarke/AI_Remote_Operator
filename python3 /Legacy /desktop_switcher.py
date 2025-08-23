import subprocess
import time

def go_to_desktop_sequential(target_desktop, total_desktops=3):
    """
    Moves to desktop 0 (far left), then right N times to target desktop.
    Args:
        target_desktop: int (0-indexed, so desktop0, desktop1, desktop2...)
        total_desktops: int (total number of desktops, default=3)
    """
    print(f"Resetting to desktop0...")
    for _ in range(total_desktops + 1):  # Move left more than needed to guarantee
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

if __name__ == "__main__":
    # Example usage: move to desktop2
    go_to_desktop_sequential(target_desktop=2, total_desktops=3)
