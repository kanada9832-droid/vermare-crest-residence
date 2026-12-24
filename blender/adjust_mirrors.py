import bpy,sys
from pathlib import Path
base=Path(__file__).resolve().parent
s=bpy.context.scene
# Mirror spacing keeps the two bronze frames separate in close-ups.
for mirror in [ob for ob in bpy.data.objects if ob.name.split('.')[0]=='Mirror']:
    mirror.scale.y=.804

if 'save' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(base/'Vermare_Crest_01_Detail.blend'),compress=True)
else:
    s.frame_start,s.frame_end=432,477
    s.render.filepath=str(base/'renders_v4'/'mirror'/'####')
    s.render.use_overwrite=True
    bpy.ops.render.render(animation=True)
