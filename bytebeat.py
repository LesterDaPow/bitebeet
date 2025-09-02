import numpy as np
import sounddevice as sd
import threading
from AppKit import NSApplication, NSWindow, NSColor, NSBackingStoreBuffered, NSScreen, NSBezierPath
from Cocoa import NSView
from AppKit import NSWindowStyleMaskBorderless
from Cocoa import NSApplicationActivationPolicyRegular
from Foundation import NSTimer, NSRunLoop

# ---------------- Bytebeat Setup ----------------
fs = 8000  # sample rate
duration = 60  # seconds (buffer length)
total_samples = fs * duration

def bytebeat(t):
    return (10*(t>>7 | t | t>>6) + 4*(t & t>>13 | t>>6)) & 0xFF

samples = np.array([bytebeat(t) for t in range(total_samples)], dtype=np.uint8)
samples = (samples / 255 * 2 - 1).astype(np.float32)  # normalize -1..1

# ---------------- Live Audio ----------------
current_sample = 0
lock = threading.Lock()

def audio_callback(outdata, frames, time, status):
    global current_sample
    # loop using vectorized modulo
    idx = (current_sample + np.arange(frames)) % len(samples)
    outdata[:] = samples[idx].reshape(-1,1)
    with lock:
        current_sample = (current_sample + frames) % len(samples)

stream = sd.OutputStream(channels=1, callback=audio_callback, samplerate=fs, blocksize=128)
stream.start()

# ---------------- Party View ----------------
class PartyView(NSView):
    def drawRect_(self, rect):
        global current_sample
        width = self.bounds().size.width
        height = self.bounds().size.height

        with lock:
            base_idx = current_sample
            frame_chunk = samples[base_idx:base_idx+128]

        # RMS for volume-like scaling
        volume = np.sqrt(np.mean(frame_chunk**2))
        scale = max(volume * height * 2, 10)

        for i in range(50):
            val = (samples[(base_idx + i*100) % len(samples)] + 1)/2
            r, g, b = val, 1.0-val, val/2
            NSColor.colorWithCalibratedRed_green_blue_alpha_(r, g, b, 1.0).set()
            
            rect_height = scale * val
            path = NSBezierPath.bezierPathWithRect_(((i*width/50, rect_height/2), (width/50-2, rect_height)))
            path.fill()

# ---------------- App Setup ----------------
app = NSApplication.sharedApplication()
app.setActivationPolicy_(NSApplicationActivationPolicyRegular)

screen = NSScreen.mainScreen()
frame = screen.frame()

window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
    frame,
    NSWindowStyleMaskBorderless,
    NSBackingStoreBuffered,
    False
)
window.setOpaque_(False)
window.setBackgroundColor_(NSColor.clearColor())
window.setLevel_(1000)  # overlay on top
window.setIgnoresMouseEvents_(True)  # click-through
window.makeKeyAndOrderFront_(None)

view = PartyView.alloc().initWithFrame_(frame)
window.setContentView_(view)

app.activateIgnoringOtherApps_(True)

# ---------------- Timer to drive redraw ----------------
NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
    1/60,  # ~60 FPS
    view,
    'setNeedsDisplay:',
    None,
    True
)

# ---------------- Run Loop ----------------
NSRunLoop.currentRunLoop().run()
