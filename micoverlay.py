import numpy as np
import sounddevice as sd
from AppKit import NSApplication, NSWindow, NSColor, NSBackingStoreBuffered, NSScreen, NSBezierPath
from Cocoa import NSView
from AppKit import NSWindowStyleMaskBorderless, NSStatusWindowLevel
from Cocoa import NSApplicationActivationPolicyRegular
from Foundation import NSTimer, NSRunLoop

# -------------------------------
# Audio capture setup
# -------------------------------
volume = 0.0

def audio_callback(indata, frames, time, status):
    global volume
    volume = np.linalg.norm(indata) * 10  # scale for visualization

stream = sd.InputStream(callback=audio_callback)
stream.start()

# -------------------------------
# Party overlay view
# -------------------------------
class PartyView(NSView):
    def drawRect_(self, rect):
        global volume
        NSColor.clearColor().set()
        NSBezierPath.fillRect_(self.bounds())
        
        # Draw a pulsating circle based on volume
        max_radius = min(self.frame().size.width, self.frame().size.height) / 3
        radius = min(max_radius, max_radius * volume)
        center_x = self.frame().size.width / 2
        center_y = self.frame().size.height / 2
        
        color = NSColor.colorWithCalibratedRed_green_blue_alpha_(
            np.random.rand(), np.random.rand(), np.random.rand(), 0.7
        )
        color.set()
        path = NSBezierPath.bezierPath()
        path.appendBezierPathWithOvalInRect_(
            ((center_x - radius, center_y - radius), (radius*2, radius*2))
        )
        path.fill()

# -------------------------------
# Application setup
# -------------------------------
app = NSApplication.sharedApplication()
app.setActivationPolicy_(NSApplicationActivationPolicyRegular)

screen_frame = NSScreen.mainScreen().frame()
window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
    screen_frame,
    NSWindowStyleMaskBorderless,
    NSBackingStoreBuffered,
    False
)

# Fixed: always on top
window.setLevel_(NSStatusWindowLevel)  
window.setOpaque_(False)
window.setBackgroundColor_(NSColor.clearColor())
window.setIgnoresMouseEvents_(True)
window.makeKeyAndOrderFront_(None)

party_view = PartyView.alloc().initWithFrame_(screen_frame)
window.setContentView_(party_view)

# -------------------------------
# Timer to refresh view
# -------------------------------
def refresh(_):
    party_view.setNeedsDisplay_(True)

timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
    1/30,  # 30 FPS
    party_view,
    "setNeedsDisplay:",
    None,
    True
)
NSRunLoop.currentRunLoop().addTimer_forMode_(timer, "NSRunLoopCommonModes")

app.run()
