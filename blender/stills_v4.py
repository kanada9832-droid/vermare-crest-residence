"""Alternate editorial views of Crest 01, using the very same geometry and lighting."""
from pathlib import Path
import math, sys, bpy
from mathutils import Vector
w,samples,folder=sys.argv[sys.argv.index('--')+1:][:3]
choose=sys.argv[sys.argv.index('--')+4:]
s=bpy.context.scene
root=Path(__file__).resolve().parent
s.render.resolution_x=int(w)
s.render.resolution_y=int(w)*9//16
s.eevee.taa_render_samples=int(samples)
s.render.image_settings.quality=95
if 'cycles' in choose:
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=int(samples)
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.denoising_use_gpu=False
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.09
    s.cycles.adaptive_min_samples=3
    s.cycles.max_bounces=6
    s.cycles.transmission_bounces=5
    # Keep the low-iron balcony glazing clear at oblique angles in the editorial views.
    nt=bpy.data.materials['Mat_Clear_Glass'].node_tree
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    shader=out.inputs[0].links[0].from_socket
    glass=nt.nodes.new("ShaderNodeBsdfTransparent")
    mix=nt.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value=.78
    nt.links.new(shader,mix.inputs[1]);nt.links.new(glass.outputs[0],mix.inputs[2])
    nt.links.new(mix.outputs[0],out.inputs[0])
    s.cycles.diffuse_bounces=3
    s.cycles.glossy_bounces=2
    s.cycles.sample_clamp_indirect=3.0
    s.render.use_persistent_data=True
    s.view_settings.exposure=-.69
    for m in bpy.data.materials:
        if not m.node_tree:continue
        for n in m.node_tree.nodes:
            if n.type=='AMBIENT_OCCLUSION':
                for link in list(n.outputs[0].links):
                    link.to_node.inputs[0].default_value=0.0
                    m.node_tree.links.remove(link)

# Keep the horizontal deck normal independent of the vertical stone fascia.
deck=bpy.data.objects['Crown_Sky_Terrace_Deck']
for face in deck.data.polygons:face.use_smooth=False
# A separate 8 mm paving layer eliminates the coincident roof faces in Cycles.
bpy.ops.mesh.primitive_cylinder_add(vertices=144,radius=1,depth=.008,location=(0,0,125.355))
paving=bpy.context.object
paving.scale=(18.24,12.24,1)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
paving.data.materials.append(bpy.data.materials['Mat_Travertine_Floor'])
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
    if choose and name not in choose and 'all' not in choose:continue
    cam.location=(x,y,125.35+z)
    cam.rotation_euler=Vector((u-x,v-y,0)).to_track_quat('-Z','Y').to_euler()
    data.lens=lens
    data.shift_y=shift
    s.render.filepath=str(root.parent/folder/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)






