"""Validate the packed master and camera path without rendering a second time."""
import bpy,math
from mathutils import Vector
s=bpy.context.scene
d=bpy.context.evaluated_depsgraph_get()
external=[im.name for im in bpy.data.images if im.source=='FILE' and im.filepath and not im.packed_file]
print('External image files',external)
print('Embedded images',sum(1 for im in bpy.data.images if im.packed_file))
print('Camera',s.camera.name, s.frame_start,s.frame_end,s.render.fps)
assert not external and s.camera.name=='Camera_Hero'
last=None
max_turn=(0,0)
closest=(100,'',0)
obstructions=[]
for i in range(1,521):
    s.frame_set(i)
    cam=s.camera.matrix_world.copy()
    view=(cam.to_quaternion() @ Vector((0,0,-1))).normalized()
    if last is not None:max_turn=max(max_turn,(math.degrees(last.angle(view)),i))
    last=view
    if i<113:continue
    for v in [(0,0,-1),(-.71,0,-1),(.71,0,-1),(0,.3,-1),(0,-.3,-1)]:
        direction=(cam.to_quaternion() @ Vector(v)).normalized()
        ok,p,_,_,obj,_=s.ray_cast(d,cam.translation,direction,distance=.65)
        if ok:
            dist=(p-cam.translation).length
            closest=min(closest,(dist,obj.name,i))
            if dist<.075:obstructions.append((i,obj.name))
print('Fastest turn in degrees, frame',max_turn)
print('Closest object in metres, name, frame',closest)
print('Obstructions under 7.5 cm',obstructions[:8],len(obstructions))
assert not obstructions

