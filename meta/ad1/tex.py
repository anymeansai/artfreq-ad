# one filmed picture of the window -> what its lit parts are, what its metal is, what is on its screen (as hero/tools/prep_tex.py)
import sys,cv2,numpy as np
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def maps(im,name,knobs=True):
    S=im.shape[1]/1120; f=im.astype(np.float32)/255; mx,mn=f.max(2),f.min(2); sat=(mx-mn)/np.maximum(mx,1e-3); lit=np.clip(ss(.30,.50,mx)+ss(.45,.7,sat)*ss(.18,.4,mx),0,1); well=1-ss(.036,.062,mx)
    yy,xx=np.mgrid[0:f.shape[0],0:f.shape[1]].astype(np.float32)/S
    for cx in (62,142,222): k=1-ss(24.5,26.5,np.hypot(xx-cx,yy-661.5)); lit*=1-k; well*=1-k
    o='tex/'+name; cv2.imwrite(o+'-emit.png',f*lit[...,None]*255); cv2.imwrite(o+'-mat.png',np.stack([0*lit,well,lit],2)*255); cv2.imwrite(o+'-screen.png',im[int(108*S):int(604*S),int(4*S):int(828*S)])
if __name__=='__main__':
    for take,n,name in (a.split(':') for a in sys.argv[1:]):
        c=cv2.VideoCapture(f'takes/{take}.mkv'); c.set(1,int(n)); maps(c.read()[1],name)
