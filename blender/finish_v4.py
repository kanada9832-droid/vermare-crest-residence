"""Fine furnishings and physically-sized surfaces for the same penthouse master."""
from mathutils import Matrix
import json
group('Interior details')
def hide(*prefixes):
    for ob in list(O):
        if ob.name.split('.')[0] in prefixes:
            ob.hide_render=ob.hide_viewport=True
def material_texture(m,name,scale,tint=(1,1,1),strength=.46,weight=1):
    b=bsdf(m)
    nt=m.node_tree;link=nt.links.new;add=nt.nodes.new
    uv=add('ShaderNodeTexCoord');mapping=add('ShaderNodeMapping')
    link(uv.outputs['Object'],mapping.inputs[0])
    setv(mapping,'Scale',(scale,scale,scale))
    folder=base/'materials'/name
    def load(fn,short,color=False):
        file=folder/(fn+'.jpg')
        if not file.exists():file=folder/'textures'/(name+'_'+short+'_1k.jpg')
        if not file.exists():return None
        tex=add('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(file),check_existing=True)
        if not color:tex.image.colorspace_settings.name='Non-Color'
        tex.projection='BOX';tex.projection_blend=.23
        link(mapping.outputs[0],tex.inputs[0])
        return tex.outputs[0]
    diff=load('Diffuse','diff',True)
    if diff is None: return
    multiply=add('ShaderNodeMixRGB');multiply.blend_type='MULTIPLY'
    multiply.inputs[0].default_value=1
    multiply.inputs[2].default_value=(*tint,1)
    link(diff,multiply.inputs[1])
    blend=add('ShaderNodeMixRGB')
    blend.inputs[0].default_value=weight
    if b.inputs['Base Color'].is_linked:
        link(b.inputs['Base Color'].links[0].from_socket,blend.inputs[1])
    else:blend.inputs[1].default_value=b.inputs['Base Color'].default_value
    link(multiply.outputs[0],blend.inputs[2]);link(blend.outputs[0],b.inputs['Base Color'])
    normal=load('nor_gl','nor_gl')
    if normal:
        decode=add('ShaderNodeNormalMap')
        decode.space='OBJECT'
        link(normal,decode.inputs['Color']);setv(decode,'Strength',strength*.23)
        # Triplanar fabrics take their relief from the weave, preserving the large drape normals.
        bump=add('ShaderNodeBump');setv(bump,'Distance',.008 if name=='rough_linen' else .004)
        setv(bump,'Strength',strength)
        link(diff,bump.inputs['Height'])
        link(bump.outputs[0],b.inputs['Normal'])
    if name!='rough_linen':
        rough=load('Rough','rough')
        if rough:
            rem=add('ShaderNodeMapRange')
            setv(rem,'To Min',.135);setv(rem,'To Max',.63 if name=='american_walnut_veneer' else .48)
            link(rough,rem.inputs['Value']);link(rem.outputs[0],b.inputs['Roughness'])
    else:
        setv(b,'Sheen Weight',.24);setv(b,'Sheen Roughness',.76)
material_texture(wal,'american_walnut_veneer',.415,(1.02,.83,.72),.6,.83)
material_texture(stone,'marble_01',.55,(1,.9,.745),.42,.51)
material_texture(floor,'marble_01',.33,(1,.91,.808),.225,.38)
material_texture(linen,'rough_linen',1.22,(1.37,1.34,1.31),.44,.45)
material_texture(clay,'rough_linen',1.46,(1.2,.334,.114),.34,.4)
material_texture(linen2,'rough_linen',1.74,(.34,.486,.46),.5,.57)
material_texture(silt,'rough_linen',1.2,(.746,.58,.392),.48,.63)
material_texture(rug,'rough_linen',1,(.54,.41,.29),.69,.75)
noise_shader(pl,(.601,.525,.436),(.701,.628,.561),9,.00089)
noise_shader(cer,(.45,.31,.187),(.68,.543,.368),62,.002)
# Phased, scale-aware cloth. Continuous indexing lets both face and piping share a contour.
def textile(name,material,origin,fn,nx,ny,gauge=.009):
    vs=[];fs=[]
    for i in range(nx+1):
        for j in range(ny+1):
            vs.append(fn(i/nx,j/ny))
            a=i*(ny+1)+j
            if i*j:fs.append((a-ny-2,a-1,a,a-ny-1))
    ob=geom(name,vs,fs,material,*origin,smooth=True)
    t=ob.modifiers.new('Selvage','SOLIDIFY');t.thickness=gauge;t.offset=-.5
    b=ob.modifiers.new('Rolled hem','BEVEL');b.width=gauge*.41;b.segments=2
    b.limit_method='ANGLE';b.angle_limit=.83
    return ob
def drape(u,v):
    # A gentle fold over the edge of the mattress and fringed ends.
    y=(v-.5)*3.16
    x=.748*(u-.5)+.063*sin(y*2.7)+.031*sin(9*y+u)
    d=max(0,abs(y)-1.084)
    wr=.019*sin(21*u+3.3*v)+.012*sin(47*u-4*v)+.009*sin(73*u+3*sin(v*4))+.005*sin(15*u+33*v)
    z=.782+wr*.53+.008*cos(8*u-6*v)
    if d>0:
        y=(1 if y>0 else -1)*(1.084+.103*(1-math.exp(-d*19))+wr*(.8+3*d))
        z-=d*.92
    return (x,y,z)
hide('Sage cashmere','Throw hem','Fringe')
textile('Handwoven throw',linen2,(2.092,6.014,0),drape,84,108,.024)
for side in (0,1):
    for i in range(48):
        x,y,z=drape(i/47,side)
        t=cyl('Tassel',linen2,2.092+x,6.014+y,z-.058,.0037,.071+rng.random()*.018)
        t.rotation_euler.x=.14*cos(i)
        t.rotation_euler.y=.17*sin(i)
def sheet(u,v):
    x=1.89+u*1.689;y=4.933+2.155*v
    z=.735+.006*cos(46*u+7*v)+.006*sin(32*v-5*u)+.007*cos(54*u-18*v)+.003*cos(143*u+31*v)
    z+=.031*math.exp(-((u-.763-.086*sin(4*v))/.058)**2)
    return (x,y,z)
textile('Pressed linen',warm,(0,0,0),sheet,116,96,.011)
def puff(m,x,y,z,w,h,ang,tilt,thick=.28):
    def shape(u,v):
        a,b=(u-.5)*2,(v-.5)*2
        k=(1-a*a)*(1-b*b)
        wave=.006*sin(9*a+3*b)*cos(8*b)*k
        crease=.016*cos(a*23+4*b)*sin(b*31+2*a)*math.exp(-k*6)
        radial=.5*thick*max(.00001,k)**.48+.0002+wave+crease*min(1,k*14)
        return -radial,a*w*.5*(1-.094*b*b),b*h*.5*(1-.09*a*a)
    def back(u,v):
        ex,ey,ez=shape(u,v)
        return (-ex,ey,ez)
    for fn in (shape,back):
        ob=textile('Feather cushion',m,(x,y,z),fn,34,32,.012)
        ob.rotation_euler=(.041,tilt,ang)
        ob.modifiers.get("Selvage").thickness=.004
        ob.modifiers.get("Rolled hem").width=.001
hide('Fold','Pillow','Lumbar cushion','Penthouse_Terracotta_Pillows')
for side in (-1,1):
    puff(linen,3.83,6.01+.509*side,.95,1.07,.712,.02,.305,.33)
    puff(warm,3.583,6.01+.494*side,.925,1.04,.615,.024*side,.32,.265)
    puff(clay,3.33,6.01+.413*side,.948,.665,.387,.03*side,.23,.234)
puff(linen2,-2.712,-2.139,.652,.58,.566,pi,-.188)
puff(clay,-2.534,-1.774,.629,.49,.485,pi+.372,-.222)
puff(silt,-1.948,-.657,.69,.596,.578,pi*.49,.206)
puff(clay,-1.65,-.775,.617,.476,.488,pi*.56,.155)
puff(linen2,1.882,-.586,.69,.612,.602,pi*.48,.194)
def sofaThrow(u,v):
    x=1.437+.626*u+.033*sin(2*v+3*u)
    y=-.916-v*1.83
    f=.026*cos(21*u-2.24*v)+.016*sin(42*u+4*v)+.005*sin(75*u-12*v)
    z=.481+f+.015*sin(v*23)
    if y<-2.088:
        d=abs(y)-2.088
        y=-2.088-.067*(1-math.exp(-18*d))+f
        z=max(.093,z-d*.95)
    return x,y,z
textile('Linen throw',silt,(0,0,0),sofaThrow,50,68,.019)
assetCache={}
def imported(n):
    if n in assetCache:return assetCache[n]
    folder=base/'materials'/n
    path=folder/(n+'.gltf')
    if not path.exists():return []
    data=json.loads(path.read_text())
    if not all((folder/e['uri']).is_file() for e in data['buffers']+data['images']):return []
    before=set(O)
    bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=False)
    obs=[o for o in O if o not in before]
    parts=[(o.data,o.matrix_world.copy(),list(o.bound_box)) for o in obs if o.type=='MESH']
    for ob in obs:bpy.data.objects.remove(ob,do_unlink=True)
    coords=[matrix @ Vector(v) for mesh,matrix,bounds in parts for v in bounds]
    lo=Vector([min(p[k] for p in coords) for k in range(3)])
    hi=Vector([max(p[k] for p in coords) for k in range(3)])
    center=(lo+hi)*.5;center.z=lo.z
    assetCache[n]=(parts,center,hi-lo)
    print('IMPORTED',n,hi-lo,flush=True)
    return assetCache[n]
def prop(n,x,y,z,height=0,angle=0,width=None):
    info=imported(n)
    if not info:return False
    parts,center,dims=info
    scale=height/dims.z if height else width/max(dims.x,dims.y)
    mat=Matrix.Translation((x,y,z0+z))@Matrix.Rotation(angle,4,'Z')@Matrix.Scale(scale,4)@Matrix.Translation(-center)
    for mesh,matrix,bounds in parts:
        new=O.new(n,mesh);room.objects.link(new)
        new.matrix_world=mat@matrix
    return True
# Furnish the actual rooms. Linked copies share UVs and texture memory.
prop('potted_plant_02',3.981,-.77,.02,1.83,.41)
prop('potted_plant_01',-3.74,.56,.02,1.56)
prop('potted_plant_02',-.4,6.866,.02,1.724,1.16)
prop('potted_plant_01',9.765,7.935,.025,1.717,.7)
prop('potted_plant_02',12.15,7.17,.022,1.72,.3)
prop('potted_plant_01',14.88,.46,.022,1.901,.6)
prop('potted_plant_02',-7.03,8.36,.018,1.676,1.35)
prop('potted_plant_01',-7.95,7.96,.018,1.245,.84)
if imported('dining_chair_02'):
    hide('Chair back','Post','Leg','Seat')
    for i in range(5):
        a=2*pi*i/5+.27
        prop('dining_chair_02',-3.78-1.11*sin(a),5.98+1.11*cos(a),.024,.892,a)
prop('modern_arm_chair_01',2.93,-3.81,.024,.914,-2.28)
if imported('lemon'):
    hide('Citrus')
    for j in range(7):
        a=j*2.38
        prop('lemon' if j%3 or not imported('food_lime_01') else 'food_lime_01',-6.339+.091*sin(a),4.592+.088*cos(a),1.051+.015*j,.093,a)
prop('tea_set_01',.68,-2.2,.463,angle=.66,width=.644)
prop('jug_01',-8.51,5.93,.978,.286)
prop('potted_plant_04',-6.379,6.392,1.018,.344,.57)
prop('wicker_basket_01',5.166,5.021,.026,.161)
prop('decorative_book_set_01',-2.59,1.49,1.43,angle=-.21,width=.672)


# Small objects carry a directional shadow as well as a local contact shadow.
for lamp in bpy.data.lights:
    if lamp.name.startswith('Softbox'):
        lamp.energy*=.84
        if lamp.energy>95:lamp.use_shadow=True
def contact(m):
    if not m or not m.node_tree or m.name.startswith('Creek'):return
    b=bsdf(m)
    if not b:return
    nt=m.node_tree;link=nt.links.new;add=nt.nodes.new
    ao=add('ShaderNodeAmbientOcclusion')
    setv(ao,'Distance',.33)
    ao.samples=6
    mix=add('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=.67
    prior=b.inputs['Base Color']
    if prior.is_linked:link(prior.links[0].from_socket,mix.inputs[1])
    else:mix.inputs[1].default_value=prior.default_value
    link(ao.outputs['Color'],mix.inputs[2])
    link(mix.outputs[0],prior)
for name in ['Mat_American_Walnut','Mat_Travertine_Honed','Mat_Limewash_Plaster','Mat_Travertine_Floor','Mat_Terracotta_Linen','Mat_Ivory_Linen','Ivory','Sandstone','Sage wool','Sisal','Mat_Ceramic_Vessel']:
    contact(M.get(name))
# Low-profile rug in three tones with inset stitched border.
for perimeter in (.0,.051,.079):
    for sign in (-1,1):
        box("Stitching",rug,-.3+sign*(3.401-perimeter),-1.7,.064,.013,4.428-2*perimeter,.003)
        box("Stitching",rug,-.3,-1.7+sign*(2.218-perimeter),.064,6.804-2*perimeter,.013,.003)
for y in (-4.019,.617):
    for j in range(108):
        box("Fringe",silt,-3.69+j*.063,y,.049,.043,.115+rng.random()*.071,.009,.002,.07)
# A reading lamp, fluted ceramic side table and a small stack of journals.
cyl("Base",dark,3.756,-3.122,.027,.221,.053)
cyl("Tube",brz,3.756,-3.122,.06,.017,1.584)
turn("Lamp shade",linen,3.756,-3.122,1.369,[(.319,0),(.322,.012),(.225,.399),(.217,.397),(.306,.012)])
cyl("Shade edge",brz,3.756,-3.122,1.377,.328,.012)
cyl("Opal bulb",bulb,3.756,-3.122,1.351,.121,.137)
area(3.75,-3.12,1.34,26,.42,(1,.56,.27))
turn("Table side",cafe,2.744,-2.36,.025,[(.23,0),(.24,.09),(.15,.38),(.23,.529),(.245,.535)])
cyl("Top",wal,2.744,-2.36,.553,.286,.031)
books(2.744,-2.36,.586)
# Stainless espresso machine with a warming shelf, a tray, cups and coffee.
def cup(x,y,z):
    turn("Cup",warm,x,y,z,[(.031,0),(.035,.005),(.046,.068),(.044,.075),(.041,.074),(.04,.055),(.03,.018)])
    cyl("Espresso",cafe,x,y,z+.055,.039,.004)
    for i in range(11):
        a=pi*(i/10-.5)
        ball(warm,x+.04+.023*cos(a),y,z+.037+.023*sin(a),.012,.011,.012)
box("Coffee machine",noir,-8.634,4.622,1.193,.365,.429,.435,.048)
box("Steel face",dark,-8.433,4.622,1.189,.031,.398,.387,.019)
box("Tray",brz,-8.36,4.622,.999,.211,.395,.039)
box("Fascia",brz,-8.375,4.622,1.31,.119,.401,.171,.021)
for i in (-1,1):
    y=4.622+i*.094
    cyl("Nozzle",noir,-8.351,y,1.17,.032,.069)
    cyl("Switch",dark,-8.314,y,1.32,.031,.02).rotation_euler.y=pi/2
    cup(-8.341,y,1.021)
for i in range(3):
    y=5.809+.167*i
    cyl("Oak grinder",wal,-6.788,y,1.019,.05,.123+.04*i)
    cyl("Cap",brz,-6.788,y,1.145+.04*i,.052,.025)
# Complete place settings with brass cutlery and hand-blown tumblers.
for i in range(5):
    a=2*pi*i/5+.27
    def where(r,t):return -3.78-r*sin(a)+t*cos(a),5.98+r*cos(a)+t*sin(a)
    for side in (-1,1):
        box("Flatware",brz,*where(.699,.171*side),.843,.013,.19,.012,.005,a)
        box("Flatware",brz,*where(.609,.171*side),.843,.027,.078,.01,.004,a)
    x,y=where(.481,.141)
    cyl("Saucer",stone,x,y,.834,.082,.018)
    cup(x,y,.852)
    if i in (0,2,3):
        prop('croissant',*where(.711,0),.871,angle=a+.21,width=.178)
# Pressed glass perfume, pump bottles, eucalyptus and an oak bath tray.
amber=finish("Amber glass",(.16,.049,.009),.217,.26)
def bottle(x,y,z,h,m):
    r=.19*h
    turn("Lotion",m,x,y,z,[(r*.86,0),(r,.02),(r,.68*h),(r*.89,.73*h),(r*.5,.76*h),(r*.45,.8*h)])
    cyl("Label",warm,x,y,z+.22*h,r+.001,.27*h)
    cyl("Bottle top",dark,x,y,z+.8*h,r*.51,.15*h)
    box("Pump",brz,x+.017,y,z+h*.97,.047,.01,.014)
for j in range(3):bottle(5.117,5.021-.121*j,.867,.226+.031*j,[amber,brz,cer][j])
for j in range(2):bottle(6.76,6.171+.127*j,.813,.236-.069*j,[amber,cer][j])
cyl("Bath mat",rug,7.115,4.673,.044,.948,.027,.348)
for i in range(3):
    box("Trim",silt,8.489,5.107,.653+i*.099,.401,.326,.011)
# Cabinetwork details, a bedside clock and a copy of the penthouse folio.
box("Clock",dark,3.781,4.686,.681,.194,.115,.175,.038)
cyl("Face",warm,3.781,4.625,.681,.077,.009).rotation_euler.x=pi/2
for t in (.462,-1.87):
    box("Hand",noir,3.781+.022*sin(t),4.61,.681+.022*cos(t),.004,.003,.053).rotation_euler.y=t
for i in range(3):
    box("Page block",warm,1.11,5.709,.571+i*.058,.307,.234,.039,.003,.18*i)
# Mirror spacing keeps the two bronze frames separate in close-ups.
for mirror in [ob for ob in bpy.data.objects if ob.name.split('.')[0]=='Mirror']:
    mirror.scale.y=.804

