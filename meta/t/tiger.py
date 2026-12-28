"""the tiger's head out of the zoo's photo, for ArtFreq: only the head, on black, its stripes and eyes strong enough to be read when it is sound"""
import cv2,numpy as np
im=cv2.imread('head.png'); h,w=im.shape[:2]; f=im.astype(np.float32)/255
P=np.int32([(150,82),(195,92),(262,170),(330,140),(420,128),(505,170),(560,108),(600,104),(618,170),(612,240),(590,290),(620,350),(650,420),(650,500),(622,580),(540,625),(455,640),(410,690),(330,708),(262,690),(215,640),(120,560),(72,490),(78,400),(105,320),(150,262),(128,150)])
m=np.zeros((h,w),np.float32); cv2.fillPoly(m,[P],1); a=cv2.GaussianBlur(m,(0,0),5); a=np.clip((a-.5)*2,0,1)
L=.20*f[...,0]+.50*f[...,1]+.30*f[...,2]; s=cv2.bilateralFilter(L,9,.12,5); loc=cv2.GaussianBlur(s,(0,0),55); G=.5+(s-loc)*2.6; G=np.clip(G,0,1); G=G*G*(3-2*G)
# whiskers are thinner than the sound can show: closed up with what is beside them
wh=(np.clip((im.min(2)/255.-cv2.GaussianBlur(im.min(2)/255.,(0,0),7)-.08)/.1,0,1)>0).astype(np.uint8)
reg=np.zeros((h,w),np.uint8); cv2.fillPoly(reg,[np.int32([(60,535),(200,535),(215,660),(60,660)])],1); cv2.fillPoly(reg,[np.int32([(450,560),(660,560),(660,700),(470,700)])],1); G=cv2.inpaint((G*255).astype(np.uint8),cv2.dilate(wh*reg,np.ones((3,3),np.uint8)),5,cv2.INPAINT_TELEA)/255.
yy,xx=np.mgrid[0:h,0:w].astype(np.float32); e=lambda cx,cy,rx,ry:np.clip((1.08-np.hypot((xx-cx)/rx,(yy-cy)/ry))/.16,0,1)
def blob(points,soft=4):
    k=np.zeros((h,w),np.float32); cv2.fillPoly(k,[np.int32(points)],1); return cv2.GaussianBlur(k,(0,0),soft)
# the eyes as in the photo, only stronger: the dark round them with its corner towards the nose, a bright eye under a straight upper lid, a pupil
for cx,cy,q in ((254,381,1),(433,395,-1)):
    r=lambda v:[(cx+q*x,cy+y) for x,y in v]
    G=G*(1-np.clip(blob(r([(-46,-14),(-20,-34),(18,-30),(40,2),(50,40),(30,34),(0,34),(-34,20)]))*1.15,0,1)); G=np.maximum(G,blob(r([(-28,-9),(-8,-15),(16,-8),(27,8),(20,21),(4,27),(-14,23),(-26,8)]),2)); G=G*(1-.95*blob(r([(-5,-14),(6,-14),(7,8),(-6,8)]),2))
    G=np.maximum(G,.95*blob(r([(-40,30),(-20,42),(6,48),(20,46),(4,58),(-22,54),(-42,42)]),3))          # the white under the eye
# the nose and the mouth
G=G*(1-np.clip(blob([(262,556),(318,566),(372,556),(366,580),(338,604),(330,640),(306,640),(298,604),(272,584)],3)*1.1,0,1)); G=np.maximum(G,.75*blob([(286,572),(318,580),(350,572),(336,592),(318,600),(300,592)],3))
G=G*(1-np.clip(blob([(318,636),(326,650),(372,656),(420,634),(424,648),(376,672),(318,664),(262,672),(214,648),(218,634),(264,656),(310,650)],3)*1.1,0,1)); G=np.maximum(G,.9*blob([(232,606),(290,612),(300,634),(262,644),(226,628)],6)); G=np.maximum(G,.9*blob([(340,634),(350,612),(410,606),(412,626),(374,644)],6))
G=np.maximum(G,.55*blob([(286,330),(352,330),(366,470),(372,540),(262,540),(272,470)],14))          # the ridge of the nose
G=np.clip(G*1.08,0,1)*a; y0,y1,x0,x1=80,712,66,658; G=np.pad(G[y0:y1,x0:x1],((14,14),(14,14))); cv2.imwrite('/home/user/artfreq-ad/meta/t/tiger.png',(G*255).astype(np.uint8)); print(G.shape); cv2.imwrite('../g/w.jpg',(G*255).astype(np.uint8))
