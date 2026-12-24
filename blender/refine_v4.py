"""Detail and light the V3 master without resampling the camera path."""
import bpy,bmesh,math,random,sys,os
from math import sin,cos,pi,radians
from mathutils import Vector
from pathlib import Path
base=Path(__file__).resolve().parent
s=bpy.context.scene
O=bpy.data.objects
z0=125.35
rng=random.Random(2862)
def part(file,until=None):
    raw=(base/file).read_text(encoding="utf-8-sig")
    exec(compile(raw.split(until)[0] if until else raw,str(base/file),'exec'),globals())
part('suite_v3.py','# Open the actual')
folder,width,samples,frames=sys.argv[sys.argv.index('--')+1:][:4]
s.render.resolution_x=int(width)
s.render.resolution_y=int(width)*9//16
s.eevee.taa_render_samples=int(samples)
s.eevee.use_fast_gi=True
s.eevee.fast_gi_method='AMBIENT_OCCLUSION_ONLY'
s.eevee.fast_gi_distance=2.1
s.eevee.fast_gi_quality=.55
s.eevee.fast_gi_ray_count=3
s.eevee.fast_gi_step_count=8
s.eevee.shadow_pool_size='512'
s.eevee.shadow_resolution_scale=.7
s.render.image_settings.quality=96
s.view_settings.exposure=-.56
s.render.use_overwrite=False
s.render.filepath="//renders_v4/master/####"
def bsdf(m):
    return next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
def setv(node,key,val):
    node.inputs[key].default_value=val
def noise_shader(m,rgb1,rgb2,scale,bump=0):
    b=bsdf(m)
    nt=m.node_tree
    add=nt.nodes.new;link=nt.links.new
    uv=add('ShaderNodeTexCoord')
    n=add('ShaderNodeTexNoise')
    link(uv.outputs['Object'],n.inputs[0]);setv(n,'Scale',scale)
    setv(n,'Detail',4.5);setv(n,'Roughness',.69)
    ramp=add('ShaderNodeValToRGB')
    for el,col,pos in zip(ramp.color_ramp.elements,[rgb1,rgb2],[.29,.71]):
        el.position=pos;el.color=(*col,1)
    link(n.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],b.inputs['Base Color'])
    if bump:
        h=add('ShaderNodeBump')
        setv(h,'Strength',.34);setv(h,'Distance',bump)
        link(n.outputs[0],h.inputs['Height']);link(h.outputs[0],b.inputs['Normal'])
# Warm, hazy waterfront beyond the clear foreground. Procedural window mullions stay in world space.
def windows(m,tone,bright,emission,spacing):
    nt=m.node_tree
    b=bsdf(m); add=nt.nodes.new;link=nt.links.new
    uv=add('ShaderNodeNewGeometry');xyz=add('ShaderNodeSeparateXYZ')
    link(uv.outputs['Position'],xyz.inputs[0])
    sumxy=add('ShaderNodeMath');sumxy.operation='ADD'
    for i in (0,1):link(xyz.outputs[i],sumxy.inputs[i])
    grid=add('ShaderNodeCombineXYZ')
    link(sumxy.outputs[0],grid.inputs[0]);link(xyz.outputs[2],grid.inputs[1])
    tile=add('ShaderNodeTexBrick')
    setv(tile,'Scale',1);setv(tile,'Brick Width',spacing);setv(tile,'Row Height',3.35)
    setv(tile,'Mortar Size',.058);setv(tile,'Mortar Smooth',.03)
    setv(tile,'Color1',(*tone,1));setv(tile,'Color2',(*bright,1));setv(tile,'Mortar',(.38,.302,.23,1))
    tile.offset=0
    link(grid.outputs[0],tile.inputs[0]);link(tile.outputs[0],b.inputs['Base Color'])
    # Offset the lit windows independently of the daylight reflections.
    illumination=add('ShaderNodeTexBrick');illumination.offset=0
    link(grid.outputs[0],illumination.inputs[0])
    for key,val in [('Scale',1),('Brick Width',spacing),('Row Height',3.35),('Mortar Size',.23),
        ('Color1',(0,0,0,1)),('Color2',(1,1,1,1)),('Mortar',(0,0,0,1))]:setv(illumination,key,val)
    remap=add('ShaderNodeMapRange');setv(remap,'From Min',.881);setv(remap,'To Max',emission)
    link(illumination.outputs[0],remap.inputs['Value'])
    setv(b,'Emission Color',(1,.51,.18,1))
    link(remap.outputs[0],b.inputs['Emission Strength'])
    setv(b,'Roughness',.235)
    setv(b,'Metallic',.57)
for i,n in enumerate(['Canal blue','Cool steel','Warm glass','Pale silver']):
    windows(M['Creek · '+n],(.032,.086,.129),(.15+i*.039,.19+i*.034,.223+i*.03),.73,2.1+.36*i)
windows(M['Mat_Tower_Glass'],(.009,.049,.094),(.04,.116,.17),1.75,2.95)
windows(M['Mat_City_Glass_Tower'],(.041,.096,.142),(.117,.181,.206),.64,1.63)
for i in range(3):
    m=M['Creek · Haze '+str(i)]
    b=bsdf(m)
    setv(b,'Emission Color',(.815,.719,.615,1));setv(b,'Emission Strength',.65)
    setv(b,'Base Color',(.14,.155,.171,1))
# Introduce cooler sky fill and a peach sun on the eastern horizon.
world=s.world.node_tree
add=world.nodes.new;link=world.links.new
coord=next(n for n in world.nodes if n.type=='TEX_COORD')
sky=next(n for n in world.nodes if n.type=='TEX_SKY')
sky.sun_disc=False
sky.sun_elevation=.11
sky.aerosol_density=1.6
bg=next(n for n in world.nodes if n.type=='BACKGROUND')
original=bg.inputs['Color'].links[0].from_socket
v=add('ShaderNodeVectorMath');v.operation='DOT_PRODUCT'
link(coord.outputs['Generated'],v.inputs[0])
v.inputs[1].default_value=Vector((.571,.82,.078)).normalized()
r=add('ShaderNodeMapRange')
setv(r,'From Min',.61);setv(r,'From Max',1)
link(v.outputs['Value'],r.inputs[0])
h=add('ShaderNodeMath');h.operation='POWER'
link(r.outputs[0],h.inputs[0]);h.inputs[1].default_value=5
mix=add('ShaderNodeMixRGB');mix.blend_type='ADD'
link(h.outputs[0],mix.inputs[0]);link(original,mix.inputs[1])
mix.inputs[2].default_value=(8,3.8,1.2,1)
link(mix.outputs[0],bg.inputs['Color'])
# Ripple normals over the water, with a shallower broad wave and wind ripples.
water=M['Mat_Canal_Water'];nt=water.node_tree
b=bsdf(water);add=nt.nodes.new;link=nt.links.new
uv=add('ShaderNodeTexCoord')
mapping=add('ShaderNodeMapping')
setv(mapping,'Scale',(.9,3.8,1))
link(uv.outputs['Object'],mapping.inputs['Vector'])
prior=None
for scale,dist in [(1.4,.039),(9.5,.008)]:
    wave=add('ShaderNodeTexNoise')
    link(mapping.outputs[0],wave.inputs[0]);setv(wave,'Scale',scale);setv(wave,'Detail',2.2)
    bump=add('ShaderNodeBump')
    link(wave.outputs[0],bump.inputs['Height']);setv(bump,'Distance',dist);setv(bump,'Strength',.52)
    if prior:link(prior,bump.inputs['Normal'])
    prior=bump.outputs[0]
link(prior,b.inputs['Normal'])
group("Creek details")
# Air-conditioning enclosures, parapets, rooftop lift rooms and communication masts.
def cityBoxes(boxes,mat,name):
    vs=[];fs=[]
    for x,y,z,w,d,h in boxes:
        j=len(vs)
        vs.extend((x+w*i*.5,y+d*t*.5,z+h*k) for k in (0,1) for i,t in [(-1,-1),(1,-1),(1,1),(-1,1)])
        for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            fs.append(tuple(j+i for i in face))
    if vs:geom(name,vs,fs,mat,0,0,-z0)
caps=[];details=[];masts=[]
for ob in list(bpy.data.collections["Creek • skyline"].objects):
    verts=ob.data.vertices
    for i in range(0,len(verts),8):
        x1,y1,h=verts[i].co
        x2,y2,top=verts[i+6].co
        if h>6 or top<22 or x2-x1<8:continue
        x=(x1+x2)/2;y=(y1+y2)/2
        upper=top
        for offset in range(1,4):
            if i+8*offset+6>=len(verts):break
            q=verts[i+8*offset]
            if abs(q.co.z-upper+.1)>.05:break
            upper=verts[i+8*offset+6].co.z
        h=upper
        for k in range(rng.randint(1,4)):
            dx=rng.uniform(-.135,.135)*(x2-x1);dy=rng.uniform(-.105,.105)*(y2-y1)
            caps.append((x+dx,y+dy,h,3.5,2.41,1.3))
            details.append((x+dx,y+dy,h+1.3,2.81,1.89,.45))
        if rng.random()<.54:
            masts.append((x-1.6,y,h,.23,.23,rng.uniform(3.2,12.7)))
cityBoxes(caps,stone,'Rooftop plant');cityBoxes(details,dark,'Condensers');cityBoxes(masts,brz,'Aerials')
# Small-scale features along the road and on nearby rooftops improve parallax.
def bridge(t,lane):
    angle=math.atan2(-48+26*pi*cos(t*pi),325)
    return (-215+325*t-lane*sin(angle),178-48*t+26*sin(t*pi)+lane*cos(angle),4.4+12.8*sin(t*pi)-z0,angle)
red=finish('Taillights',(.96,.036,.009),.22,.16,2)
for i in range(32):
    for lane in (-3.61,3.61):
        x,y,z,a=bridge((i+.5)/32,lane)
        box("Lane",warm,x,y,z+.04,3.44,.15,.043,0,a).rotation_euler.y=-.119*cos((i+.5)*pi/32)
for lane in (-5.45,-1.89,1.86,5.59):
    for i in range(5):
        t=(.08+.197*i+rng.uniform(-.041,.051))
        x,y,z,a=bridge(t,lane)
        paint=rng.choice([noir,dark,warm,warm,brass])
        box("Car",paint,x,y,z+.62,4.76,1.86,.836,.218,a)
        box("Cabin",noir,x,y,z+1.084,2.745,1.74,.698,.29,a)
        box("Roof",paint,x,y,z+1.429,2.03,1.61,.086,.039,a)
        for end in (-1,1):
            m=bulb if end*lane<0 else red
            for sign in (-1,1):
                u=2.36*end;v=.543*sign
                box("Tail",m,x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+.78,.114,.438,.194,.04,a)
# Horizontal rings, louvers, and rooftop parapet edges.
for ob in list(bpy.data.collections["Creek • skyline"].objects):
    if ob.name in ('Central','Northern shore','Southern shore'):continue
    for v in ob.data.vertices:
        if v.co.z>10 and abs(v.co.x)>960:v.co.z*=.88
if (base/'finish_v4.py').exists() and 'outer' not in sys.argv:part('finish_v4.py')
if 'save' in sys.argv:
    s.frame_set(1)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(base/'Vermare_Crest_01_Detail.blend'),compress=True)
if ':' in frames:
    s.frame_start,s.frame_end=map(int,frames.split(':'))
    s.render.filepath=str(base/'renders_v4'/folder/'####')
    bpy.ops.render.render(animation=True)
else:
    for f in map(int,frames.split(',')):
        s.frame_set(f)
        s.render.filepath=str(base/'renders_v4'/folder/('%04d.jpg'%f))
        bpy.ops.render.render(write_still=True)

