"""Furnished north wing. World units are metres, Z is relative to the salon floor."""
import bmesh
M=bpy.data.materials
wal,brz,dark,stone,floor,linen,clay,cer,leaf,pl,lit,blk,ceil,brass = [M["Mat_"+n] for n in
    ["American_Walnut","Champagne_Bronze","Dark_Bronze","Travertine_Honed","Travertine_Floor",
     "Ivory_Linen","Terracotta_Linen","Ceramic_Vessel","Olive_Leaf","Limewash_Plaster",
     "Warm_Interior_Glow","Shadow_Gap_Black","Ceiling_Plaster","Warm_Bronze_Trim"]]
def finish(name,rgb,rough=.63,metal=0,glow=0):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    b=m.node_tree.nodes.get("Principled BSDF")
    for ch,val in [('Base Color',(*rgb,1)),('Roughness',rough),('Metallic',metal),('Emission Color',(*rgb,1)),('Emission Strength',glow)]:
        b.inputs[ch].default_value=val
    return m
bronzeMirror=finish("Smoked bronze mirror",(.31,.28,.234),.15,.94)
rug=finish("Sisal",(.38,.275,.19),.94)
linen2=finish("Sage wool",(.125,.164,.124),.94)
cafe=finish("Saddle leather",(.25,.095,.046),.5)
noir=finish("Blackened steel",(.029,.031,.028),.25,.78)
bulb=finish("Opaline glass",(1,.65,.32),.34,0,3.8)
warm=finish("Ivory",(.84,.805,.71),.58)
silt=finish("Sandstone",(.50,.36,.25),.57)
def group(name):
    global room
    room=bpy.data.collections.new('01 • '+name)
    s.collection.children.link(room)
def geom(name,vs,fs,m,x,y,z,bevel=0,angle=0,smooth=False):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vs,[],fs)
    mesh.materials.append(m)
    mesh.update()
    ob=O.new(name,mesh)
    ob.location=(x,y,z0+z)
    ob.rotation_euler.z=angle
    room.objects.link(ob)
    if smooth:
        for poly in mesh.polygons: poly.use_smooth=True
    if bevel:
        b=ob.modifiers.new('Roundover','BEVEL')
        b.width=bevel
        b.segments=5 if bevel>.025 else 2
        b.harden_normals=True
        ob.modifiers.new('Weighted','WEIGHTED_NORMAL')
    return ob
def box(name,m,x,y,z,w,d,h,b=.006,a=0):
    vs=[(w*i/2,d*j/2,h*k/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    fs=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return geom(name,vs,fs,m,x,y,z,min(b,.49*min(w,d,h)),a)
def turn(name,m,x,y,z,profile,ratio=1,n=36):
    vs=[];fs=[]
    for j,(r,h) in enumerate(profile):
        for i in range(n):
            t=i*2*pi/n
            vs.append((r*cos(t),r*sin(t)*ratio,h))
            if j:
                a=(j-1)*n+i
                b=(j-1)*n+(i+1)%n
                fs.append((a,b,b+n,a+n))
    fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
    ob=geom(name,vs,fs,m,x,y,z,smooth=True)
    for face in ob.data.polygons[-2:]:face.use_smooth=False
    return ob
def cyl(label,m,x,y,z,r,h,ratio=1):
    bevel=min(.009,r*.08,h*.19)
    return turn(label,m,x,y,z,[(r-bevel,0),(r,bevel),(r,h-bevel),(r-bevel,h)],ratio)
def ball(m,x,y,z,w,d,h,name='Orb'):
    return turn(name,m,x,y,z,[(.5*w*cos(t*pi/20),.5*h*sin(t*pi/20)) for t in range(-10,11)],d/w,20)
def area(x,y,z,power,size,tint=(1,.79,.59),target=None):
    data=bpy.data.lights.new('Softbox','AREA')
    data.energy=power*.68
    data.use_shadow=power>200 and not target
    data.use_custom_distance=True
    data.cutoff_distance=5.1
    data.shape='DISK'
    data.size=size
    data.color=tint
    ob=O.new('Softbox',data)
    room.objects.link(ob)
    ob.location=(x,y,z0+z)
    if target:
        ob.rotation_euler=(Vector((target[0],target[1],z0+target[2]))-ob.location).to_track_quat('-Z','Y').to_euler()
def pendant(x,y,z,r):
    cyl("Stem",dark,x,y,z,.009,3.57-z)
    cyl("Fitting",brz,x,y,z+r*.88,.036,.13)
    ball(bulb,x,y,z,2*r,2*r,2*r,"Opal")
    cyl("Band",brass,x,y,z-.012,r+.006,.024)
def vase(x,y,z,k=1,m=cer,stems=0):
    turn("Stoneware",m,x,y,z,[(r*k,h*k) for r,h in [(.085,0),(.116,.055),(.12,.14),(.115,.19),(.092,.235),(.047,.285),(.046,.33),(.034,.33),(.032,.27)]])
    for i in range(stems):
        a=i*2.39
        lean=.13+.067*(i%6)
        height=k*(.43+.06*(i%5))
        stem=cyl("Branch",M["Mat_Bark"],x,y,z+.278*k,.004,height)
        stem.rotation_euler.y=lean
        stem.rotation_euler.z=a
        for j in range(3,9):
            b=a+(-1)**j*1.05
            t=j/9*height
            l=ball(leaf,x+t*sin(lean)*cos(a)+.045*k*cos(b),y+t*sin(lean)*sin(a)+.045*k*sin(b),
                   z+.278*k+t*cos(lean)+.018,.125*k,.037*k,.012*k,'Olive')
            l.rotation_euler=(0,-.52,b)
def curtain(x,y,w):
    n=72
    vs=[];fs=[]
    for j in range(5):
        for i in range(n+1):
            t=i/n
            vs.append((w*(t-.5)*(1.1-.025*j),.068*cos(t*pi*18)+.009*sin(t*pi*4+j),.045+.875*j))
            if j*i:
                b=j*(n+1)+i
                fs.append((b-n-2,b-n-1,b,b-1))
    geom("Folded linen",vs,fs,linen,x,y,0,smooth=True)
def tap(x,y,z):
    cyl("Spout",brz,x,y,z,.022,.365)
    cyl("Spout",brz,x,y,z+.34,.019,.24).rotation_euler.y=pi/2
    cyl("Spout",brz,x+.226,y,z+.285,.02,.062)
def books(x,y,z):
    for i,m in enumerate([dark,warm,linen2]):
        box("Monograph",m,x,y,z+.03+i*.058,.33,.23,.057,.003,.18*i)
def bowl(x,y,z,r,m):
    turn('Basin',m,x,y,z,[(r*a,r*b) for a,b in [(.55,0),(.7,.04),(.9,.26),(1,.57),(.94,.58),(.82,.31),(.68,.16),(.38,.095)]])
# Open the actual salon door. Retain the original adjoining walls and mouldings.
wall=O['Penthouse_Walls_Plaster']
bm=bmesh.new()
bm.from_mesh(wall.data)
vs=[v for v in bm.verts if 2.18<v.co.y<2.52 and -6.68<v.co.x<-4.22 and abs(v.co.x+5.45)>1.18]
assert len(vs)==8, len(vs)
bmesh.ops.delete(bm,geom=vs,context='VERTS')
bm.to_mesh(wall.data); bm.free()
for name in ['Penthouse_Walnut_Door','Crown_Pavilion_Rear_Glazing','Crown_Terrace_Greenery','Crown_Terrace_Planters']:
    O[name].hide_render=O[name].hide_viewport=True
group("Salon")
box("Shadow rug",rug,-.3,-1.7,.036,7.14,4.81,.028,.012)
box("Carpet",silt,-.3,-1.7,.053,6.99,4.66,.018)
# Carved wall piece and ceramics above the sideboard
for i in range(23):
    x=-4.25+.174*i
    box("Walnut screen",wal,x,1.81,2.1,.15,.062,2.93,.009)
box("Cove",bulb,-2.36,1.64,3.499,3.82,.024,.021)
vase(-3.59,1.49,1.421,1.19,cer,6)
books(-1.22,1.5,1.421)
bowl(-.68,1.54,1.421,.15,brz)
box("Jamb",wal,-6.18,2.24,1.8,.38,.38,3.6)
box("Jamb",wal,-4.59,2.24,1.8,.35,.38,3.6)
box("Lintel",wal,-5.38,2.24,3.72,2.29,.38,1.39)
for x in (-5.984,-4.777):
    box("Trim",brz,x,2.24,1.53,.031,.407,3.01)
group("North wing")
box("North floor",floor,.25,4.94,-.079,18.65,5.75,.2)
box("North ceiling",ceil,.25,4.94,3.97,18.65,5.75,.83)
box("West wall",pl,-9.03,4.88,1.86,.19,5.89,3.72)
box("West return",wal,-7.76,2.2,1.84,2.48,.24,3.68)
box("East return",pl,2.62,2.137,1.84,13.89,.265,3.68)
for x in (-1.6,4.5):
    box("Partition",pl,x,6.15,1.83,.21,3.38,3.66)
    box("Pocket",wal,x,2.43,1.83,.25,.5,3.66)
    box("Overpanel",wal,x,3.55,3.29,.25,1.89,.65)
    for y in (2.70,4.46): box("Reveal",brz,x,y,1.5,.27,.055,3.)
    box("Door track",dark,x,3.58,2.96,.29,1.81,.046)
for x in [-8.98,-6.6,-4.15,-1.6,.47,2.49,4.5,6.94,9.47]:
    box("Mullion",dark,x,7.72,1.81,.068,.14,3.62)
for z in (.055,3.48):
    box("Window rail",dark,.25,7.72,z,18.5,.14,.08)
    box("Window rail",dark,9.47,5.03,z,.14,5.48,.08)
for y in (2.33,4.53,6.15,7.72):
    box("East glazing",dark,9.47,y,1.81,.14,.07,3.62)
for x,w in [(-8.66,.52),(-1.99,.56),(-1.06,.82),(3.96,.78),(9.05,.68)]:
    curtain(x,7.48,w)
for x in (-5.56,1.4,6.92):
    area(x,4.7,3.43,245,3.1)
    area(x,7.33,2.6,290,3.3,(.85,.89,1),(x,4.1,1.1))
for x in (-7.68,-3.47,.45,3.81,5.55,8.75):
    for y in (3.17,6.75):
        cyl("Light well",blk,x,y,3.535,.073,.02)
        cyl("Diffuser",bulb,x,y,3.534,.048,.01)

group("Kitchen & dining")
# A fitted wall, open stone splashback, tall integrated appliances and a sink island.
box("Worktop",stone,-8.58,4.91,.934,.73,5.25,.076)
box("Splashback",stone,-8.92,4.91,1.52,.083,5.23,1.22)
for j in range(8):
    y=2.62+.65*j
    full=j in (0,1,6,7)
    if full:
        box("Full height cabinet",wal,-8.581,y,1.8,.682,.638,3.54,.013)
        if j==1:
            for z in (1.01,1.63):
                box("Oven",noir,-8.218,y,z,.04,.62,.602)
                box("Pull",brz,-8.18,y,z+.143,.04,.47,.035)
                box("Control",lit,-8.19,y,z+.223,.01,.081,.017)
    else:
        box("Base unit",wal,-8.59,y,.504,.67,.637,.806)
        box("Cupboard",wal,-8.73,y,2.77,.441,.636,1.56)
        box("Cupboard light",bulb,-8.6,y,1.976,.021,.633,.015)
box("Hob",noir,-8.57,5.28,.985,.53,1.05,.021)
vase(-8.51,3.99,.984,.77,linen2)
vase(-8.54,4.26,.984,.47,warm)
box("Island",wal,-6.58,5.41,.462,.98,2.59,.881,.04)
box("Waterfall stone",stone,-6.56,5.41,.95,1.21,2.81,.132,.029)
for y in (4.063,6.758):box("Stone edge",stone,-6.56,y,.47,1.204,.118,.913,.022)
for i in range(39):box("Reed",wal,-6.082,4.2+i*.064,.48,.056,.032,.8,.009)
box("Integrated basin",dark,-6.77,5.36,1.019,.42,.67,.012,.004)
tap(-7.02,5.4,1.016)
bowl(-6.34,4.59,1.02,.246,linen2)
for j in range(5):ball(clay,-6.34+.084*sin(j*1.6),4.59+.092*cos(j*1.6),1.11+.012*j,.136,.128,.129,'Citrus')
for y in (4.56,5.41,6.26):pendant(-6.56,y,2.27,.14)
area(-6.58,5.1,2.13,54,1.6)
# Low upholstered chairs with curved backs.
def chair(x,y,a):
    def local(u,v):
        return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)
    for u in (-.18,.18):
        for v in (-.169,.169):cyl("Leg",wal,*local(u,v),.025,.024,.41)
    cyl("Seat",cafe,x,y,.397,.275,.109)
    for i in range(10):
        t=-1.2+i*.266
        box("Chair back",cafe,*local(.263*sin(t),.263*cos(t)),.674,.082,.054,.36,.026,a-t)
    for u in (-.19,.19):
        cyl("Post",brz,*local(u,.174),.38,.023,.24)
dx,dy=-3.78,5.98
turn("Dining pedestal",wal,dx,dy,.021,[(.4,0),(.39,.039),(.269,.54),(.29,.689),(.394,.72)])
cyl("Round slab",stone,dx,dy,.741,.955,.088)
for i in range(5):
    a=2*pi*i/5+.27
    chair(dx-1.11*sin(a),dy+1.11*cos(a),a)
    for r,h in ((.133,.83),(.093,.851)):
        cyl("Place setting",warm,dx-.71*sin(a),dy+.71*cos(a),h,r,.018)
vase(dx,dy,.83,1.03,linen2,8)
for i in range(5):
    t=i*2*pi/5
    pendant(dx+.47*cos(t),dy+.47*sin(t),2.21+.215*sin(2*t),.21)
area(dx,dy,1.81,31,1.25)

group("Master suite")
# Full-height fluted wardrobe opposite the bed, continuous timber headboard and a bench.
for j in range(5):
    box("Wardrobe",wal,-1.205,4.79+j*.559,1.79,.564,.546,3.49,.018)
    box("Pull",brz,-.917,4.64+j*.559,1.15,.048,.025,.79)
box("Rug border",rug,2.218,5.91,.039,4.21,3.48,.034,.012)
box("Wool rug",silt,2.218,5.91,.061,4.064,3.34,.016)
for i in range(20):
    box("Reeded headboard",wal,4.352,4.55+i*.155,1.81,.095,.15,3.52)
box("Bolster",silt,4.178,6.005,.668,.25,2.54,1.24,.104)
box("Halo",bulb,4.244,6.005,1.313,.023,2.38,.014)
box("Bed frame",wal,2.968,6.013,.214,2.417,2.139,.28,.085)
box("Mattress",linen,2.968,6.013,.452,2.35,2.117,.313,.141)
box("Duvet",warm,2.778,6.013,.587,2.1,2.208,.29,.135)
box("Fold",linen,3.401,6.013,.745,.344,2.2,.119,.058)
box("Sage cashmere",linen2,2.121,6.013,.739,.646,2.23,.106,.052)
for side in (-1,1):
    y=6.01+side*1.092
    box("Throw hem",linen2,2.12,y,.53,.638,.055,.403,.025)
    for i in range(10):
        box("Fringe",linen2,1.84+i*.06,y,.306,.02,.034,.067)
    for i in range(2):
        p=box("Pillow",[warm,linen][i],3.823-.247*i,6.01+side*.507,.88-.028*i,.311,.945,.61,.151)
        p.rotation_euler.y=.27+i*.1
    box("Lumbar cushion",clay,3.304,6.01+side*.447,.946,.244,.66,.323,.119).rotation_euler.y=.21
    y=6.01+side*1.348
    cyl("Nightstand",wal,3.792,y,.059,.209,.487)
    cyl("Marble",stone,3.792,y,.54,.238,.048)
    pendant(3.811,y,1.52,.144)
    if side==1:vase(3.821,y,.597,.61,warm,3)
for y in (5.49,6.528):box("Bench foot",wal,1.108,y,.233,.445,.152,.337,.026)
box("Bench",linen,1.108,6.015,.435,.514,1.491,.208,.09)
books(1.11,5.711,.54)
# Textile artwork on the wall above the bed
box("Frame",brz,4.275,6.0,2.235,.065,1.787,1.188)
box("Ground",linen,4.233,6.0,2.235,.039,1.74,1.14)
ball(clay,4.185,5.785,2.384,.049,.65,.65,"Relief")
box("Horizon",silt,4.183,6,2.029,.064,1.735,.223)
box("Relief",linen2,4.175,6.492,2.284,.033,.29,.737)
area(3.58,5.856,2.912,31,1.51,(1,.66,.4),(4.34,6,1.5))
group("Bath")
box("Marble",stone,4.645,6.07,1.815,.077,3.17,3.54,.013)
box("Wall vanity",wal,4.95,6.021,.501,.596,2.69,.548,.027)
box("Marble slab",stone,4.991,6.021,.813,.7,2.799,.099,.016)
for y in (5.39,6.666):
    bowl(5.041,y,.865,.269,warm)
    tap(4.767,y,.865)
    for x,r,m in [(4.702,.574,bulb),(4.719,.553,brz),(4.738,.526,bronzeMirror)]:
        cyl("Mirror",m,x,y,1.892,r,.024,1.27).rotation_euler.y=pi/2
vase(5.082,6,.862,.552,linen2,3)
# Freestanding two-skin tub with rolled rim.
box("Plinth",stone,7.218,5.99,.064,3.05,2.65,.093,.037)
turn("Soaking tub",warm,7.231,5.868,.113,[(.798,0),(.857,.023),(.929,.156),(.994,.35),
     (1.055,.565),(1.059,.628),(1.05,.648),(1.018,.655),(.98,.628),(.913,.339),(.831,.198),(.746,.128),(.59,.094)],.546,80)
cyl("Drain",brz,7.82,5.868,.207,.051,.003)
cyl("Tub filler",brz,7.803,6.58,.116,.036,.966)
cyl("Faucet",brz,7.803,6.58,1.061,.026,.376).rotation_euler.x=pi/2
cyl("Faucet return",brz,7.803,6.218,.99,.028,.091)
box("Bath bridge",wal,6.72,5.868,.79,.326,1.2,.041,.016)
for y in (5.753,5.964):
    cyl("Candle",cer,6.726,y,.814,.063,.12)
    ball(bulb,6.726,y,.95,.014,.014,.037)
cyl("Side table",wal,8.489,5.107,.12,.233,.463)
for j in range(3):box("Linen",linen,8.489,5.107,.639+j*.099,.393,.319,.094,.038)
vase(8.63,6.722,.114,1.81,cafe,11)
for j in range(3):pendant(8.672+.247*cos(2*j),6.253+.241*sin(2*j),2.294+.332*j,.134)
area(5.571,5.673,2.5,35,1.5,(1,.82,.59),(4.66,6,1.36))
group("Terrace")
for y in (1.15,5.78):
    box("Chaise frame",wal,11.419,y,.183,2.55,1.01,.324,.081)
    box("Lounge pad",linen,11.419,y,.42,2.57,1.044,.225,.093)
    box("Backrest",linen,10.415,y,.671,.275,1.044,.668,.133).rotation_euler.y=-.23
    box("Cushion",clay,10.688,y,.659,.233,.565,.354,.108).rotation_euler.y=-.35
    cyl("Travertine",stone,13.254,y,0,.331,.422)
    vase(13.247,y,.429,.7,cer,4)

# Local fill lights have a small range, so exterior shadows retain their definition.
for light in bpy.data.lights:
    if light.type=='AREA':
        if hasattr(light,'shadow_maximum_resolution'): light.shadow_maximum_resolution=.026
    if light.type=='SUN':
        if hasattr(light,'shadow_maximum_resolution'): light.shadow_maximum_resolution=.01

