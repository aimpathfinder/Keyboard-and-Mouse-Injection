"""
Hitman Scancode Input - File Monitor
Monitors manus_w_demo.txt for changes and sends content to Hitman via scancode
"""

import ctypes
import time
import os
import sys
import hashlib
import json
import subprocess
from pathlib import Path
from ctypes import wintypes

# ============================================
# CONSTANTS
# ============================================
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008

FILE_PATH = r"C:\Users\aimpa\Documents\manus_w_demo.txt"
POLL_INTERVAL = 0.5  # Check file every 0.5 seconds
WAIT_BEFORE_SEND = 2.0  # Wait 2 seconds before sending after change detected

# Hitman detection
HITMAN_PROCESSES = ["HITMAN", "HITMAN2", "HITMAN3", "ZHitman", "ZHitman2", "ZHitman3", "Retail"]
HITMAN_TITLES = ["HITMAN", "Hitman", "hitman", "IO Interactive", "Agent 47", "World of Assassination"]

# ============================================
# KEY SCAN CODES
# ============================================
KEY_SCANCODES = {
    # Letters
    'A': 0x1E, 'B': 0x30, 'C': 0x2E, 'D': 0x20, 'E': 0x12,
    'F': 0x21, 'G': 0x22, 'H': 0x23, 'I': 0x17, 'J': 0x24,
    'K': 0x25, 'L': 0x26, 'M': 0x32, 'N': 0x31, 'O': 0x18,
    'P': 0x19, 'Q': 0x10, 'R': 0x13, 'S': 0x1F, 'T': 0x14,
    'U': 0x16, 'V': 0x2F, 'W': 0x11, 'X': 0x2D, 'Y': 0x15,
    'Z': 0x2C,
    
    # Numbers
    '0': 0x0B, '1': 0x02, '2': 0x03, '3': 0x04, '4': 0x05,
    '5': 0x06, '6': 0x07, '7': 0x08, '8': 0x09, '9': 0x0A,
    
    # Function keys
    'F1': 0x3B, 'F2': 0x3C, 'F3': 0x3D, 'F4': 0x3E,
    'F5': 0x3F, 'F6': 0x40, 'F7': 0x41, 'F8': 0x42,
    'F9': 0x43, 'F10': 0x44, 'F11': 0x57, 'F12': 0x58,
    
    # Special keys
    'ESC': 0x01, 'ESCAPE': 0x01,
    'TAB': 0x0F,
    'CAPSLOCK': 0x3A, 'CAPS_LOCK': 0x3A,
    'SHIFT': 0x2A, 'LSHIFT': 0x2A, 'RSHIFT': 0x36,
    'CTRL': 0x1D, 'LCONTROL': 0x1D, 'RCONTROL': 0x1D,
    'CONTROL': 0x1D,
    'ALT': 0x38, 'LALT': 0x38, 'RALT': 0x38,
    'SPACE': 0x39, 'SPACEBAR': 0x39,
    'ENTER': 0x1C, 'RETURN': 0x1C,
    'BACKSPACE': 0x0E, 'BACK': 0x0E,
    'DELETE': 0x53, 'DEL': 0x53,
    'INSERT': 0x52, 'INS': 0x52,
    'HOME': 0x47,
    'END': 0x4F,
    'PAGEUP': 0x49, 'PGUP': 0x49,
    'PAGEDOWN': 0x51, 'PGDN': 0x51,
    'UP': 0x48, 'UPARROW': 0x48,
    'DOWN': 0x50, 'DOWNARROW': 0x50,
    'LEFT': 0x4B, 'LEFTARROW': 0x4B,
    'RIGHT': 0x4D, 'RIGHTARROW': 0x4D,
    
    # Symbols
    '-': 0x0C, '_': 0x0C,
    '=': 0x0D, '+': 0x0D,
    '[': 0x1A, '{': 0x1A,
    ']': 0x1B, '}': 0x1B,
    '\\': 0x2B, '|': 0x2B,
    ';': 0x27, ':': 0x27,
    "'": 0x28, '"': 0x28,
    ',': 0x33, '<': 0x33,
    '.': 0x34, '>': 0x34,
    '/': 0x35, '?': 0x35,
    '`': 0x29, '~': 0x29,
}

# Key aliases
KEY_ALIASES = {
    'W': 'W', 'A': 'A', 'S': 'S', 'D': 'D',
    'ESC': 'ESC', 'ESCAPE': 'ESC',
    'SPACE': 'SPACE', 'SPACEBAR': 'SPACE',
    'ENTER': 'ENTER', 'RETURN': 'ENTER',
    'SHIFT': 'SHIFT', 'LSHIFT': 'SHIFT', 'RSHIFT': 'SHIFT',
    'CTRL': 'CTRL', 'CONTROL': 'CTRL', 'LCONTROL': 'CTRL', 'RCONTROL': 'CTRL',
    'ALT': 'ALT', 'LALT': 'ALT', 'RALT': 'ALT',
    'TAB': 'TAB',
    'UP': 'UP', 'DOWN': 'DOWN', 'LEFT': 'LEFT', 'RIGHT': 'RIGHT',
    '1': '1', '2': '2', '3': '3', '4': '4', '5': '5',
    '6': '6', '7': '7', '8': '8', '9': '9', '0': '0',
    'F1': 'F1', 'F2': 'F2', 'F3': 'F3', 'F4': 'F4',
    'F5': 'F5', 'F6': 'F6', 'F7': 'F7', 'F8': 'F8',
    'F9': 'F9', 'F10': 'F10', 'F11': 'F11', 'F12': 'F12',
}

# ============================================
# HITMAN DETECTOR
# ============================================
class HitmanDetector:
    def __init__(self):
        self.user32 = ctypes.windll.user32
        
    def get_process_name(self, pid):
        """Get process name from PID"""
        try:
            result = subprocess.run(['tasklist', '/FI', f'PID eq {pid}'], 
                                  capture_output=True, text=True, timeout=3)
            for line in result.stdout.split('\n'):
                if str(pid) in line:
                    parts = line.split()
                    if len(parts) > 0:
                        return parts[0]
        except:
            pass
        return f"PID_{pid}"
    
    def is_hitman_foreground(self):
        """Check if Hitman is in the foreground"""
        try:
            hwnd = self.user32.GetForegroundWindow()
            if not hwnd:
                return False
            
            length = self.user32.GetWindowTextLengthW(hwnd)
            buffer = ctypes.create_unicode_buffer(length + 1)
            self.user32.GetWindowTextW(hwnd, buffer, length + 1)
            title = buffer.value
            
            pid = wintypes.DWORD()
            self.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            process_name = self.get_process_name(pid.value)
            
            process_lower = process_name.lower()
            title_lower = title.lower()
            
            for hp in HITMAN_PROCESSES:
                if hp.lower() in process_lower:
                    return True
            
            for ht in HITMAN_TITLES:
                if ht.lower() in title_lower:
                    return True
            
            return False
        except:
            return False
    
    def get_foreground_hwnd(self):
        """Get foreground window handle"""
        return self.user32.GetForegroundWindow()
    
    def wait_for_hitman(self, timeout=30):
        """Wait for Hitman to be in foreground"""
        print(f"Waiting for Hitman to be in foreground (timeout: {timeout}s)...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if self.is_hitman_foreground():
                print("✓ Hitman detected in foreground!")
                return self.get_foreground_hwnd()
            time.sleep(0.5)
        
        print("✗ Hitman not detected in foreground within timeout!")
        return None

# ============================================
# SCANCODE INPUT CLASS
# ============================================
class ScanCodeInput:
    def __init__(self):
        self.user32 = ctypes.windll.user32
    
    def _get_scan_code(self, key):
        """Get scan code for a key"""
        if not key:
            return None
        
        key = str(key).upper().strip()
        
        # Check aliases
        if key in KEY_ALIASES:
            key = KEY_ALIASES[key]
        
        # Return scan code
        return KEY_SCANCODES.get(key)
    
    def send_key(self, key, duration=0.05):
        """Send a key press"""
        scan_code = self._get_scan_code(key)
        if not scan_code:
            return False
        
        try:
            # Key down
            self.user32.keybd_event(0, scan_code, KEYEVENTF_SCANCODE, 0)
            time.sleep(duration)
            # Key up
            self.user32.keybd_event(0, scan_code, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return True
        except Exception as e:
            print(f"  Error sending {key}: {e}")
            return False
    
    def send_char(self, char, duration=0.03):
        """Send a character using scancode"""
        char_upper = char.upper()
        
        # Check if it's a letter or number
        if char_upper in KEY_SCANCODES:
            # Check if shift is needed
            if char.isupper() or char in '!@#$%^&*()_+{}|:"<>?~':
                # Hold shift
                self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
                time.sleep(0.01)
            
            # Send the key
            result = self.send_key(char_upper, duration)
            
            # Release shift if held
            if char.isupper() or char in '!@#$%^&*()_+{}|:"<>?~':
                self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            
            return result
        
        # Handle special characters
        elif char == ' ':
            return self.send_key('SPACE', duration)
        elif char == '\n':
            return self.send_key('ENTER', duration)
        elif char == '\t':
            return self.send_key('TAB', duration)
        elif char == '\b':
            return self.send_key('BACKSPACE', duration)
        elif char == '\r':
            return self.send_key('ENTER', duration)
        elif char == '.':
            return self.send_key('.', duration)
        elif char == ',':
            return self.send_key(',', duration)
        elif char == ';':
            return self.send_key(';', duration)
        elif char == ':':
            # Shift + ;
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key(';', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '/':
            return self.send_key('/', duration)
        elif char == '\\':
            return self.send_key('\\', duration)
        elif char == '-':
            return self.send_key('-', duration)
        elif char == '_':
            # Shift + -
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('-', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '=':
            return self.send_key('=', duration)
        elif char == '+':
            # Shift + =
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('=', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '[':
            return self.send_key('[', duration)
        elif char == ']':
            return self.send_key(']', duration)
        elif char == '{':
            # Shift + [
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('[', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '}':
            # Shift + ]
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key(']', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == "'":
            return self.send_key("'", duration)
        elif char == '"':
            # Shift + '
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key("'", duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '`':
            return self.send_key('`', duration)
        elif char == '~':
            # Shift + `
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('`', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '!':
            # Shift + 1
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('1', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '@':
            # Shift + 2
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('2', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '#':
            # Shift + 3
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('3', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '$':
            # Shift + 4
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('4', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '%':
            # Shift + 5
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('5', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '^':
            # Shift + 6
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('6', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '&':
            # Shift + 7
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('7', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '*':
            # Shift + 8
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('8', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '(':
            # Shift + 9
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('9', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == ')':
            # Shift + 0
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('0', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '<':
            # Shift + ,
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key(',', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '>':
            # Shift + .
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('.', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '?':
            # Shift + /
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('/', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        elif char == '|':
            # Shift + \
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.01)
            result = self.send_key('\\', duration)
            self.user32.keybd_event(0, 0x2A, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return result
        
        return False
    
    def send_text(self, text, char_delay=0.03, line_delay=0.1):
        """Send a full text string"""
        results = []
        for char in text:
            if char == '\n':
                result = self.send_key('ENTER', 0.05)
                time.sleep(line_delay)
            else:
                result = self.send_char(char, char_delay)
                time.sleep(char_delay)
            results.append(result)
        
        # Send Enter at the end
        self.send_key('ENTER', 0.05)
        
        return all(results)
    
    def hold_key(self, key, duration=1.0):
        """Hold a key for specified duration"""
        scan_code = self._get_scan_code(key)
        if not scan_code:
            return False
        
        try:
            # Key down
            self.user32.keybd_event(0, scan_code, KEYEVENTF_SCANCODE, 0)
            time.sleep(duration)
            # Key up
            self.user32.keybd_event(0, scan_code, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return True
        except Exception as e:
            print(f"  Error holding {key}: {e}")
            return False
    
    def key_down(self, key):
        """Press and hold a key"""
        scan_code = self._get_scan_code(key)
        if not scan_code:
            return False
        
        try:
            self.user32.keybd_event(0, scan_code, KEYEVENTF_SCANCODE, 0)
            return True
        except Exception as e:
            print(f"  Error key down {key}: {e}")
            return False
    
    def key_up(self, key):
        """Release a held key"""
        scan_code = self._get_scan_code(key)
        if not scan_code:
            return False
        
        try:
            self.user32.keybd_event(0, scan_code, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return True
        except Exception as e:
            print(f"  Error key up {key}: {e}")
            return False
    
    def send_sequence(self, keys, interval=0.1):
        """Send a sequence of keys"""
        if isinstance(keys, str):
            keys = list(keys)
        
        results = []
        for key in keys:
            result = self.send_key(key)
            results.append(result)
            time.sleep(interval)
        
        return all(results)
    
    def send_combination(self, keys, hold_duration=0.1):
        """Send multiple keys simultaneously"""
        if not keys:
            return False
        
        for key in keys:
            self.key_down(key)
        
        time.sleep(hold_duration)
        
        for key in reversed(keys):
            self.key_up(key)
        
        return True
    
    # Game specific methods
    def move_forward(self, duration=0.5):
        return self.hold_key('W', duration)
    
    def move_backward(self, duration=0.5):
        return self.hold_key('S', duration)
    
    def move_left(self, duration=0.5):
        return self.hold_key('A', duration)
    
    def move_right(self, duration=0.5):
        return self.hold_key('D', duration)
    
    def jump(self):
        return self.send_key('SPACE')
    
    def crouch(self):
        return self.send_key('CTRL')
    
    def sprint(self, duration=0.5):
        self.key_down('SHIFT')
        time.sleep(0.1)
        result = self.hold_key('W', duration)
        self.key_up('SHIFT')
        return result
    
    def interact(self):
        return self.send_key('E')
    
    def pause(self):
        return self.send_key('ESC')
    
    def reload(self):
        return self.send_key('R')


# ============================================
# FILE MONITOR CLASS
# ============================================
class FileMonitor:
    def __init__(self, file_path, poll_interval=POLL_INTERVAL):
        self.file_path = file_path
        self.poll_interval = poll_interval
        self.last_content = None
        self.last_hash = None
        self.last_modified = None
        self.running = False
    
    def check_exists(self):
        """Check if file exists"""
        return os.path.exists(self.file_path)
    
    def read_content(self):
        """Read file content"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"  Error reading file: {e}")
            return None
    
    def get_hash(self, content):
        """Get hash of content"""
        if content is None:
            return None
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    def get_modified_time(self):
        """Get file modified time"""
        try:
            return os.path.getmtime(self.file_path)
        except:
            return None
    
    def check_for_changes(self):
        """Check if file has changed"""
        # Check if file exists
        if not self.check_exists():
            if self.last_content is not None:
                print(f"\n⚠ File deleted: {self.file_path}")
                self.last_content = None
                self.last_hash = None
                return True
            return False
        
        # Read current content
        current_content = self.read_content()
        if current_content is None:
            return False
        
        # Get hash
        current_hash = self.get_hash(current_content)
        
        # Check if changed
        if current_hash != self.last_hash:
            changed = self.last_hash is not None  # Only report change if we had previous content
            self.last_content = current_content
            self.last_hash = current_hash
            self.last_modified = self.get_modified_time()
            return changed
        
        return False
    
    def get_content(self):
        """Get current content"""
        return self.last_content
    
    def clear_file(self):
        """Clear the file content"""
        try:
            with open(self.file_path, 'w', encoding='utf-8') as f:
                f.write('')
            self.last_content = ''
            self.last_hash = self.get_hash('')
            return True
        except Exception as e:
            print(f"  Error clearing file: {e}")
            return False
    
    def start_monitoring(self):
        """Start monitoring the file"""
        self.running = True
        print(f"\nMonitoring file: {self.file_path}")
        print(f"Polling every {self.poll_interval} seconds")
        print("Press Ctrl+C to stop")
        print("=" * 60)
        
        # Initial read
        if self.check_exists():
            content = self.read_content()
            if content:
                self.last_content = content
                self.last_hash = self.get_hash(content)
                print(f"✓ Initial content detected ({len(content)} characters)")
                print(f"  Content: '{content}'")
                print(f"  Waiting for changes...")
            else:
                self.last_content = ''
                self.last_hash = self.get_hash('')
                print("✓ File exists but is empty")
                print("  Waiting for changes...")
        else:
            print(f"⚠ File does not exist: {self.file_path}")
            print("  Will create it when content is added")
            self.last_content = None
            self.last_hash = None
        
        return self.running
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.running = False
        print("\nMonitoring stopped")


# ============================================
# MAIN SCRIPT
# ============================================
def main():
    print("=" * 60)
    print("HITMAN SCANCODE INPUT - FILE MONITOR")
    print("=" * 60)
    print()
    
    # Initialize
    monitor = FileMonitor(FILE_PATH)
    input_sender = ScanCodeInput()
    detector = HitmanDetector()
    
    # Check if Hitman is running
    print("Checking for Hitman...")
    hwnd = detector.wait_for_hitman(timeout=10)
    
    if hwnd:
        print(f"✓ Hitman detected! (HWND: {hwnd})")
        # Focus Hitman
        try:
            ctypes.windll.user32.SetForegroundWindow(hwnd)
            time.sleep(0.5)
        except:
            pass
    else:
        print("⚠ Hitman not detected in foreground")
        print("  Will try to focus Hitman when sending input")
    
    # Start monitoring
    monitor.start_monitoring()
    
    try:
        while monitor.running:
            # Check for changes
            if monitor.check_for_changes():
                content = monitor.get_content()
                
                if content:
                    print(f"\n{'=' * 60}")
                    print(f"CHANGE DETECTED at {time.strftime('%H:%M:%S')}")
                    print(f"New content ({len(content)} characters):")
                    print("-" * 40)
                    print(content)
                    print("-" * 40)
                    
                    # Try to focus Hitman
                    if not detector.is_hitman_foreground():
                        print("\nAttempting to focus Hitman...")
                        hwnd = detector.wait_for_hitman(timeout=5)
                        if hwnd:
                            try:
                                ctypes.windll.user32.SetForegroundWindow(hwnd)
                                time.sleep(0.3)
                                print("✓ Hitman focused")
                            except:
                                print("⚠ Could not focus Hitman")
                        else:
                            print("⚠ Hitman not found, sending to foreground window")
                    
                    # Wait before sending
                    print(f"\nWaiting {WAIT_BEFORE_SEND} seconds before sending...")
                    print("Make sure Hitman is in foreground!")
                    time.sleep(WAIT_BEFORE_SEND)
                    
                    # Send the content
                    print(f"\nSending content as scancode input to Hitman...")
                    result = input_sender.send_text(content)
                    
                    if result:
                        print(f"✓ Content sent successfully!")
                    else:
                        print(f"⚠ Some characters may have failed to send")
                    
                    # Clear the file after sending
                    print("Clearing file...")
                    if monitor.clear_file():
                        print("✓ File cleared")
                    else:
                        print("✗ Failed to clear file")
                    
                    print(f"{'=' * 60}")
                else:
                    print(f"\n⚠ File was cleared or emptied")
            
            # Small delay to prevent CPU overuse
            time.sleep(monitor.poll_interval)
            
    except KeyboardInterrupt:
        print("\n\nStopping file monitor...")
    finally:
        monitor.stop_monitoring()
        print("Script ended")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
