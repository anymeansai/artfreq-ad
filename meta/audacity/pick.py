# picks 30 pictures/s out of the 60/s recording, measures the playhead in every one of them, writes <out>.mkv and <out>.json: pick.py <raw> <still> <out> <tracks>
# the recording loops over the 8 beats; the pass with the most even playhead is taken
import os,sys,json,subprocess as sp,numpy as np
from PIL import Image
raw,still,out,n=*sys.argv[1:4],int(sys.argv[4]); S=2; st=np.asarray(Image.open(still).convert('RGB')).astype(int); H,W=st.shape[:2]; SEC=float(os.environ.get('SEC',8*60/135))
# the clips: a grey bar with the name (100,100,100), the spectrogram under it
g=(abs(st[:,1300:1900]-100).sum(2)<8).all(1); y=np.flatnonzero(g[1:]&~g[:-1])+1; e=np.flatnonzero(g[:-1]&~g[1:])+1; bars=[(a,b) for a,b in zip(y,e) if b-a>24]
if len(bars)!=n: raise SystemExit(f'{len(bars)} clips found, {n} wanted')
r=(abs(st[bars[0][1]-10:bars[0][1]-2]-100).sum(2)<8).all(0).nonzero()[0]; right=r[r<W-10].max()+1
line=st[bars[0][1]+20]; left=282; clips=[]
for i,(a,b) in enumerate(bars):
    c=st[b:bars[i+1][0] if i+1<n else H-50,left:right]; dark=(c.max((1,2))<30)|(c.std(1).max(1)<1.5); k=len(c)
    while k and dark[k-1]: k-=1
    end=[j for j in range(40,len(c)) if c[j].std(0).max()<1.5]; k=end[0] if end else k; clips.append([float(q)/S for q in (left,b,right-left,k)])
# playhead: a line through the grey name bar; x = 280 at 0 s, 2064 (right edge) at the end
pts=[float(x.strip(',')) for x in sp.run(['ffprobe','-v','error','-select_streams','v','-show_entries','packet=pts_time','-of','csv=p=0',raw],capture_output=True,text=True).stdout.split()]
y0,h=bars[0][0]+2,bars[0][1]-bars[0][0]-4; p=sp.Popen(['ffmpeg','-v','quiet','-i',raw,'-vf',f'crop={W}:{h}:0:{y0}:exact=1','-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=sp.PIPE)
P=[]
for t in pts:
    a=np.frombuffer(p.stdout.read(W*h*3),np.uint8).reshape(h,W,3).astype(int); x=np.flatnonzero((abs(a-st[y0:y0+h]).sum(2)>30).all(0)); x=x[x>=270]
    q=np.split(x,np.flatnonzero(np.diff(x)>1)+1) if len(x) else []; P.append((q[-1][-1],len(q)) if q else (-1,0))
T=np.array(pts); X=np.array([a for a,_ in P]); G=np.array([b for _,b in P]); v=(right+2-280)/SEC; np.save(raw+'.npy',np.array([T,X,G])); N=int(SEC*30)+1      # 8 beats: 107 pictures
def one(s,e):                                                          # one time through the 8 beats: recorded pictures s..e
    bad=[]; x=X[s:e+1]; on=(x>300)&(x<2050); t0=np.median(T[s:e+1][on]-(x[on]-280)/v); pick=[]; use=s-1      # t0: when the sound is at 0.000, measured over the whole pass
    for k in range(N):
        t=t0+k/30; c=[i for i in range(use+1,e+1) if abs(T[i]-t)<=(.0185 if k else .034)]
        if not c: return 99,[f'no picture at {k}'],[],''
        c.sort(key=lambda i:(G[i]>1,abs(T[i]-t))); use=c[0]; pick.append(use)
    pos=[(max(X[i],280)-280)/v for i in pick]; err=np.array([a-k/30 for k,a in enumerate(pos)])*30; off=np.array([T[i]-t0-k/30 for k,i in enumerate(pick)])*1e3; gap=np.diff(T[s:e+1])*1e3
    step=[b-a for a,b in zip(pos,pos[1:])]; ghost=[k for k,i in enumerate(pick) if G[i]>1]
    if abs(err).max()>1.5: bad.append('playhead too far off')
    if gap.max()>25: bad.append('gap in the recording')
    if ghost: bad.append(f'ghost line at {ghost}')
    if min(step)<0: bad.append('playhead goes back')
    return 10*len(bad)+abs(err).max(),bad,pick,f'{N} pictures from {T[pick[0]]-T[0]:.2f} s; playhead against k/30: mean {err.mean():+.2f}, worst {err.min():+.2f}/{err.max():+.2f} pictures, moves in {sum(q>0 for q in step)} of {N-1} steps; picture times off by at most {abs(off).max():.0f} ms (mean {abs(off).mean():.0f}); longest gap in the recording {gap.max():.0f} ms'
cut=[i for i in range(1,len(X)) if X[i]>=270 and X[i-1]-X[i]>1000]; res=[one(s,e-1) for s,e in zip(cut,cut[1:])]
if not res: raise SystemExit('no whole pass in the recording')
for r in res: print(' ',r[3],r[1] or 'good')
score,bad,pick,_=min(res,key=lambda r:r[0]); pos=[(max(X[i],280)-280)/v for i in pick]
if bad: print('NOT GOOD'); sys.exit(3)
print('clips',clips)
sel='+'.join(f'eq(n,{i})' for i in pick)
sp.run(['ffmpeg','-v','error','-y','-i',raw,'-vf',f"select='{sel}',setpts=N/(30*TB)",'-r','30','-c:v','libx264rgb','-preset','veryfast','-qp','0','-g','30','-threads','2',out+'.mkv'],check=True)
f=int(sp.run(['ffprobe','-v','error','-count_packets','-select_streams','v','-show_entries','stream=nb_read_packets','-of','csv=p=0',out+'.mkv'],capture_output=True,text=True).stdout.strip(' ,\n'))
if f!=N: raise SystemExit(f'{f} pictures written, {N} wanted')
json.dump({'width':W//S,'height':H//S,'scale':S,'frames':N,'clip':clips[0] if n==1 else clips,'playhead':[round(280/S+a*v/S,1) for a in pos]},open(out+'.json','w'))
print('written',out+'.mkv')
