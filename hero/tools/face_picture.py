import numpy as np,cv2,sys
# depth -> the picture ArtFreq gets: the face as a mask, near = bright, features pulled out a little
src,out,cut,floor,boost,gam=sys.argv[1],sys.argv[2],*(float(x) for x in sys.argv[3:7])
z=np.load(src); lo,hi=np.nanmin(z),np.nanmax(z); q=np.where(np.isnan(z),lo,z)
v=np.clip((q-cut)/(hi-cut),0,1); m=(q>cut).astype(np.uint8)
n,l,st,_=cv2.connectedComponentsWithStats(m); m=(l==1+np.argmax(st[1:,4])).astype(np.float32)          # the face alone, no ears
ys,xs=np.where(m>0); cy,cx=(ys.min()+ys.max())/2,(xs.min()+xs.max())/2; H,W=z.shape; s=float(sys.argv[7])*H/(ys.max()-ys.min()); wide=float(sys.argv[8]) if len(sys.argv)>8 else 1.0; up=float(sys.argv[9]) if len(sys.argv)>9 else 0.
M=np.float32([[s*wide,0,W/2-cx*s*wide],[0,s,H*(.5-up)-cy*s]])
base=cv2.GaussianBlur(v,(0,0),38); d=v+boost*(v-base)*m; d=np.clip(d,0,1.15)/1.15; d=d**gam
d=cv2.warpAffine((floor+(1-floor)*d).astype(np.float32),M,(W,H),flags=cv2.INTER_CUBIC); a=cv2.warpAffine(m,M,(W,H)); a=np.clip((cv2.GaussianBlur(a,(0,0),1.5)-.5)/.35+.5,0,1)
cv2.imwrite(out,np.clip(d*a*255,0,255).astype(np.uint8)); ys,xs=np.where(a>.5); print(xs.min()/W,xs.max()/W,ys.min()/H,ys.max()/H)
