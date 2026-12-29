"""Drive the Celeste window with real key events + capture it.
usage: play.py <pid> <out_prefix> seq...   seq items: key:NAME[:hold_s]  wait:s  shot  combo:A+B:hold"""
import sys, time, subprocess
import Quartz
from AppKit import NSWorkspace
K = {'grave':50,'del':51,'a':0,'s':1,'d':2,'w':13,'j':38,'k':40,'l':37,'enter':36,'esc':53,'up':126,'down':125,'left':123,'right':124,'c':8,'x':7,'z':6,'tab':48,'space':49,'q':12}
pid, pref, *seq = sys.argv[1:]
if not pid.isascii() or not pid.isdecimal() or int(pid) <= 0:
    sys.exit('expected a positive process id')
pid = int(pid)
subprocess.run(['osascript','-e',f'tell application "System Events" to set frontmost of (first process whose unix id is {pid}) to true'], check=True)
subprocess.run(['osascript','-e',f'tell application "System Events" to tell (first process whose unix id is {pid}) to set position of window 1 to {{0, 30}}'], check=True)
time.sleep(0.6)
def check_focus():
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    if not app or app.processIdentifier() != pid:
        sys.exit('the requested game window is no longer in front')

def ev(code, down):
    e = Quartz.CGEventCreateKeyboardEvent(None, code, down)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, e)
n = 0
for s in seq:
    p = s.split(':')
    if p[0] == 'key' or p[0] == 'combo':
        keys = [K[k] for k in p[1].split('+')]
        hold = float(p[2]) if len(p) > 2 else 0.08
        held = []
        try:
            for k in keys:
                check_focus()
                ev(k, True)
                held.append(k)
                time.sleep(0.01)
            time.sleep(hold)
        finally:
            for k in reversed(held): ev(k, False)
        time.sleep(0.12)
    elif p[0] == 'wait':
        time.sleep(float(p[1]))
    elif p[0] == 'shot':
        check_focus()
        n += 1
        f = f'{pref}{n:02d}.png'
        subprocess.run(['screencapture','-x','-R0,58,960,540',f], check=True)
        print(f)
