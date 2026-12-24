"""Alternate editorial views of Crest 01, using the very same geometry and lighting."""
from pathlib import Path
import math, sys, bpy
from mathutils import Vector
w,samples,folder=sys.argv[sys.argv.index('--')+1:]
s=bpy.context.scene
root=Path(__file__).resolve().parent
s.render.resolution_x=int(w)
s.render.resolution_y=int(w)*9//16
s.eevee.taa_render_samples=int(samples)
s.render.image_settings.quality=93
data=bpy.data.cameras.new("Stills")
cam=bpy.data.objects.new('Stills',data)
s.collection.objects.link(cam)
s.camera=cam
for name,x,y,z,u,v,lens,shift in [
    ('salon',-4.39,-5.27,1.43,1.84,-1.23,22,-.015),
    ('dining',-2.03,3.05,1.43,-5.41,5.62,19,-.021),
    ('suite',-.82,3.27,1.36,2.38,5.83,23,-.026),
    ('bath',8.73,2.92,1.23,6.45,5.67,22,.002),
    ('terrace',9.89,1.99,1.44,14.75,4.35,21,-.073)
]:
    cam.location=(x,y,125.35+z)
    cam.rotation_euler=Vector((u-x,v-y,0)).to_track_quat('-Z','Y').to_euler()
    data.lens=lens
    data.shift_y=shift
    s.render.filepath=str(root.parent/folder/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)
