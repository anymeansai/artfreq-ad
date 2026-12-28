# tells the (virtual) display's programs its work area, as a window manager does: only then do they read its dots per inch. Then runs the command.
import ctypes, subprocess, sys
X=ctypes.CDLL('libX11.so.6'); X.XOpenDisplay.restype=ctypes.c_void_p; X.XDefaultRootWindow.restype=ctypes.c_ulong; X.XDefaultRootWindow.argtypes=[ctypes.c_void_p]
X.XInternAtom.restype=ctypes.c_ulong; X.XInternAtom.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int]
X.XChangeProperty.argtypes=[ctypes.c_void_p,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_int]; X.XSync.argtypes=[ctypes.c_void_p,ctypes.c_int]
d=X.XOpenDisplay(None); v=(ctypes.c_long*4)(0,0,5000,3400)
X.XChangeProperty(d,X.XDefaultRootWindow(d),X.XInternAtom(d,b'_NET_WORKAREA',0),6,32,0,v,4); X.XSync(d,0)
sys.exit(subprocess.run(sys.argv[1:]).returncode)
