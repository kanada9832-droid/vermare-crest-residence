"""Rebuild Crest 01 from the untouched v2 master. Args: folder width samples frames (e.g. 1:510 or 1,75)."""
import bpy, math, sys, os, time
from pathlib import Path
from mathutils import Vector
from bpy_extras import anim_utils
from math import sin,cos,pi,radians
base=Path(__file__).resolve().parent
folder,width,samples,frames=sys.argv[sys.argv.index('--')+1:][:4]
s=bpy.context.scene
O=bpy.data.objects
z0=125.35
cam=s.camera=O["Camera_Hero"]
aim=O["Camera_Target"]
cam.data.dof.use_dof=False
cam.data.clip_start=.035
cam.data.clip_end=6500
for obj in (cam,cam.data,aim): obj.animation_data_clear()
s.timeline_markers.clear()
s.frame_start,s.frame_end,s.render.fps=1,520,20
for i,name in [(1,"Canal"),(86,"Crown"),(167,"Salon"),(279,"Dining"),(380,"Suite"),(461,"Bath"),(520,"Terrace")]:
    s.timeline_markers.new(name,frame=i)
def key(f,pos,target,lens):
    cam.location=pos
    aim.location=target
    cam.data.lens=lens
    for ob,attr in [(cam,"location"),(aim,"location"),(cam.data,"lens")]:
        ob.keyframe_insert(attr,frame=f)
for f,a,r,z,zh,off,lens in [
 (1,-60,310,167,84,63,30),(18,-47,286,166,86,54,30),(39,-29,246,163,92,42,30),
 (59,-11,204,157,100,31,30),(80,10,146,153,113,19,30),(98,21,91,146,124,9,30),
 (112,19,54,138,129,4.2,29),(124,11,30,131,128,1.3,28),
 (136,2,17.4,127.6,127.1,.2,26),(145,0,12.55,127.16,126.85,0,24)]:
    a=radians(a)
    key(f,(r*sin(a),-r*cos(a),z),(-off*cos(a),-off*sin(a),zh),lens)
for f,x,y,h,u,v,k,lens in [
 (155,-.34,-9.6,1.81,.42,-.8,1.48,23),(170,-1.7,-7.2,1.69,.67,-1.1,1.39,22),
 (187,-3.88,-5.24,1.55,-.34,-.99,1.27,21),(201,-4.72,-3.18,1.58,-2.16,.83,1.39,21),
 (218,-5.26,-.98,1.6,-5.15,4,1.45,22),(236,-5.36,1.54,1.63,-5.85,6.52,1.42,21),
 (253,-5.3,3.54,1.64,-6.79,6.44,1.34,20),(268,-4.87,3.83,1.58,-6.45,6.53,1.28,20),
 (286,-4.32,3.47,1.55,-4.15,6.15,1.19,21),(307,-3.9,3.35,1.59,.05,4.64,1.45,21),
 (326,-1.77,3.43,1.63,2.38,4.15,1.48,22),(346,-.04,3.55,1.6,2.93,6.08,1.28,21),
 (367,1.46,3.73,1.46,2.72,6.49,1.04,21),(386,2.95,3.43,1.53,3.46,6.39,1.21,21),
 (405,3.53,3.31,1.6,6.53,4.56,1.36,21),(423,4.98,3.47,1.63,8.35,4.41,1.37,21),
 (443,6.05,3.62,1.63,7.17,6.17,1.21,21),(462,7.38,3.17,1.56,6.67,6.14,1.19,21),
 (480,8.45,3.23,1.6,10.85,5.88,1.37,22),(497,10.48,3.46,1.66,15.8,3.14,1.5,24),
 (517,17.32,2.86,2.86,23,3.54,1.96,32)]:
    key(f,(x,y,z0+h),(u,v,z0+k),lens)
for obj in (cam,aim,cam.data):
    ad=obj.animation_data
    bag=anim_utils.action_get_channelbag_for_slot(ad.action,ad.action_slot)
    for fc in bag.fcurves:
        for pt in fc.keyframe_points:
            pt.interpolation='BEZIER'
            pt.handle_left_type=pt.handle_right_type='AUTO_CLAMPED'
        fc.update()
s.render.use_compositing=False
s.view_settings.exposure=-.43
s.render.engine='CYCLES'
s.render.use_persistent_data=True
p=bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type='CUDA'
p.refresh_devices()
for d in p.devices: d.use=(d.type=='CUDA')
s.cycles.device='CPU'
s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE'
s.cycles.denoising_use_gpu=False
s.cycles.use_adaptive_sampling=False
s.cycles.samples=int(samples)
s.cycles.max_bounces=5
s.cycles.diffuse_bounces=2
s.cycles.glossy_bounces=3
s.cycles.transmission_bounces=4
s.render.resolution_x=int(width)
s.render.resolution_y=int(width)*9//16
s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=94
s.render.film_transparent=False
if 'eevee' in sys.argv:
    s.render.engine='BLENDER_EEVEE'
    s.eevee.taa_render_samples=int(samples)
    s.eevee.shadow_pool_size='512'
    s.eevee.use_raytracing='rt' in sys.argv
    if 'rt' in sys.argv:
        s.eevee.ray_tracing_options.screen_trace_quality=0.5
        s.eevee.ray_tracing_options.resolution_scale='2'
def source(name):
    file=base/name
    exec(compile(file.read_text(encoding="utf-8-sig"),str(file),'exec'),globals())
source('skyline_v3.py')
if (base/'suite_v3.py').exists(): source('suite_v3.py')
s.frame_set(1)
s.render.filepath="//renders_v3/master/####"
if 'save' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(base/'Vermare_Crest_01.blend'),compress=True)
if ':' in frames:
    start,end=map(int,frames.split(':'))
    frames=range(start,end+1)
else: frames=list(map(int,frames.split(',')))
if 'full' in sys.argv:
    s.render.filepath=str(base/'renders_v3'/folder/'####')
    s.frame_start,s.frame_end=frames[0],frames[-1]
    s.render.use_overwrite=False
    s.render.use_placeholder=False
    bpy.ops.render.render(animation=True)
    frames=[]
for f in frames:
    path=base/'renders_v3'/folder/('%04d.jpg'%f)
    if path.exists(): continue
    t=time.perf_counter()
    s.frame_set(f)
    s.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
    print('FRAME',f,round(time.perf_counter()-t,2),flush=True)

