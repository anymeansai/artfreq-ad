# sets the window up and films it: film.py <work folder> <raw film> <still.png or -> <track> [<track 2>]
import sys,os,subprocess as sp,time,json
from au import Au
from repaint import Repaint
W,raw,still=sys.argv[1:4]; tracks=sys.argv[4:]; WP,HP=1040,int(os.environ.get('HEIGHT','780')); S=2; disp=os.environ['DISPLAY']
xd=lambda *a: sp.run(['xdotool',*map(str,a)],capture_output=True,text=True,check=True).stdout
xd('mousemove',WP*S+150,HP*S+150)                                   # the pointer stays outside: no tooltips
win=xd('search','--onlyvisible','--name','^Audacity$').split()[-1]
a=Au()
def do(c):
    r=a(c)
    if 'finished: OK' not in r: raise SystemExit(f'{c}: {r}')
    return r
xd('windowmove',win,0,0); time.sleep(.5)
g=dict(l.split('=') for l in xd('getwindowgeometry','--shell',win).split()); left,top=int(g['X'])//2,int(g['Y'])//2      # the frame the window manager draws (xdotool counts it twice)
xd('windowsize',win,WP*S-2*left,HP*S-top-left); time.sleep(.5)
for c in ('TimeSignature','Snapping','Selection','Transcription','Time'): do(f'Show{c}TB')      # View > Toolbars: the row at the bottom goes
for t in tracks: do(f'Import2: Filename="{t}"')                    # the clips are called like the files: Beat + ArtFreq, Beat + ArtFreq FX
for i,t in enumerate(tracks): do(f'SelectTracks: Track={i} TrackCount=1 Mode=Set'); do(f'SetTrackStatus: Name="{os.path.basename(t)[:-4].split(" + ")[1]}"')     # the panel on the left has room for 12 letters
do('SetProject: Name="beat"')
if len(tracks)==2: do('SelectTracks: Track=0 TrackCount=1 Mode=Set'); do('SetTrackAudio: Solo=1')      # only the first one is heard
time.sleep(1)
b=[x for x in json.loads(do('GetInfo: Type=Boxes').rsplit('BatchCommand',1)[0]) if x.get('label')=='Track Panel'][0]['box']; room=b[3]-b[1]+1
time.sleep(1)
do('SelectAll'); do('SetPlayRegionToSelection'); do('ZoomSel')                                      # View > Zoom > Zoom to Selection: the clip is as wide as the track area
gap=int(os.environ.get('GAP','4'))
for i in range(len(tracks)): do(f'SelectTracks: Track={i} TrackCount=1 Mode=Set'); do(f'SetTrackVisuals: Height={(room-gap)//len(tracks)}')
do('SelectNone'); do('CursProjectStart')
if os.environ.get('LOOP','1')=='1': do('TogglePlayRegion')            # Transport > Looping: the 8 beats go round, so every pass after the first starts at 0 while it is playing
for i in range(len(tracks)-1): do('PrevTrack')                       # the first track has the focus
time.sleep(1.5)
grab=['ffmpeg','-v','error','-y','-f','x11grab','-draw_mouse','0','-video_size',f'{WP*S}x{HP*S}']
if still!='-': sp.run([*grab,'-i',disp,'-frames:v','1',still],check=True)
if raw=='-': sys.exit()
p=sp.Popen([*grab,'-framerate','60','-thread_queue_size','64','-use_wallclock_as_timestamps','1','-i',disp,'-t',os.environ.get('SECONDS_',str(3+4*float(os.environ['SEC']))),'-fps_mode','passthrough','-c:v','libx264rgb','-preset','ultrafast','-qp','0','-threads','3',raw])
time.sleep(1.2); r=Repaint(win,280-left,2062-left,276-top,HP*S-46-top,float(os.environ['SEC'])); xd('key','space'); r.start()              # the space bar plays, as for everybody
if p.wait(): raise SystemExit('the recording failed')
