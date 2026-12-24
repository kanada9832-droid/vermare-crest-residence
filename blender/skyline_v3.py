import random
rng=random.Random(2431)
col=bpy.data.collections.new("Creek • skyline")
s.collection.children.link(col)
materials=[]
def material(name,rgb,m=0.0,rough=.52,haze=0.0):
    mat=bpy.data.materials.new('Creek · '+name)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Metallic'].default_value=m
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Emission Color'].default_value=(1.0,.76,.53,1)
    bs.inputs['Emission Strength'].default_value=haze
    mat.diffuse_color=(*rgb,1)
    materials.append(mat)
    return len(materials)-1
stone=[material('Limestone',(.60,.54,.42),.04,.55,.045),
       material('Ceramic',(.79,.76,.67),.05,.5,.04),
       material('Ochre',(.44,.33,.23),.12,.42,.045)]
glass=[material('Canal blue',(.09,.22,.33),.48,.23,.065),
       material('Cool steel',(.20,.29,.34),.6,.24,.055),
       material('Warm glass',(.22,.20,.16),.52,.23,.064),
       material('Pale silver',(.37,.45,.47),.45,.24,.09)]
land=material('Banks',(.39,.34,.26),.05,.62,.053)
lane=material('Boulevards',(.16,.18,.18),.08,.72,.03)
green=material('Gardens',(.067,.135,.052),.01,.71,.022)
far=[material('Haze '+str(i),c,.12,.55,.31+i*.09) for i,c in enumerate(
    [(.3,.37,.45),(.48,.49,.5),(.54,.51,.43)])]
class Block:
    def __init__(self):
        self.verts=[]; self.faces=[]; self.ids=[]
    def box(self,x,y,z,w,d,h,mat):
        # z is the base. Every extruded feature shares the parent footprint.
        j=len(self.verts)
        for t in (z,z+h):
            self.verts.extend([(x-w/2,y-d/2,t),(x+w/2,y-d/2,t),(x+w/2,y+d/2,t),(x-w/2,y+d/2,t)])
        for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            self.faces.append(tuple(k+j for k in face))
        self.ids.extend([mat]*6)
    def finish(self,name):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces)
        for m in materials:mesh.materials.append(m)
        mesh.polygons.foreach_set('material_index',self.ids)
        mesh.validate()
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        col.objects.link(obj)
def building(B,x,y,z,w,d,h,remote=False):
    metal=rng.choice(far if remote else glass)
    trim=rng.choice(far if remote else stone)
    B.box(x,y,z,w,d,h,metal)
    layers=rng.randrange(1,4)
    for j in range(layers):
        roof=h*(.04 if j else .06)
        w1=w*(.91-.21*j);d1=d*(.87-.2*j)
        B.box(x,y,z+h-.1,w1,d1,roof+.1,metal if j%2==0 else trim)
        h+=roof
    if h>108 and rng.random()<.30:B.box(x,y,z+h-.2,.48,.48,h*.13,trim)
    if remote:return
    rise=h/(1+.06+(layers-1)*.04)
    step=rng.choice([3.35,3.8,4.0,5.6])
    for j in range(1,int(rise/step)):
        t=.29 if j%6 else .64
        B.box(x,y,z+j*step,w+.42,d+.42,t,trim)
    count=rng.choice([2,4,5,7])
    for a in range(count):
        u=(a/(count-1)-.5)
        for sign in (-1,1):
            B.box(x+u*(w-.6),y+sign*d/2,z,.49,.47,rise,trim)
            B.box(x+sign*w/2,y+u*(d-.6),z,.47,.49,rise,trim)
def quarter(name,cx,cy,nx,ny,gap,base,crest,remote=False):
    B=Block();size_x=nx*gap;size_y=ny*gap
    B.box(cx,cy,-1,size_x,size_y,2.4,land)
    for i in range(nx):
        x=cx+(i-(nx-1)/2)*gap
        if not remote:B.box(x-gap*.45,cy,1.34,gap*.098,size_y,.12,lane)
        for j in range(ny):
            y=cy+(j-(ny-1)/2)*gap
            if rng.random()<.19:
                if not remote:B.box(x,y,1.33,.75*gap,.72*gap,.46,green)
                continue
            h=base+(crest-base)*rng.random()**2.5
            w=rng.uniform(.31,.60)*gap;d=rng.uniform(.27,.58)*gap
            if not remote:
                B.box(x,y,1.35,gap*.74,gap*.70,4.35,stone[0])
                B.box(x,y-gap*.384,1.38,.66*gap,1.6,1.03,green)
            building(B,x,y,1.38 if remote else 5.6,w,d,h,remote)
    B.finish(name)

quarter("East harbour",490,-32,7,9,55,14,95)
quarter("Marina",501,-417,8,5,55,24,198)
quarter("West bank",-494,197,6,9,54,10,106)
quarter("Creek heights",832,189,6,9,52,22,161)
quarter("Sea promenade",110,929,16,5,54,11,140)
quarter("Central",1214,54,6,22,67,38,128,True)
quarter("Northern shore",240,1320,26,6,65,44,152,True)
quarter("Southern shore",668,-794,19,5,63,38,154,True)
quarter("Old town",269,25,3,4,43,9,46)
# Higher contrast for the sunlit edges along the canal.
for node in s.world.node_tree.nodes:
    if node.type=='TEX_SKY':
        node.aerosol_density=1.6
        node.air_density=1.15
    if node.type=='MIX':
        node.inputs['B'].default_value=(8.55,6.45,4.92,1)

# Backlit bronze on the tower, cooler glass, a warmer sky near the water.
for mat_name,tint in [('Mat_Tower_Glass',(.053,.133,.197,1)),('Mat_Crown_Pavilion_Glass',(.13,.21,.23,1))]:
    bs=next((n for n in bpy.data.materials[mat_name].node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if bs and not bs.inputs['Base Color'].is_linked: bs.inputs['Base Color'].default_value=tint
s.view_settings.look="AgX - High Contrast"

