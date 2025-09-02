import numpy as np
import sounddevice as sd
import threading
from AppKit import NSApplication, NSWindow, NSColor, NSBackingStoreBuffered, NSScreen, NSBezierPath
from Cocoa import NSView
from AppKit import NSWindowStyleMaskBorderless
from Cocoa import NSApplicationActivationPolicyRegular
from Foundation import NSTimer, NSRunLoop

# ---------------- Bytebeat Setup ----------------
fs = 8000
duration = 60
total_samples = fs * duration

def bytebeat(t):
    return (10*(t>>7 | t | t>>6) + 4*(t & t>>13 | t>>6)) & 0xFF

samples = np.array([bytebeat(t) for t in range(total_samples)], dtype=np.uint8)
samples = (samples / 255 * 2 - 1).astype(np.float32)

# ---------------- Live Audio ----------------
current_sample = 0
lock = threading.Lock()

def audio_callback(outdata, frames, time, status):
    global current_sample
    chunk = samples[current_sample:current_sample+frames]
    if len(chunk) < frames:
        chunk = np.pad(chunk, (0, frames-len(chunk)))
    outdata[:] = chunk.reshape(-1,1)
    with lock:
        current_sample += frames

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

        for i in range(50):
            val = (samples[(base_idx + i*100) % len(samples)] + 1)/2
            r, g, b = val, 1.0-val, val/2
            NSColor.colorWithCalibratedRed_green_blue_alpha_(r, g, b, 1.0).set()
            
            path = NSBezierPath.bezierPathWithRect_(((i*width/50, val*height), (width/50-2, 50)))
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

# make transparent overlay
window.setOpaque_(False)
window.setBackgroundColor_(NSColor.clearColor())
window.setLevel_(1000)  # above normal windows
window.setIgnoresMouseEvents_(True)  # optional: click-through overlay
window.makeKeyAndOrderFront_(None)

view = PartyView.alloc().initWithFrame_(frame)
window.setContentView_(view)

app.activateIgnoringOtherApps_(True)

# ---------------- Timer to drive redraw ----------------
NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
    1/60,
    view,
    'setNeedsDisplay:',
    None,
    True
)

NSRunLoop.currentRunLoop().run()
