import sys,os,bpy; sys.path.insert(0,'hero/scene'); import rig
from mathutils import Vector
name,out,scale,spp=sys.argv[1:5]; cam=[float(v) for v in sys.argv[5].split(',')]
bpy.ops.wm.open_mainfile(filepath='hero/saved/models/artfreq-window.blend'); sc=bpy.context.scene; T='tex/'+name
L=lambda p,cs='sRGB':(lambda i:(setattr(i.colorspace_settings,'name',cs),i)[1])(bpy.data.images.load(p))
e,m,s=L(T+'-emit.png'),L(T+'-mat.png','Non-Color'),L(T+'-screen.png')
for k in ('panel','plate'):
    n=bpy.data.materials[k].node_tree.nodes; n['emit'].image=e; n['mat'].image=m
bpy.data.materials['screen'].node_tree.nodes['picture'].image=s
bpy.data.materials['screen'].node_tree.nodes['power'].outputs[0].default_value=1.25
import numpy as np
for o in bpy.data.objects:                       # the Text page has other buttons than the model's Layers page: the real picture lies on the bare plate there
    if o.name.startswith(('key-i-','key-k','key-smooth')): o.hide_render=True
i=bpy.data.images['sockets']; w,h=i.size; a=np.empty(w*h*4,np.float32); i.pixels.foreach_get(a); a=a.reshape(h,w,4); a[:,int(w*845/1120):][int(h*(1-600/720)):int(h*(1-100/720))]=0; i.pixels.foreach_set(a.ravel()); i.update()
c=sc.camera; x,y,z,tx,ty,tz,lens,fs=cam[:8]; c.animation_data_clear(); c.data.animation_data_clear(); c.location=(x,y,z); rig.aim(c,(tx,ty,tz),cam[8] if len(cam)>8 else 0); c.data.lens=lens; c.data.dof.use_dof=True; c.data.dof.aperture_fstop=fs; c.data.dof.focus_object=None; c.data.dof.focus_distance=(Vector((tx,ty,tz))-c.location).length
r=sc.render; r.resolution_x,r.resolution_y=1080,1920; r.resolution_percentage=int(float(scale)*100); sc.cycles.samples=int(spp); sc.cycles.adaptive_min_samples=min(9,int(spp)); r.use_motion_blur=False; r.threads_mode='FIXED'; r.threads=2
r.image_settings.file_format='PNG'; r.image_settings.color_depth='8'; r.filepath=out; bpy.ops.render.render(write_still=True)
