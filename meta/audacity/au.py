import os,sys,time
class Au:
    def __init__(s):
        # opened without waiting, so that a silent Audacity gives an error and not a standstill
        p='/tmp/audacity_script_pipe.%s.'+str(os.getuid()); r=os.open(p%'from',os.O_RDONLY|os.O_NONBLOCK)
        for i in range(200):
            try: w=os.open(p%'to',os.O_WRONLY|os.O_NONBLOCK); break
            except OSError: time.sleep(.05)
        else: raise SystemExit('Audacity does not answer')
        os.set_blocking(r,True); os.set_blocking(w,True); s.w=os.fdopen(w,'w'); s.r=os.fdopen(r)
    def __call__(s,c):
        s.w.write(c+'\n'); s.w.flush(); o=''
        while True:
            l=s.r.readline()
            if l in ('\n',''):
                if o or l=='': break
                continue
            o+=l
        return o
if __name__=='__main__':
    a=Au()
    for c in sys.argv[1:]: print(">",c,flush=True); print(a(c),flush=True)
