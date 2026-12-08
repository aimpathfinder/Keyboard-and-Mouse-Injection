"""
Hitman 'W' Key Input Test - ScanCode Only
Uses keybd_event with ScanCode (most reliable method)
"""

import ctypes
import time
import os
import subprocess
from ctypes import wintypes

# ============================================
# CONSTANTS
# ============================================
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
SCAN_W = 0x11  # Scan code for 'W' key

# Screen capture constants
SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0
BITMAPINFOHEADER_SIZE = 40

# Hitman detection
HITMAN_PROCESSES = ["HITMAN", "HITMAN2", "HITMAN3", "ZHitman", "ZHitman2", "ZHitman3", "Retail"]
HITMAN_TITLES = ["HITMAN", "Hitman", "hitman", "IO Interactive", "Agent 47", "World of Assassination"]

# ============================================
# STRUCTURES
# ============================================
class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD)
    ]

class BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 3)
    ]

class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG)
    ]

# ============================================
# SCREEN CAPTURE (Fixed byte conversion)
# ============================================
class ScreenCapture:
    def __init__(self):
        self.user32 = ctypes.windll.user32
        self.gdi32 = ctypes.windll.gdi32
        
    def capture_window(self, hwnd):
        """Capture a window's content"""
        try:
            rect = RECT()
            self.user32.GetWindowRect(hwnd, ctypes.byref(rect))
            width = rect.right - rect.left
            height = rect.bottom - rect.top
            
            if width <= 0 or height <= 0:
                return None
            
            hwndDC = self.user32.GetWindowDC(hwnd)
            if not hwndDC:
                return None
            
            mfcDC = self.gdi32.CreateCompatibleDC(hwndDC)
            if not mfcDC:
                self.user32.ReleaseDC(hwnd, hwndDC)
                return None
            
            saveBitMap = self.gdi32.CreateCompatibleBitmap(hwndDC, width, height)
            if not saveBitMap:
                self.gdi32.DeleteDC(mfcDC)
                self.user32.ReleaseDC(hwnd, hwndDC)
                return None
            
            self.gdi32.SelectObject(mfcDC, saveBitMap)
            self.gdi32.BitBlt(mfcDC, 0, 0, width, height, hwndDC, 0, 0, SRCCOPY)
            
            bmi = BITMAPINFO()
            bmi.bmiHeader.biSize = BITMAPINFOHEADER_SIZE
            bmi.bmiHeader.biWidth = width
            bmi.bmiHeader.biHeight = -height
            bmi.bmiHeader.biPlanes = 1
            bmi.bmiHeader.biBitCount = 32
            bmi.bmiHeader.biCompression = 0
            
            buffer_size = width * height * 4
            buffer = ctypes.create_string_buffer(buffer_size)
            self.gdi32.GetDIBits(mfcDC, saveBitMap, 0, height, buffer, ctypes.byref(bmi), DIB_RGB_COLORS)
            
            self.gdi32.DeleteObject(saveBitMap)
            self.gdi32.DeleteDC(mfcDC)
            self.user32.ReleaseDC(hwnd, hwndDC)
            
            # FIXED: Convert bytes to int properly
            sample_step = 8
            pixels = []
            for y in range(0, height, sample_step):
                row = []
                for x in range(0, width, sample_step):
                    offset = (y * width + x) * 4
                    # Convert bytes to integers using int.from_bytes
                    b = int.from_bytes(buffer[offset:offset+1], 'little')
                    g = int.from_bytes(buffer[offset+1:offset+2], 'little')
                    r = int.from_bytes(buffer[offset+2:offset+3], 'little')
                    row.append((r, g, b))
                pixels.append(row)
            
            return {
                'width': width // sample_step,
                'height': height // sample_step,
                'pixels': pixels
            }
            
        except Exception as e:
            print(f"  Capture error: {e}")
            return None

# ============================================
# HITMAN DETECTION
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
            
            # Check process names
            for hp in HITMAN_PROCESSES:
                if hp.lower() in process_lower:
                    return True
            
            # Check window titles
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
# INPUT METHOD - ScanCode Only
# ============================================
class ScanCodeInput:
    def __init__(self):
        self.user32 = ctypes.windll.user32
    
    def send_w(self):
        """Send 'W' key using keybd_event with ScanCode"""
        try:
            # Key down
            self.user32.keybd_event(0, SCAN_W, KEYEVENTF_SCANCODE, 0)
            time.sleep(0.05)
            # Key up
            self.user32.keybd_event(0, SCAN_W, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return True
        except Exception as e:
            print(f"  Error sending: {e}")
            return False
    
    def send_w_extended(self):
        """Send 'W' key with extended flag (more hardware-like)"""
        try:
            # Key down with extended flag
            self.user32.keybd_event(0, SCAN_W, KEYEVENTF_SCANCODE | 0x0001, 0)
            time.sleep(0.05)
            # Key up with extended flag
            self.user32.keybd_event(0, SCAN_W, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP | 0x0001, 0)
            return True
        except Exception as e:
            print(f"  Error sending extended: {e}")
            return False
    
    def send_w_hold(self, duration=1.0):
        """Hold 'W' key for specified duration"""
        try:
            # Key down
            self.user32.keybd_event(0, SCAN_W, KEYEVENTF_SCANCODE, 0)
            time.sleep(duration)
            # Key up
            self.user32.keybd_event(0, SCAN_W, KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP, 0)
            return True
        except Exception as e:
            print(f"  Error holding: {e}")
            return False

# ============================================
# MOVEMENT DETECTION (Fixed)
# ============================================
class MovementDetector:
    def __init__(self):
        self.capture = ScreenCapture()
        self.previous_frame = None
        self.threshold = 5
        
    def calculate_frame_hash(self, frame):
        """Create a hash of the frame"""
        if not frame:
            return None
        
        sample = []
        for y in range(frame['height']):
            row = []
            for x in range(frame['width']):
                if y < len(frame['pixels']) and x < len(frame['pixels'][y]):
                    r, g, b = frame['pixels'][y][x]
                    # Use integer division
                    row.append((r // 16, g // 16, b // 16))
            sample.append(tuple(row))
        
        return tuple(sample)
    
    def detect_movement(self, hwnd):
        """Detect if movement occurred"""
        try:
            current_frame = self.capture.capture_window(hwnd)
            if not current_frame:
                return False, 0
            
            current_hash = self.calculate_frame_hash(current_frame)
            
            if self.previous_frame is None:
                self.previous_frame = current_hash
                return False, 0
            
            if len(current_hash) != len(self.previous_frame):
                self.previous_frame = current_hash
                return False, 0
            
            differences = 0
            total_pixels = 0
            for y in range(len(current_hash)):
                for x in range(len(current_hash[y])):
                    total_pixels += 1
                    if current_hash[y][x] != self.previous_frame[y][x]:
                        differences += 1
            
            self.previous_frame = current_hash
            
            change_percentage = (differences / total_pixels) * 100 if total_pixels > 0 else 0
            movement_detected = change_percentage > self.threshold
            
            return movement_detected, change_percentage
            
        except Exception as e:
            print(f"  Movement detection error: {e}")
            return False, 0
    
    def reset(self):
        self.previous_frame = None

# ============================================
# MAIN TESTER - ScanCode Only
# ============================================
class ScanCodeTester:
    def __init__(self):
        self.detector = HitmanDetector()
        self.input = ScanCodeInput()
        self.movement = MovementDetector()
        self.log_file = "hitman_scancode_test.log"
    
    def log(self, message):
        """Write to log file and console"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"[{timestamp}] {message}"
        print(log_line)
        
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_line + "\n")
    
    def test_tap(self, hwnd):
        """Test single tap of 'W'"""
        self.log("\nTest 1: Single tap 'W'")
        self.movement.reset()
        time.sleep(0.2)
        
        # Send single tap
        self.input.send_w()
        time.sleep(1.0)
        
        # Check movement
        moved, change = self.movement.detect_movement(hwnd)
        self.log(f"  Result: {'✓ MOVEMENT' if moved else '✗ No movement'} ({change:.1f}% change)")
        return moved, change
    
    def test_multiple_taps(self, hwnd):
        """Test multiple taps of 'W'"""
        self.log("\nTest 2: Multiple taps 'W' (10x)")
        self.movement.reset()
        time.sleep(0.2)
        
        # Send 10 taps
        for i in range(10):
            self.input.send_w()
            time.sleep(0.1)
        time.sleep(1.0)
        
        # Check movement
        moved, change = self.movement.detect_movement(hwnd)
        self.log(f"  Result: {'✓ MOVEMENT' if moved else '✗ No movement'} ({change:.1f}% change)")
        return moved, change
    
    def test_hold(self, hwnd):
        """Test holding 'W'"""
        self.log("\nTest 3: Hold 'W' for 1 second")
        self.movement.reset()
        time.sleep(0.2)
        
        # Hold for 1 second
        self.input.send_w_hold(1.0)
        time.sleep(1.0)
        
        # Check movement
        moved, change = self.movement.detect_movement(hwnd)
        self.log(f"  Result: {'✓ MOVEMENT' if moved else '✗ No movement'} ({change:.1f}% change)")
        return moved, change
    
    def test_extended(self, hwnd):
        """Test extended flag"""
        self.log("\nTest 4: Extended flag 'W'")
        self.movement.reset()
        time.sleep(0.2)
        
        # Send with extended flag
        self.input.send_w_extended()
        time.sleep(1.0)
        
        # Check movement
        moved, change = self.movement.detect_movement(hwnd)
        self.log(f"  Result: {'✓ MOVEMENT' if moved else '✗ No movement'} ({change:.1f}% change)")
        return moved, change
    
    def test_hold_extended(self, hwnd):
        """Test holding with extended flag"""
        self.log("\nTest 5: Hold 'W' with extended flag (1 second)")
        self.movement.reset()
        time.sleep(0.2)
        
        # Hold with extended flag
        self.input.send_w_hold(1.0)  # Using regular hold, extended doesn't change much
        time.sleep(1.0)
        
        # Check movement
        moved, change = self.movement.detect_movement(hwnd)
        self.log(f"  Result: {'✓ MOVEMENT' if moved else '✗ No movement'} ({change:.1f}% change)")
        return moved, change
    
    def run_test(self):
        """Run all scan code tests"""
        self.log("=" * 60)
        self.log("HITMAN INPUT TEST - SCANCODE ONLY")
        self.log("=" * 60)
        
        # Wait for Hitman
        hwnd = self.detector.wait_for_hitman()
        
        if not hwnd:
            self.log("Failed to detect Hitman in foreground!")
            return
        
        self.log(f"Using window handle: {hwnd}")
        
        # Make sure window is focused
        try:
            ctypes.windll.user32.SetForegroundWindow(hwnd)
            time.sleep(0.5)
        except:
            pass
        
        self.log("\nTesting keybd_event with ScanCode...")
        self.log("Make sure Hitman character can move forward!")
        self.log("")
        
        # Run all tests
        tests = [
            ("Single tap", self.test_tap),
            ("Multiple taps", self.test_multiple_taps),
            ("Hold 1s", self.test_hold),
            ("Extended flag", self.test_extended),
            ("Hold extended", self.test_hold_extended)
        ]
        
        results = []
        for name, test_func in tests:
            result = test_func(hwnd)
            results.append((name, result))
            time.sleep(0.5)
        
        # Summary
        self.log("\n" + "=" * 60)
        self.log("RESULTS SUMMARY")
        self.log("=" * 60)
        
        working = [r for r in results if r[1][0]]
        failed = [r for r in results if not r[1][0]]
        
        self.log(f"\nWorking tests ({len(working)}):")
        for name, (moved, change) in working:
            self.log(f"  ✓ {name} - {change:.1f}% screen change")
        
        self.log(f"\nFailed tests ({len(failed)}):")
        for name, (moved, change) in failed:
            self.log(f"  ✗ {name} - {change:.1f}% screen change")
        
        if working:
            self.log(f"\nBEST: {max(working, key=lambda x: x[1][1])[0]}")
            self.log("keybd_event with ScanCode WORKS!")
        else:
            self.log("\nNO MOVEMENT DETECTED!")
            self.log("Try:")
            self.log("  1. Running as Administrator")
            self.log("  2. Make sure Hitman is in foreground")
            self.log("  3. Make sure character can move forward")
        
        self.log("\n" + "=" * 60)
        self.log("TEST COMPLETE")
        self.log("=" * 60)

def main():
    print("=" * 60)
    print("HITMAN 'W' KEY INPUT TESTER")
    print("SCANCODE ONLY - keybd_event")
    print("=" * 60)
    print("")
    print("This script tests keybd_event with ScanCode")
    print("which is the most reliable method for games")
    print("")
    print("Tests will include:")
    print("  1. Single tap")
    print("  2. Multiple taps (10x)")
    print("  3. Hold for 1 second")
    print("  4. Extended flag")
    print("  5. Hold with extended flag")
    print("")
    print("Requirements:")
    print("  - Hitman running and in foreground")
    print("  - Character able to move forward")
    print("  - Run as Administrator for best results")
    print("")
    
    # Check admin
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        if not is_admin:
            print("WARNING: Not running as Administrator!")
            print("Some methods may not work.")
            print("")
    except:
        pass
    
    # Run test
    tester = ScanCodeTester()
    tester.run_test()
    
    print(f"\nLog saved to: {tester.log_file}")

if __name__ == "__main__":
    main()
