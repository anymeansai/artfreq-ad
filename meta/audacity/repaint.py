# With a display scale of 2 Audacity 3.4.2 leaves a one-pixel ghost of its playhead at every place it has been (it wipes half a point too little).
# This asks Audacity to paint the strip around the playhead in its own window again, like xrefresh does. Nothing is painted from outside.
import ctypes as C,time,threading
X=C.CDLL('libX11.so.6'); X.XOpenDisplay.restype=C.c_void_p
class Repaint(threading.Thread):
    def __init__(s,win,left,right,top,bottom,seconds,every=.02): super().__init__(daemon=True); s.d=C.c_void_p(X.XOpenDisplay(None)); s.w=C.c_ulong(int(win)); s.b=left,right,top,bottom; s.v=(right-left)/seconds; s.every=every
    def run(s):
        l,r,t,b=s.b; t0=time.time()
        while True:
            for back in (0,.3):
                x=l+s.v*((time.time()-t0-back)%((r-l)/s.v)); a=int(max(l-8,x-230)); X.XClearArea(s.d,s.w,a,t,max(int(min(r+8,x+60))-a,1),b-t,1)
            X.XClearArea(s.d,s.w,0,t-60,80,60,1); X.XFlush(s.d); time.sleep(s.every)
