"""
VERMARE Private Real Estate — The Crest Residence
Upgraded v2 architectural 3D scene & continuous exterior-to-interior
camera flight builder for Blender 5.3.1 (headless).

Fixes & upgrades in v2:
  - Enlarged cylindrical crown drum so penthouse salon fits 100% cleanly inside (zero wall/glass intersection)
  - Full-tower establishing framing at 0% (showing stepped travertine podium, canal reflections, palms, full crown)
  - Architectural skyline towers with window floor bands + vast golden-haze horizon water plane
  - Fine vertical American walnut grain (no wave stripes), richer travertine veining & warm limewash plaster
  - Realistic golden-hour directional lighting inside penthouse (warm shadows + oblique sunbeams, no overexposure)
  - Full walnut plinth under sofa chaise, naturally slouched organic terracotta pillows, stemmed olive branches
  - Crystal low-iron terrace glazing showing warm golden sunset horizon outside the right panoramic windows
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix
from bpy_extras import anim_utils


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_SCENE = os.path.join(SCRIPT_DIR, "crest_residence_scene.blend")
OUT_STUDY = os.path.join(SCRIPT_DIR, "crest_tower_study.blend")


# ---------------------------------------------------------------------------
# Architectural Constants (real-world metres)
# ---------------------------------------------------------------------------
WATER_Z = 0.0
PROMENADE_Z = 1.6

PODIUM_TIERS = [
    (36.5, 23.5, PROMENADE_Z, 6.2, 2.0),
    (30.5, 19.8, 6.2, 10.6, 1.4),
    (24.8, 16.6, 10.6, 14.8, 0.8),
]

TOWER_RX = 18.5
TOWER_RY = 12.5
TOWER_Z0 = 14.8
FLOOR_H = 3.35
NUM_SHAFT_FLOORS = 33
PENTHOUSE_Z = TOWER_Z0 + NUM_SHAFT_FLOORS * FLOOR_H  # 125.35 m
PENTHOUSE_CEIL_Z = PENTHOUSE_Z + 4.4                 # 129.75 m
DRUM_TOP_Z = PENTHOUSE_Z + 10.6                      # 135.95 m


def crown_z_at(theta: float) -> float:
    """Signature sweeping asymmetric open bronze crown (higher on +X right, lower on -X left)."""
    return PENTHOUSE_Z + 14.4 + 9.4 * math.cos(theta - 0.14)


# ---------------------------------------------------------------------------
# Scene & Mesh Utilities
# ---------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 240
    return scene


def get_or_create_collection(name: str, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_mesh_obj(name: str, bm: bmesh.types.BMesh, col, mat=None, smooth=False, bevel_width=0.0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel_width > 0.0:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = bevel_width
        bev.segments = 2
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(32.0)
    return obj


def add_box(bm, center, size, rot_z=0.0, rot_x=0.0, rot_y=0.0):
    sx, sy, sz = size
    mat = (
        Matrix.Translation(Vector(center))
        @ Matrix.Rotation(rot_z, 4, "Z")
        @ Matrix.Rotation(rot_y, 4, "Y")
        @ Matrix.Rotation(rot_x, 4, "X")
        @ Matrix.Diagonal((sx, sy, sz, 1.0))
    )
    bmesh.ops.create_cube(bm, size=1.0, matrix=mat)


def add_tapered_segment(bm, p0: Vector, p1: Vector, r0: float, r1: float, segs=8):
    v = p1 - p0
    length = v.length
    if length < 1e-5:
        return
    z_axis = v.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    v0, v1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        dir_r = x_axis * ca + y_axis * sa
        v0.append(bm.verts.new(p0 + dir_r * r0))
        v1.append(bm.verts.new(p1 + dir_r * r1))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
    bm.faces.new(list(reversed(v0)))
    bm.faces.new(v1)


def add_elliptical_prism(bm, rx, ry, z0, z1, segs=64, cx=0.0, cy=0.0, z_top_fn=None, cap_bottom=True, cap_top=True):
    bot_verts, top_verts = [], []
    for i in range(segs):
        th = 2.0 * math.pi * i / segs
        x = cx + rx * math.cos(th)
        y = cy + ry * math.sin(th)
        zt = z_top_fn(th) if z_top_fn else z1
        bot_verts.append(bm.verts.new((x, y, z0)))
        top_verts.append(bm.verts.new((x, y, zt)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bot_verts[i], bot_verts[j], top_verts[j], top_verts[i]))
    if cap_bottom:
        bm.faces.new(list(reversed(bot_verts)))
    if cap_top:
        bm.faces.new(top_verts)


def add_elliptical_ring(bm, rx_in, ry_in, rx_out, ry_out, z0, z1, segs=64, cx=0.0, cy=0.0,
                        theta_start=0.0, theta_end=2.0 * math.pi, closed=True):
    n = segs if closed else segs + 1
    in_b, in_t, out_b, out_t = [], [], [], []
    for i in range(n):
        t = i / segs
        th = theta_start + (theta_end - theta_start) * t
        c, s = math.cos(th), math.sin(th)
        in_b.append(bm.verts.new((cx + rx_in * c, cy + ry_in * s, z0)))
        in_t.append(bm.verts.new((cx + rx_in * c, cy + ry_in * s, z1)))
        out_b.append(bm.verts.new((cx + rx_out * c, cy + ry_out * s, z0)))
        out_t.append(bm.verts.new((cx + rx_out * c, cy + ry_out * s, z1)))
    for i in range(segs):
        j = (i + 1) % n
        bm.faces.new((out_b[i], out_b[j], out_t[j], out_t[i]))
        bm.faces.new((in_b[j], in_b[i], in_t[i], in_t[j]))
        bm.faces.new((out_t[i], out_t[j], in_t[j], in_t[i]))
        bm.faces.new((in_b[i], in_b[j], out_b[j], out_b[i]))
    if not closed:
        bm.faces.new((in_b[0], out_b[0], out_t[0], in_t[0]))
        bm.faces.new((out_b[-1], in_b[-1], in_t[-1], out_t[-1]))


def add_rounded_rect_slab(bm, hx, hy, r, z0, z1, corner_segs=8, cx=0.0, cy=0.0):
    pts = []
    corners = [
        (hx - r, hy - r, 0.0, math.pi * 0.5),
        (-hx + r, hy - r, math.pi * 0.5, math.pi),
        (-hx + r, -hy + r, math.pi, math.pi * 1.5),
        (hx - r, -hy + r, math.pi * 1.5, math.pi * 2.0),
    ]
    for ccx, ccy, a0, a1 in corners:
        for k in range(corner_segs + 1):
            a = a0 + (a1 - a0) * (k / corner_segs)
            pts.append((cx + ccx + r * math.cos(a), cy + ccy + r * math.sin(a)))
    bot = [bm.verts.new((x, y, z0)) for x, y in pts]
    top = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)


# ---------------------------------------------------------------------------
# Refined Procedural PBR Materials
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    def new_mat(name):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (640, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (280, 0)
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m, nt, bsdf

    # 1. Brushed Champagne Bronze
    m, nt, bsdf = new_mat("Mat_Champagne_Bronze")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (14.0, 14.0, 0.7)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 22.0
    noise.inputs["Detail"].default_value = 6.0
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.22
    ramp_col.color_ramp.elements[0].color = (0.38, 0.29, 0.19, 1.0)
    ramp_col.color_ramp.elements[1].position = 0.80
    ramp_col.color_ramp.elements[1].color = (0.60, 0.48, 0.33, 1.0)
    ramp_r = nt.nodes.new("ShaderNodeMapRange")
    ramp_r.inputs["To Min"].default_value = 0.22
    ramp_r.inputs["To Max"].default_value = 0.36
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp_col.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], ramp_r.inputs["Value"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.90
    mats["bronze"] = m

    # 2. Dark Architectural Bronze (spandrels, mullions, crown drum)
    m, nt, bsdf = new_mat("Mat_Dark_Bronze")
    bsdf.inputs["Base Color"].default_value = (0.16, 0.13, 0.10, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.80
    bsdf.inputs["Roughness"].default_value = 0.36
    mats["dark_bronze"] = m

    # 3. Honed Cream Travertine (podium, tables, plinth)
    m, nt, bsdf = new_mat("Mat_Travertine_Honed")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.55, 0.18, 0.55)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 2.0
    wave.inputs["Distortion"].default_value = 4.2
    wave.inputs["Detail"].default_value = 6.0
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 7.0
    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs["Factor"].default_value = 0.45
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.18
    ramp.color_ramp.elements[0].color = (0.46, 0.39, 0.31, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.68, 0.61, 0.51, 1.0)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.38
    r_map.inputs["To Max"].default_value = 0.58
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], mix_f.inputs["A"])
    nt.links.new(noise.outputs["Fac"], mix_f.inputs["B"])
    nt.links.new(mix_f.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(mix_f.outputs["Result"], r_map.inputs["Value"])
    nt.links.new(mix_f.outputs["Result"], bump.inputs["Height"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["travertine"] = m

    # 4. Penthouse Travertine Floor Slabs (richer honed warm stone with subtle joints)
    m, nt, bsdf = new_mat("Mat_Travertine_Floor")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.82
    brick.inputs["Mortar Size"].default_value = 0.009
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Brick Width"].default_value = 1.25
    brick.inputs["Row Height"].default_value = 1.25
    brick.inputs["Color1"].default_value = (0.58, 0.51, 0.42, 1.0)
    brick.inputs["Color2"].default_value = (0.53, 0.46, 0.37, 1.0)
    brick.inputs["Mortar"].default_value = (0.31, 0.26, 0.21, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 8.0
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs["B"].default_value = (0.44, 0.38, 0.30, 1.0)
    fac_map = nt.nodes.new("ShaderNodeMapRange")
    fac_map.inputs["To Min"].default_value = 0.05
    fac_map.inputs["To Max"].default_value = 0.28
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.30
    r_map.inputs["To Max"].default_value = 0.48
    nt.links.new(tex.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], fac_map.inputs["Value"])
    nt.links.new(brick.outputs["Color"], mix_c.inputs["A"])
    nt.links.new(fac_map.outputs["Result"], mix_c.inputs["Factor"])
    nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["travertine_floor"] = m

    # 5. Warm Sand-Alabaster Limewash Plaster (calibrated darker for AgX so walls stay tactile, not white!)
    m, nt, bsdf = new_mat("Mat_Limewash_Plaster")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 1.15
    n1.inputs["Detail"].default_value = 8.0
    n1.inputs["Roughness"].default_value = 0.68
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (0.43, 0.37, 0.31, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.58, 0.51, 0.43, 1.0)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.74
    r_map.inputs["To Max"].default_value = 0.88
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    nt.links.new(tex.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(n1.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["plaster"] = m

    # 6. Refined Straight-Grain American Walnut (subtle vertical grain, NO zebra stripes!)
    m, nt, bsdf = new_mat("Mat_American_Walnut")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 18.0, 1.2)  # fine vertical grain along Z!
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.085, 0.042, 0.022, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (0.175, 0.095, 0.050, 1.0)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.34
    r_map.inputs["To Max"].default_value = 0.48
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.03
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Coat Weight"].default_value = 0.14
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["walnut"] = m

    # 7. Ivory Belgian Linen (sofa cushions)
    m, nt, bsdf = new_mat("Mat_Ivory_Linen")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 85.0
    noise.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.56, 0.51, 0.44, 1.0)
    ramp.color_ramp.elements[1].color = (0.68, 0.63, 0.56, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.35
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["linen"] = m

    # 8. Muted Terracotta-Ochre Linen (pillows)
    m, nt, bsdf = new_mat("Mat_Terracotta_Linen")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 75.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.09
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    bsdf.inputs["Base Color"].default_value = (0.36, 0.145, 0.068, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.3
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["terracotta"] = m

    # 9. Architectural Reflective Curtain-Wall Glass
    m, nt, bsdf = new_mat("Mat_Tower_Glass")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.23, 0.32, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.32
    bsdf.inputs["Roughness"].default_value = 0.055
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Coat Weight"].default_value = 0.72
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    mats["tower_glass"] = m

    # 10. Ultra-Clear Low-Iron Glass (balustrades & sliding terrace doors — lets golden sky shine right through!)
    m, nt, bsdf = new_mat("Mat_Clear_Glass")
    bsdf.inputs["Base Color"].default_value = (0.94, 0.96, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.03
    bsdf.inputs["IOR"].default_value = 1.48
    bsdf.inputs["Transmission Weight"].default_value = 0.95
    bsdf.inputs["Alpha"].default_value = 0.09
    m.surface_render_method = "BLENDED"
    mats["clear_glass"] = m

    # 11. Warm Interior Floor Glow (subtle warm lit slabs behind exterior glass)
    m, nt, bsdf = new_mat("Mat_Warm_Interior_Glow")
    bsdf.inputs["Base Color"].default_value = (0.78, 0.65, 0.48, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.65
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.78, 0.48, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.85
    mats["warm_glow"] = m

    # 12. Canal Water (calm turquoise-gold rippled Dubai Creek canal)
    m, nt, bsdf = new_mat("Mat_Canal_Water")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.32, 0.18, 1.0)
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 3.2
    n1.inputs["Detail"].default_value = 7.0
    n1.inputs["Roughness"].default_value = 0.56
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    bump.inputs["Distance"].default_value = 0.10
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], bump.inputs["Height"])
    bsdf.inputs["Base Color"].default_value = (0.045, 0.135, 0.145, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.05
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.025
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["water"] = m

    # 13. Podium Reflection Pool Water
    m, nt, bsdf = new_mat("Mat_Pool_Water")
    bsdf.inputs["Base Color"].default_value = (0.08, 0.30, 0.35, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.035
    bsdf.inputs["IOR"].default_value = 1.333
    mats["pool_water"] = m

    # 14. Relief Art Accent (muted warm clay)
    m, nt, bsdf = new_mat("Mat_Art_Clay")
    bsdf.inputs["Base Color"].default_value = (0.46, 0.33, 0.25, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    mats["art_clay"] = m

    # 15. Dark Hardcover Monograph Book
    m, nt, bsdf = new_mat("Mat_Dark_Book")
    bsdf.inputs["Base Color"].default_value = (0.055, 0.06, 0.06, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.52
    mats["dark_book"] = m

    # 16. Foliage (palms & olive leaves)
    m, nt, bsdf = new_mat("Mat_Foliage")
    bsdf.inputs["Base Color"].default_value = (0.11, 0.165, 0.082, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.58
    mats["foliage"] = m

    # 17. Bark / Olive Stems
    m, nt, bsdf = new_mat("Mat_Bark")
    bsdf.inputs["Base Color"].default_value = (0.18, 0.14, 0.10, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.84
    mats["bark"] = m

    # 18. Distant Skyline Facade (clean horizontal architectural floor-window bands on ALL sides!)
    m, nt, bsdf = new_mat("Mat_Skyline_Tower")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 0.42
    wave.inputs["Distortion"].default_value = 0.0
    ramp_s = nt.nodes.new("ShaderNodeValToRGB")
    ramp_s.color_ramp.interpolation = "CONSTANT"
    ramp_s.color_ramp.elements[0].position = 0.0
    ramp_s.color_ramp.elements[0].color = (0.28, 0.36, 0.44, 1.0)  # sky-reflective glazing band
    ramp_s.color_ramp.elements[1].position = 0.58
    ramp_s.color_ramp.elements[1].color = (0.58, 0.52, 0.45, 1.0)  # warm sandstone floor slab
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.16
    r_map.inputs["To Max"].default_value = 0.68
    nt.links.new(tex.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp_s.inputs["Fac"])
    nt.links.new(wave.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(ramp_s.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.25
    mats["skyline"] = m

    # 19. Sheer Ivory Curtain Drapery
    m, nt, bsdf = new_mat("Mat_Sheer_Curtain")
    bsdf.inputs["Base Color"].default_value = (0.66, 0.61, 0.54, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    bsdf.inputs["Alpha"].default_value = 0.78
    m.surface_render_method = "BLENDED"
    mats["curtain"] = m

    # 20. Ceramic Vessel (hand-thrown warm clay-stone)
    m, nt, bsdf = new_mat("Mat_Ceramic_Vessel")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.42, 0.35, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.68
    mats["ceramic"] = m

    return mats


# ---------------------------------------------------------------------------
# Tower Architecture Builder
# ---------------------------------------------------------------------------
def build_tower_architecture(col, mats, include_interior_portal=True):
    # 1. Stepped 3-Tier Travertine Podium
    bm_pod = bmesh.new()
    bm_pod_glass = bmesh.new()
    bm_pod_glow = bmesh.new()
    bm_pod_rail = bmesh.new()

    for rx, ry, z0, z1, yoff in PODIUM_TIERS:
        slab_h = 0.92
        add_rounded_rect_slab(bm_pod, rx, ry, min(rx, ry) * 0.28, z0, z0 + 0.55, corner_segs=8, cx=0.0, cy=yoff)
        add_rounded_rect_slab(bm_pod, rx, ry, min(rx, ry) * 0.28, z1 - slab_h, z1, corner_segs=8, cx=0.0, cy=yoff)
        add_rounded_rect_slab(bm_pod_glass, rx - 1.5, ry - 1.5, min(rx, ry) * 0.24, z0 + 0.55, z1 - slab_h, corner_segs=8, cx=0.0, cy=yoff)
        add_rounded_rect_slab(bm_pod_glow, rx - 2.3, ry - 2.3, min(rx, ry) * 0.22, z0 + 0.8, z1 - slab_h - 0.3, corner_segs=6, cx=0.0, cy=yoff)
        add_rounded_rect_slab(bm_pod_rail, rx - 0.35, ry - 0.35, min(rx, ry) * 0.27, z1, z1 + 1.05, corner_segs=8, cx=0.0, cy=yoff)

    link_mesh_obj("Podium_Travertine_Tiers", bm_pod, col, mats["travertine"], bevel_width=0.06)
    link_mesh_obj("Podium_Glazing", bm_pod_glass, col, mats["tower_glass"], smooth=True)
    link_mesh_obj("Podium_Warm_Core", bm_pod_glow, col, mats["warm_glow"], smooth=True)
    link_mesh_obj("Podium_Balustrades", bm_pod_rail, col, mats["clear_glass"], smooth=True)

    bm_pool = bmesh.new()
    add_box(bm_pool, (-15.0, -9.0, 14.92), (10.5, 4.6, 0.16))
    add_box(bm_pool, (15.5, -8.5, 14.92), (9.5, 4.4, 0.16))
    link_mesh_obj("Podium_Reflection_Pools", bm_pool, col, mats["pool_water"])

    # 2. Elliptical Glass Tower Shaft
    bm_glass = bmesh.new()
    add_elliptical_prism(
        bm_glass, TOWER_RX - 0.45, TOWER_RY - 0.45,
        TOWER_Z0, PENTHOUSE_Z, segs=72, cap_bottom=True, cap_top=True
    )
    link_mesh_obj("Tower_Curtain_Wall_Glass", bm_glass, col, mats["tower_glass"], smooth=True)

    bm_slabs = bmesh.new()
    bm_glow = bmesh.new()
    bm_balc = bmesh.new()
    rng = random.Random(52)

    for fl in range(NUM_SHAFT_FLOORS + 1):
        z_fl = TOWER_Z0 + fl * FLOOR_H
        add_elliptical_ring(
            bm_slabs,
            TOWER_RX - 1.1, TOWER_RY - 1.1,
            TOWER_RX - 0.25, TOWER_RY - 0.25,
            z_fl - 0.18, z_fl + 0.24, segs=64
        )
        if fl < NUM_SHAFT_FLOORS and (fl % 2 == 0 or rng.random() > 0.42):
            add_elliptical_ring(
                bm_glow,
                TOWER_RX - 2.4, TOWER_RY - 2.4,
                TOWER_RX - 0.85, TOWER_RY - 0.85,
                z_fl + 0.45, z_fl + FLOOR_H - 0.45, segs=48
            )
        if fl < NUM_SHAFT_FLOORS:
            for th_center in (-math.pi * 0.62, -math.pi * 0.38, math.pi * 0.38, math.pi * 0.62):
                add_elliptical_ring(
                    bm_balc,
                    TOWER_RX - 1.8, TOWER_RY - 1.8,
                    TOWER_RX - 0.08, TOWER_RY - 0.08,
                    z_fl, z_fl + 0.28, segs=8,
                    theta_start=th_center - 0.14, theta_end=th_center + 0.14, closed=False
                )

    link_mesh_obj("Tower_Spandrel_Rings", bm_slabs, col, mats["dark_bronze"], smooth=True)
    link_mesh_obj("Tower_Warm_Floor_Ribbons", bm_glow, col, mats["warm_glow"], smooth=True)
    link_mesh_obj("Tower_Balcony_Decks", bm_balc, col, mats["travertine"])

    # 3. Brushed Champagne-Bronze Vertical Fins & Asymmetric Open Crown
    bm_fins = bmesh.new()
    num_fins = 44
    fin_w = 0.26
    fin_d = 0.86

    for i in range(num_fins):
        th = -math.pi * 0.5 + i * (2.0 * math.pi / num_fins)
        x = TOWER_RX * math.cos(th)
        y = TOWER_RY * math.sin(th)
        nx = math.cos(th) / TOWER_RX
        ny = math.sin(th) / TOWER_RY
        n_len = math.hypot(nx, ny)
        nx /= n_len
        ny /= n_len
        rot_z = math.atan2(ny, nx)
        z_top = crown_z_at(th)

        # Ceremonial front portal: fin i==0 (X=0, Y=-12.5) pauses cleanly across Level 36 opening
        # leaving a generous 5.26m wide bronze-framed sky terrace portal for camera entry!
        if i == 0 and include_interior_portal:
            h_low = PENTHOUSE_Z - TOWER_Z0
            add_box(bm_fins, (x + nx * 0.24, y + ny * 0.24, TOWER_Z0 + h_low * 0.5), (fin_d, fin_w, h_low), rot_z)
            z_resume = PENTHOUSE_CEIL_Z + 0.55
            h_hi = z_top - z_resume
            if h_hi > 0.5:
                add_box(bm_fins, (x + nx * 0.24, y + ny * 0.24, z_resume + h_hi * 0.5), (fin_d, fin_w, h_hi), rot_z)
        else:
            h_full = z_top - TOWER_Z0
            add_box(bm_fins, (x + nx * 0.24, y + ny * 0.24, TOWER_Z0 + h_full * 0.5), (fin_d, fin_w, h_full), rot_z)

    # Continuous sweeping top bronze crown rail
    segs_crown = 88
    rail_h = 0.72
    rail_d = 0.94
    in_b, in_t, out_b, out_t = [], [], [], []
    for i in range(segs_crown):
        th = 2.0 * math.pi * i / segs_crown
        c, s = math.cos(th), math.sin(th)
        zt = crown_z_at(th)
        in_b.append(bm_fins.verts.new(((TOWER_RX - 0.15) * c, (TOWER_RY - 0.15) * s, zt - rail_h)))
        in_t.append(bm_fins.verts.new(((TOWER_RX - 0.15) * c, (TOWER_RY - 0.15) * s, zt + 0.18)))
        out_b.append(bm_fins.verts.new(((TOWER_RX + rail_d - 0.22) * c, (TOWER_RY + rail_d - 0.22) * s, zt - rail_h)))
        out_t.append(bm_fins.verts.new(((TOWER_RX + rail_d - 0.22) * c, (TOWER_RY + rail_d - 0.22) * s, zt + 0.18)))
    for i in range(segs_crown):
        j = (i + 1) % segs_crown
        bm_fins.faces.new((out_b[i], out_b[j], out_t[j], out_t[i]))
        bm_fins.faces.new((in_b[j], in_b[i], in_t[i], in_t[j]))
        bm_fins.faces.new((out_t[i], out_t[j], in_t[j], in_t[i]))
        bm_fins.faces.new((in_b[i], in_b[j], out_b[j], out_b[i]))

    # Horizontal bronze crown bands cleanly aligned to terrace deck & penthouse header
    add_elliptical_ring(
        bm_fins, TOWER_RX - 0.3, TOWER_RY - 0.3, TOWER_RX + 0.55, TOWER_RY + 0.55,
        PENTHOUSE_Z - 0.45, PENTHOUSE_Z + 0.04, segs=72
    )
    add_elliptical_ring(
        bm_fins, TOWER_RX - 0.25, TOWER_RY - 0.25, TOWER_RX + 0.50, TOWER_RY + 0.50,
        PENTHOUSE_CEIL_Z + 0.25, PENTHOUSE_CEIL_Z + 0.72, segs=72
    )
    link_mesh_obj("Tower_Bronze_Fins_And_Crown", bm_fins, col, mats["bronze"], bevel_width=0.03)

    # 4. Sky Terrace Floor & Low Glass Balustrade
    bm_terr = bmesh.new()
    add_elliptical_prism(bm_terr, TOWER_RX - 0.2, TOWER_RY - 0.2, PENTHOUSE_Z - 0.5, PENTHOUSE_Z, segs=72)
    link_mesh_obj("Crown_Sky_Terrace_Deck", bm_terr, col, mats["travertine"])

    bm_t_rail = bmesh.new()
    add_elliptical_ring(
        bm_t_rail, TOWER_RX - 0.55, TOWER_RY - 0.55, TOWER_RX - 0.47, TOWER_RY - 0.47,
        PENTHOUSE_Z, PENTHOUSE_Z + 1.05, segs=72
    )
    link_mesh_obj("Crown_Sky_Terrace_Balustrade", bm_t_rail, col, mats["clear_glass"], smooth=True)

    bm_hand = bmesh.new()
    add_elliptical_ring(
        bm_hand, TOWER_RX - 0.58, TOWER_RY - 0.58, TOWER_RX - 0.44, TOWER_RY - 0.44,
        PENTHOUSE_Z + 1.05, PENTHOUSE_Z + 1.12, segs=72
    )
    link_mesh_obj("Crown_Sky_Terrace_Handrail", bm_hand, col, mats["bronze"], smooth=True)

    # 5. Recessed Cylindrical Penthouse Pavilion Drum (enlarged cleanly to enclose interior box!)
    drum_rx = 13.6
    drum_ry = 9.8
    bm_drum = bmesh.new()
    add_elliptical_prism(bm_drum, drum_rx, drum_ry, PENTHOUSE_CEIL_Z + 0.12, DRUM_TOP_Z, segs=64)
    link_mesh_obj("Crown_Penthouse_Drum", bm_drum, col, mats["dark_bronze"], smooth=True, bevel_width=0.05)

    bm_drum_trim = bmesh.new()
    add_elliptical_ring(
        bm_drum_trim, drum_rx - 0.3, drum_ry - 0.3, drum_rx + 0.18, drum_ry + 0.18,
        DRUM_TOP_Z - 0.35, DRUM_TOP_Z + 0.12, segs=64
    )
    add_elliptical_ring(
        bm_drum_trim, drum_rx - 0.2, drum_ry - 0.2, drum_rx + 0.16, drum_ry + 0.16,
        PENTHOUSE_CEIL_Z + 0.04, PENTHOUSE_CEIL_Z + 0.45, segs=64
    )
    link_mesh_obj("Crown_Drum_Bronze_Trim", bm_drum_trim, col, mats["bronze"], smooth=True)

    # Curved perimeter glazing strictly behind the salon's back wall (zero intrusion near right window!)
    bm_p_glass = bmesh.new()
    if include_interior_portal:
        add_elliptical_ring(
            bm_p_glass, drum_rx - 0.35, drum_ry - 0.35, drum_rx - 0.20, drum_ry - 0.20,
            PENTHOUSE_Z, PENTHOUSE_CEIL_Z + 0.12, segs=36,
            theta_start=math.pi * 0.26, theta_end=math.pi * 1.06, closed=False
        )
    else:
        add_elliptical_prism(bm_p_glass, drum_rx - 0.25, drum_ry - 0.25, PENTHOUSE_Z, PENTHOUSE_CEIL_Z + 0.12, segs=56)
    link_mesh_obj("Crown_Pavilion_Glazing", bm_p_glass, col, mats["tower_glass"], smooth=True)


# ---------------------------------------------------------------------------
# Penthouse Interior Living Salon (Level 36)
# ---------------------------------------------------------------------------
def build_penthouse_interior(col, mats):
    z0 = PENTHOUSE_Z
    z_ceil = PENTHOUSE_CEIL_Z
    h = z_ceil - z0

    # Salon cleanly inside drum (X in [-6.4, +6.2], Y in [-8.3, +1.8])
    bm_floor = bmesh.new()
    add_box(bm_floor, (-0.1, -3.2, z0 - 0.08), (12.8, 10.6, 0.20))
    link_mesh_obj("Penthouse_Floor_Travertine", bm_floor, col, mats["travertine_floor"])

    # Limewash Plaster Walls, Recessed Credenza Niche, Hallway Alcove & Ceiling
    bm_walls = bmesh.new()
    add_box(bm_walls, (-0.2, -3.1, z_ceil + 0.16), (12.8, 10.4, 0.32))
    # Left wall & foreground pier
    add_box(bm_walls, (-6.55, -3.2, z0 + h * 0.5), (0.42, 10.6, h))
    add_box(bm_walls, (-5.65, -5.6, z0 + h * 0.5), (1.55, 2.0, h))
    # Hallway backing wall & divider pier
    add_box(bm_walls, (-5.55, 2.65, z0 + h * 0.5), (2.2, 0.30, h))
    add_box(bm_walls, (-4.60, 1.40, z0 + h * 0.5), (0.46, 1.30, h))
    # Recessed credenza niche back wall & top header
    add_box(bm_walls, (-2.45, 2.05, z0 + h * 0.5), (4.1, 0.30, h))
    add_box(bm_walls, (-2.45, 1.50, z_ceil - 0.54), (4.1, 0.95, 1.08))
    # Main back-right gallery wall
    add_box(bm_walls, (2.65, 1.50, z0 + h * 0.5), (6.3, 0.82, h))
    # Subtle travertine-height wall skirting
    add_box(bm_walls, (2.65, 1.08, z0 + 0.075), (6.25, 0.04, 0.15))
    add_box(bm_walls, (-5.65, -4.58, z0 + 0.075), (1.55, 0.04, 0.15))
    link_mesh_obj("Penthouse_Walls_Plaster", bm_walls, col, mats["plaster"], bevel_width=0.014)

    # Dark Walnut Hallway Door + Frame
    bm_door = bmesh.new()
    add_box(bm_door, (-5.50, 2.44, z0 + 1.62), (1.08, 0.08, 3.24))
    add_box(bm_door, (-6.08, 2.42, z0 + 1.65), (0.09, 0.14, 3.30))
    add_box(bm_door, (-4.92, 2.42, z0 + 1.65), (0.09, 0.14, 3.30))
    add_box(bm_door, (-5.50, 2.42, z0 + 3.27), (1.25, 0.14, 0.09))
    link_mesh_obj("Penthouse_Walnut_Door", bm_door, col, mats["walnut"], bevel_width=0.008)

    # Champagne-Bronze Sliding Glass Door Frames & Panoramic Glazing
    bm_frames = bmesh.new()
    bm_p_glass = bmesh.new()
    # Front wall (Y = -8.3): WIDE OPEN central portal X in [-2.85, +2.85] (5.7m clear!)
    add_box(bm_frames, (-0.1, -8.3, z0 + 0.02), (12.6, 0.24, 0.05))
    add_box(bm_frames, (-0.1, -8.3, z_ceil - 0.06), (12.6, 0.28, 0.16))
    for mx in (-6.30, -4.60, -2.88, 2.88, 4.55, 6.15):
        add_box(bm_frames, (mx, -8.3, z0 + h * 0.5), (0.14, 0.22, h))
    # Retracted sliding glass panels left/right of open doorway
    add_box(bm_p_glass, (-4.60, -8.26, z0 + h * 0.5), (3.35, 0.035, h - 0.14))
    add_box(bm_p_glass, (4.52, -8.26, z0 + h * 0.5), (3.20, 0.035, h - 0.14))

    # Right panoramic glass wall (X = +6.15, Y from -8.3 to +1.15) — completely unobstructed!
    add_box(bm_frames, (6.15, -3.55, z0 + 0.02), (0.24, 9.6, 0.05))
    add_box(bm_frames, (6.15, -3.55, z_ceil - 0.06), (0.26, 9.6, 0.16))
    for my in (-8.3, -5.1, -1.9, 1.15):
        add_box(bm_frames, (6.15, my, z0 + h * 0.5), (0.20, 0.14, h))
    add_box(bm_p_glass, (6.15, -3.55, z0 + h * 0.5), (0.035, 9.4, h - 0.14))

    # Exterior sky-terrace champagne-bronze fins outside the right panoramic terrace (matching photo 04!)
    for my in (-6.6, -4.0, -1.4, 1.2):
        add_box(bm_frames, (8.6, my, z0 + h * 0.55), (0.68, 0.26, h * 1.15))

    link_mesh_obj("Penthouse_Bronze_Glazing_Frames", bm_frames, col, mats["bronze"], bevel_width=0.012)
    link_mesh_obj("Penthouse_Sliding_Glass_Panels", bm_p_glass, col, mats["clear_glass"])

    # Soft pleated sheer ivory drapery tucked cleanly at back-right glass corner
    bm_curt = bmesh.new()
    for i in range(8):
        yy = 0.88 - i * 0.095
        xx = 5.84 + math.sin(i * 1.5) * 0.045
        add_box(bm_curt, (xx, yy, z0 + h * 0.49), (0.12, 0.075, h - 0.08))
    link_mesh_obj("Penthouse_Sheer_Drapery", bm_curt, col, mats["curtain"], smooth=True)

    # Floating American Walnut Credenza (inside back-left niche)
    bm_cred = bmesh.new()
    add_box(bm_cred, (-2.45, 1.55, z0 + 1.02), (3.65, 0.56, 0.80))
    for k in range(5):
        px = -3.90 + k * 0.725
        add_box(bm_cred, (px, 1.25, z0 + 1.02), (0.695, 0.035, 0.76))
    link_mesh_obj("Penthouse_Walnut_Credenza", bm_cred, col, mats["walnut"], bevel_width=0.010)

    # Low Sculptural L-Shaped Cream Linen Sofa on FULL American Walnut Plinth (including right chaise!)
    bm_plinth = bmesh.new()
    add_box(bm_plinth, (-2.75, -1.72, z0 + 0.09), (1.32, 3.05, 0.18))   # left return
    add_box(bm_plinth, (0.05, -0.78, z0 + 0.09), (4.45, 1.26, 0.18))    # main back span
    add_box(bm_plinth, (1.88, -1.25, z0 + 0.09), (1.22, 1.84, 0.18))    # full chaise plinth!
    link_mesh_obj("Penthouse_Sofa_Walnut_Plinth", bm_plinth, col, mats["walnut"], bevel_width=0.014)

    bm_sofa = bmesh.new()
    add_box(bm_sofa, (-3.26, -1.72, z0 + 0.47), (0.30, 3.02, 0.60))
    add_box(bm_sofa, (-0.52, -0.24, z0 + 0.47), (5.52, 0.28, 0.60))
    # Plush seats (non-overlapping exact tolerances — zero z-fighting!)
    add_box(bm_sofa, (-2.62, -2.52, z0 + 0.32), (1.02, 1.36, 0.27))
    add_box(bm_sofa, (-2.62, -1.10, z0 + 0.32), (1.02, 1.38, 0.27))
    add_box(bm_sofa, (-1.20, -0.86, z0 + 0.32), (1.68, 1.02, 0.27))
    add_box(bm_sofa, (0.46, -0.86, z0 + 0.32), (1.56, 1.02, 0.27))
    add_box(bm_sofa, (1.88, -1.25, z0 + 0.32), (1.18, 1.80, 0.27))
    # Soft back cushions
    add_box(bm_sofa, (-2.96, -2.22, z0 + 0.64), (0.26, 1.12, 0.42))
    add_box(bm_sofa, (-2.96, -1.04, z0 + 0.64), (0.26, 1.12, 0.42))
    add_box(bm_sofa, (-1.48, -0.44, z0 + 0.64), (1.32, 0.26, 0.42))
    add_box(bm_sofa, (-0.08, -0.44, z0 + 0.64), (1.32, 0.26, 0.42))
    add_box(bm_sofa, (1.30, -0.44, z0 + 0.64), (1.32, 0.26, 0.42))
    link_mesh_obj("Penthouse_Sofa_Linen", bm_sofa, col, mats["linen"], smooth=True, bevel_width=0.055)

    # Organic Naturally-Slouched Terracotta Throw Pillows (subdivided cushions tilted gently back)
    bm_pil = bmesh.new()
    pillow_specs = [
        ((-2.62, -1.96, z0 + 0.60), (0.14, 0.46, 0.42), 0.26, 0.0, -0.22),
        ((-2.44, -1.56, z0 + 0.59), (0.14, 0.44, 0.40), 0.56, 0.0, -0.20),
        ((-1.75, -0.68, z0 + 0.61), (0.46, 0.14, 0.42), -0.18, 0.24, 0.0),
    ]
    for pos, sz, rz, rx_a, ry_a in pillow_specs:
        ret = bmesh.ops.create_icosphere(bm_pil, subdivisions=3, radius=0.5)
        verts = ret["verts"]
        mat_p = (
            Matrix.Translation(Vector(pos))
            @ Matrix.Rotation(rz, 4, "Z")
            @ Matrix.Rotation(ry_a, 4, "Y")
            @ Matrix.Rotation(rx_a, 4, "X")
            @ Matrix.Diagonal((sz[0] * 1.15, sz[1] * 1.12, sz[2] * 1.12, 1.0))
        )
        for v in verts:
            # Subtle square cushion pinch
            v.co = Vector((
                v.co.x * (1.0 + 0.12 * (1.0 - abs(v.co.y))),
                v.co.y * (1.0 + 0.18 * abs(v.co.z)),
                v.co.z * (1.0 + 0.18 * abs(v.co.y)),
            ))
            v.co = mat_p @ v.co
    link_mesh_obj("Penthouse_Terracotta_Pillows", bm_pil, col, mats["terracotta"], smooth=True)

    # Paired Sculptural Round Honed Travertine Coffee Tables
    bm_tab = bmesh.new()
    t1x, t1y, t1r, t1h = -0.35, -2.55, 0.66, 0.37
    add_elliptical_prism(bm_tab, t1r, t1r, z0 + t1h - 0.065, z0 + t1h, segs=40, cx=t1x, cy=t1y)
    add_box(bm_tab, (t1x, t1y, z0 + (t1h - 0.065) * 0.5), (t1r * 1.14, 0.105, t1h - 0.065), rot_z=0.35)
    add_box(bm_tab, (t1x, t1y, z0 + (t1h - 0.065) * 0.5), (0.105, t1r * 1.14, t1h - 0.065), rot_z=0.35)
    t2x, t2y, t2r, t2h = 0.60, -2.24, 0.44, 0.48
    add_elliptical_prism(bm_tab, t2r, t2r, z0 + t2h - 0.06, z0 + t2h, segs=36, cx=t2x, cy=t2y)
    add_box(bm_tab, (t2x, t2y, z0 + (t2h - 0.06) * 0.5), (t2r * 1.08, 0.09, t2h - 0.06), rot_z=-0.22)
    add_box(bm_tab, (t2x, t2y, z0 + (t2h - 0.06) * 0.5), (0.09, t2r * 1.08, t2h - 0.06), rot_z=-0.22)
    link_mesh_obj("Penthouse_Travertine_Tables", bm_tab, col, mats["travertine"], smooth=True, bevel_width=0.012)

    bm_book = bmesh.new()
    add_box(bm_book, (t1x - 0.16, t1y - 0.05, z0 + t1h + 0.024), (0.34, 0.42, 0.044), rot_z=0.18)
    link_mesh_obj("Penthouse_Monograph_Book", bm_book, col, mats["dark_book"], bevel_width=0.004)

    bm_bowl = bmesh.new()
    add_elliptical_prism(bm_bowl, 0.14, 0.14, z0 + t1h, z0 + t1h + 0.088, segs=24, cx=t1x + 0.24, cy=t1y + 0.14)
    link_mesh_obj("Penthouse_Stone_Bowl", bm_bowl, col, mats["travertine"], smooth=True, bevel_width=0.015)

    # Minimalist Sand & Clay Architectural Relief Artwork
    bm_art_base = bmesh.new()
    art_x, art_y, art_z = 1.25, 1.06, z0 + 2.34
    add_box(bm_art_base, (art_x, art_y, art_z), (1.38, 0.05, 1.66))
    add_box(bm_art_base, (art_x - 0.22, art_y - 0.032, art_z - 0.18), (0.72, 0.04, 1.05))
    add_box(bm_art_base, (art_x + 0.18, art_y - 0.028, art_z - 0.42), (0.66, 0.035, 0.56))
    link_mesh_obj("Penthouse_Relief_Art_Sand", bm_art_base, col, mats["plaster"], bevel_width=0.008)

    bm_art_clay = bmesh.new()
    add_box(bm_art_clay, (art_x + 0.34, art_y - 0.038, art_z + 0.36), (0.44, 0.042, 0.70))
    link_mesh_obj("Penthouse_Relief_Art_Clay", bm_art_clay, col, mats["art_clay"], bevel_width=0.008)

    # Tall Monolithic Travertine Pedestal + Hand-Thrown Ceramic Vessel + Connected Branching Olive Sprigs
    px, py = 3.55, 0.55
    bm_ped = bmesh.new()
    add_box(bm_ped, (px, py, z0 + 0.62), (0.50, 0.50, 1.24))
    link_mesh_obj("Penthouse_Travertine_Plinth", bm_ped, col, mats["travertine"], bevel_width=0.012)

    bm_vase = bmesh.new()
    # Sculpted rounded ceramic jar profile
    vase_r = [(0.09, 0.0), (0.165, 0.10), (0.175, 0.20), (0.135, 0.28), (0.075, 0.33), (0.082, 0.36)]
    rings = []
    for rv, hv in vase_r:
        ring = [bm_vase.verts.new((px + rv * math.cos(2 * math.pi * k / 24),
                                   py + rv * math.sin(2 * math.pi * k / 24),
                                   z0 + 1.24 + hv)) for k in range(24)]
        rings.append(ring)
    for r_i in range(len(rings) - 1):
        for k in range(24):
            kn = (k + 1) % 24
            bm_vase.faces.new((rings[r_i][k], rings[r_i][kn], rings[r_i + 1][kn], rings[r_i + 1][k]))
    bm_vase.faces.new(list(reversed(rings[0])))
    link_mesh_obj("Penthouse_Ceramic_Vessel", bm_vase, col, mats["ceramic"], smooth=True)

    # Real connected tapered stems + attached elliptical leaves
    bm_stems = bmesh.new()
    bm_leaves = bmesh.new()
    base_pt = Vector((px, py, z0 + 1.56))
    branches = [
        [base_pt, base_pt + Vector((-0.14, -0.05, 0.28)), base_pt + Vector((-0.32, -0.09, 0.52)), base_pt + Vector((-0.44, -0.11, 0.66))],
        [base_pt, base_pt + Vector((0.06, -0.06, 0.26)), base_pt + Vector((0.18, -0.10, 0.48)), base_pt + Vector((0.26, -0.12, 0.62))],
        [base_pt, base_pt + Vector((-0.05, 0.04, 0.30)), base_pt + Vector((-0.12, 0.08, 0.56)), base_pt + Vector((-0.18, 0.10, 0.74))],
    ]
    for b_idx, pts in enumerate(branches):
        for s_i in range(len(pts) - 1):
            p0, p1 = pts[s_i], pts[s_i + 1]
            add_tapered_segment(bm_stems, p0, p1, 0.0085 - s_i * 0.002, 0.006 - s_i * 0.0018, segs=6)
            # Pair of olive leaves attached directly along each stem segment
            for f in (0.35, 0.72, 1.0):
                lp = p0.lerp(p1, f)
                for side in (-1.0, 1.0):
                    ang = b_idx * 1.1 + s_i * 0.8 + side * 0.9
                    offset = Vector((math.cos(ang) * 0.036, math.sin(ang) * 0.036, 0.012))
                    add_box(bm_leaves, lp + offset, (0.072, 0.022, 0.006), rot_z=ang, rot_y=0.25 * side)
    link_mesh_obj("Penthouse_Olive_Stems", bm_stems, col, mats["bark"], smooth=True)
    link_mesh_obj("Penthouse_Olive_Leaves", bm_leaves, col, mats["foliage"], smooth=True)


# ---------------------------------------------------------------------------
# Waterfront Environment & Detailed Skyline Context
# ---------------------------------------------------------------------------
def build_environment(col, mats):
    # 1. Vast Calm Canal Plane (8000m so horizon melts smoothly into golden haze — never a sharp box edge!)
    bm_w = bmesh.new()
    bmesh.ops.create_grid(
        bm_w, x_segments=32, y_segments=32, size=8000.0,
        matrix=Matrix.Translation((0.0, 0.0, WATER_Z))
    )
    link_mesh_obj("Water_Canal", bm_w, col, mats["water"], smooth=True)

    # 2. Curved Travertine Waterfront Promenade & Embankment
    bm_prom = bmesh.new()
    add_rounded_rect_slab(bm_prom, 72.0, 44.0, 26.0, -2.0, PROMENADE_Z, corner_segs=14, cx=12.0, cy=14.0)
    add_rounded_rect_slab(bm_prom, 220.0, 95.0, 36.0, -2.0, PROMENADE_Z - 0.1, corner_segs=10, cx=115.0, cy=85.0)
    link_mesh_obj("Waterfront_Promenade", bm_prom, col, mats["travertine"], bevel_width=0.08)

    bm_opp = bmesh.new()
    add_rounded_rect_slab(bm_opp, 280.0, 340.0, 36.0, -2.0, 1.5, corner_segs=8, cx=-490.0, cy=110.0)
    link_mesh_obj("Canal_Opposite_Bank", bm_opp, col, mats["travertine"])

    # Promenade waterfront dark bronze railing posts & top bar
    bm_prail = bmesh.new()
    for i in range(44):
        th = -math.pi * 0.92 + i * (math.pi * 0.86 / 43.0)
        px = 12.0 + 70.5 * math.cos(th)
        py = 14.0 + 42.5 * math.sin(th)
        if py < 6.0:
            add_box(bm_prail, (px, py, PROMENADE_Z + 0.55), (0.08, 0.08, 1.1))
    link_mesh_obj("Promenade_Railing_Posts", bm_prail, col, mats["dark_bronze"])

    # 3. Architectural Palm Trees along Promenade & Podium Terraces
    bm_trunks = bmesh.new()
    bm_fronds = bmesh.new()
    palm_spots = [
        (-30.0, -22.5, PROMENADE_Z, 7.2), (-20.0, -24.0, PROMENADE_Z, 7.8),
        (-10.0, -24.5, PROMENADE_Z, 6.9), (10.0, -24.2, PROMENADE_Z, 7.6),
        (21.0, -23.5, PROMENADE_Z, 8.1), (32.0, -22.0, PROMENADE_Z, 7.4),
        (44.0, -18.5, PROMENADE_Z, 7.9), (-39.0, -18.0, PROMENADE_Z, 7.0),
        (-24.0, -13.5, 10.6, 5.4), (-17.5, -14.8, 10.6, 5.8),
        (17.0, -14.2, 10.6, 5.9), (24.5, -12.5, 10.6, 5.5),
        (-13.0, -11.5, 14.8, 4.9), (14.5, -11.2, 14.8, 5.2),
        (20.5, -8.0, 14.8, 5.0),
    ]
    for px, py, pz, ph in palm_spots:
        add_elliptical_prism(bm_trunks, 0.24, 0.24, pz, pz + ph, segs=8, cx=px, cy=py)
        for f in range(9):
            ang = f * (2.0 * math.pi / 9.0) + (px * 0.13)
            fx = px + math.cos(ang) * 1.48
            fy = py + math.sin(ang) * 1.48
            fz = pz + ph + 0.15
            mat_f = (
                Matrix.Translation((fx, fy, fz))
                @ Matrix.Rotation(ang, 4, "Z")
                @ Matrix.Rotation(math.radians(24.0), 4, "Y")
                @ Matrix.Diagonal((2.9, 0.56, 0.11, 1.0))
            )
            bmesh.ops.create_cube(bm_fronds, size=1.0, matrix=mat_f)

    link_mesh_obj("Environment_Palm_Trunks", bm_trunks, col, mats["bark"], smooth=True)
    link_mesh_obj("Environment_Palm_Fronds", bm_fronds, col, mats["foliage"], smooth=True)

    # 4. Multi-Plan Distant Skyline Towers (with stepped tops, window bands, right-horizon depth too!)
    bm_sky_t = bmesh.new()
    bm_sky_g = bmesh.new()
    rng = random.Random(2028)
    skyline_clusters = [
        # Left distant waterfront skyline across canal
        (-240, 175, 18, 20, 68), (-205, 195, 20, 22, 96), (-170, 225, 22, 18, 114),
        (-138, 210, 18, 20, 88), (-112, 260, 24, 24, 124), (-275, 130, 20, 18, 76),
        (-310, 105, 18, 18, 62), (-188, 290, 26, 22, 98), (-88, 315, 22, 22, 84),
        # Far center-back hazy skyline
        (-25, 380, 24, 20, 96), (40, 410, 26, 22, 108), (105, 340, 22, 24, 88),
        # Right distant waterfront skyline (also visible cleanly through the penthouse right panoramic glazing!)
        (165, 165, 22, 20, 86), (205, 185, 24, 22, 108), (245, 145, 20, 20, 82),
        (285, 110, 26, 24, 102), (225, 250, 28, 22, 116), (320, 165, 24, 22, 92),
        (280, -35, 22, 20, 94), (335, -70, 26, 22, 110), (310, 35, 24, 20, 88),
        (390, -15, 28, 24, 118), (430, 60, 26, 22, 104), (360, -140, 22, 20, 78),
        # Opposite bank low-rise coastal villas
        (-225, -55, 18, 16, 14), (-245, -20, 20, 16, 16), (-235, 25, 18, 18, 15),
        (-265, -80, 22, 18, 18), (-255, 65, 20, 16, 20),
    ]
    for sx, sy, sw, sd, sh in skyline_clusters:
        rz = rng.uniform(-0.22, 0.22)
        # Main shaft + upper architectural setback tier
        add_box(bm_sky_t, (sx, sy, sh * 0.44), (sw, sd, sh * 0.88), rot_z=rz)
        add_box(bm_sky_t, (sx, sy, sh * 0.94), (sw * 0.78, sd * 0.78, sh * 0.14), rot_z=rz)
        add_box(bm_sky_g, (sx, sy, sh + 1.4), (sw * 0.62, sd * 0.62, 2.8), rot_z=rz)

    link_mesh_obj("Skyline_Distant_Towers", bm_sky_t, col, mats["skyline"])
    link_mesh_obj("Skyline_Distant_Crowns", bm_sky_g, col, mats["tower_glass"])


# ---------------------------------------------------------------------------
# Coordinated Golden-Hour Sky & Balanced Exterior/Interior Lighting
# ---------------------------------------------------------------------------
def build_lighting(col):
    scene = bpy.context.scene

    # World: Blender 5.3 MULTIPLE_SCATTERING Golden-Hour Sky
    # Low warm sunset sun positioned in the East-South-East (+X, slightly +Y) so:
    # 1) Exterior shots get warm apricot-gold sunset glow on the right horizon & gleaming bronze ribs
    # 2) Inside the penthouse, looking out the right panoramic glass (+X) reveals the glowing golden sunset sky!
    # 3) Direct oblique golden sunlight pours through the right panoramic windows across the travertine floor!
    world = bpy.data.worlds.new("World_Golden_Hour")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sun_elev_deg = 7.2
    sun_rot_deg = -102.0  # warm golden glow right outside the right panoramic terrace (+X)!
    sky.sun_elevation = math.radians(sun_elev_deg)
    sky.sun_rotation = math.radians(sun_rot_deg)
    sky.altitude = 40.0
    sky.air_density = 1.55
    sky.aerosol_density = 3.2   # rich apricot-gold warm desert horizon haze
    sky.ozone_density = 1.45
    bg.inputs["Strength"].default_value = 0.095
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Matching Primary Golden-Hour Sun Lamp shining from (+X, -0.25*Y, +Z) -> (-X, +0.25*Y, -Z)
    sun_data = bpy.data.lights.new("Sun_Golden_Hour", type="SUN")
    sun_data.energy = 3.6
    sun_data.angle = math.radians(1.6)
    sun_data.use_temperature = True
    sun_data.temperature = 3500.0
    sun_obj = bpy.data.objects.new("Sun_Golden_Hour", sun_data)
    col.objects.link(sun_obj)
    az = math.radians(78.0)  # coming strongly from right (+X) and slightly front (-Y)
    el = math.radians(11.0)  # low enough to enter deep across penthouse floor & light the credenza niche!
    sun_dir = Vector((-math.cos(el) * math.sin(az),
                       math.cos(el) * math.cos(az),
                      -math.sin(el)))
    sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    # Subtle Warm Interior Bounce & Directional Window Key (calibrated so walls have depth & warm shadows!)
    def add_interior_area(name, loc, target, energy, sx, sy, kelvin=3400.0, spread_deg=90.0):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = energy
        ld.use_temperature = True
        ld.temperature = kelvin
        ld.spread = math.radians(spread_deg)
        lo = bpy.data.objects.new(name, ld)
        col.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lo.visible_glossy = False
        return lo

    z0 = PENTHOUSE_Z
    # Directional warm window key from right panoramic glazing casting sculptural shadows across sofa & floor
    add_interior_area(
        "Penthouse_Window_Golden_Key",
        (5.5, -2.8, z0 + 2.4), (-2.2, -1.6, z0 + 0.4),
        energy=290.0, sx=5.4, sy=2.8, kelvin=3300.0, spread_deg=56.0
    )
    # Very gentle warm ambient sky fill from front open terrace so left hallway shadows stay readable (never black, never blown!)
    add_interior_area(
        "Penthouse_Terrace_Bounce",
        (-0.5, -7.2, z0 + 2.8), (-0.8, 0.5, z0 + 1.1),
        energy=95.0, sx=4.8, sy=2.6, kelvin=4300.0, spread_deg=115.0
    )

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.10


# ---------------------------------------------------------------------------
# Smooth Continuous Camera Flight (Desktop 16:9 + Mobile 9:16)
# ---------------------------------------------------------------------------
def smooth_fcurves(obj):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
    if not bag:
        return
    for fc in bag.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


def build_cameras(col):
    scene = bpy.context.scene

    target = bpy.data.objects.new("Camera_Target", None)
    target.empty_display_type = "PLAIN_AXES"
    col.objects.link(target)

    cam_data = bpy.data.cameras.new("Camera_Hero_Data")
    cam_data.sensor_width = 36.0
    cam_data.lens = 28.0
    cam_data.clip_start = 0.15
    cam_data.clip_end = 10000.0
    cam = bpy.data.objects.new("Camera_Hero", cam_data)
    col.objects.link(cam)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    scene.camera = cam

    # Upgraded v2 Desktop 16:9 Trajectory:
    # - Frame 1 (0%): Full skyscraper from stepped podium & reflective canal up to asymmetric open crown,
    #   positioned cleanly right-of-center with wide calm sky & water on the left third!
    # - Frame 91 (38%): Sweeping ascending arc along curved champagne-bronze shaft
    # - Frame 120 (50%): Iconic open bronze crown ("An open / crown.")
    # - Frame 142-164 (59-68%): Gliding centered straight through the 5.26m bronze portal & wide-open sliding terrace doors!
    # - Frame 187-240 (78-100%): Calm architectural framing of the ENTIRE penthouse salon (full sofa, tables, relief art, olive plinth & golden sunset terrace on right!)
    desktop_keys = [
        # (frame, cam_xyz, target_xyz, lens_mm)
        (1,   (-72.0, -238.0,  34.0),  (-24.0,   0.0,  68.0), 28.0),
        (29,  (-60.0, -204.0,  46.0),  (-18.0,   0.0,  78.0), 29.0),
        (64,  (-42.0, -142.0,  78.0),  (-10.0,  -2.0, 102.0), 30.0),
        (91,  (-28.0,  -92.0, 114.0),  ( -6.0,  -4.0, 127.0), 31.0),
        (120, (-13.0,  -48.0, 134.8),  ( -2.5,  -6.0, 133.5), 31.0),
        (142, ( -1.8,  -21.0, 128.4),  (  0.0,  -3.5, 127.1), 29.0),
        (154, ( -0.2,  -12.5, 127.65), (  0.2,  -2.0, 126.9), 28.0),
        (164, (  0.0,   -8.2, 127.35), (  0.3,  -1.4, 126.85), 27.0),
        (188, ( -1.3,   -7.5, 127.20), (  0.6,  -0.9, 126.85), 26.0),
        (218, ( -2.2,   -7.0, 127.14), (  0.9,  -0.7, 126.85), 25.5),
        (240, ( -2.4,   -6.8, 127.14), (  0.95, -0.65,126.85), 25.5),
    ]
    for fr, cloc, tloc, lens in desktop_keys:
        cam.location = Vector(cloc)
        cam.keyframe_insert("location", frame=fr)
        target.location = Vector(tloc)
        target.keyframe_insert("location", frame=fr)
        cam_data.lens = lens
        cam_data.keyframe_insert("lens", frame=fr)

    smooth_fcurves(cam)
    smooth_fcurves(target)
    smooth_fcurves(cam_data)

    # Mobile 9:16 Vertical Camera (keeps entire tower, crown & living salon centered with zero horizontal clipping!)
    t_mob = bpy.data.objects.new("Camera_Mobile_Target", None)
    col.objects.link(t_mob)
    cm_data = bpy.data.cameras.new("Camera_Mobile_Data")
    cm_data.sensor_width = 36.0
    cm_data.sensor_fit = "VERTICAL"
    cm_data.lens = 26.0
    cm_data.clip_start = 0.15
    cm_data.clip_end = 10000.0
    c_mob = bpy.data.objects.new("Camera_Mobile", cm_data)
    col.objects.link(c_mob)
    con_m = c_mob.constraints.new("TRACK_TO")
    con_m.target = t_mob
    con_m.track_axis = "TRACK_NEGATIVE_Z"
    con_m.up_axis = "UP_Y"

    mobile_keys = [
        (1,   (-44.0, -258.0,  34.0),  (  0.0,   0.0,  72.0), 26.0),
        (29,  (-36.0, -218.0,  48.0),  (  0.0,   0.0,  82.0), 26.5),
        (64,  (-26.0, -150.0,  82.0),  (  0.0,  -2.0, 106.0), 27.0),
        (91,  (-18.0,  -98.0, 116.0),  (  0.0,  -4.0, 127.0), 27.0),
        (120, ( -8.0,  -54.0, 135.2),  (  0.0,  -6.0, 133.8), 26.0),
        (142, ( -1.2,  -22.0, 128.4),  (  0.0,  -3.5, 127.1), 24.5),
        (154, ( -0.1,  -12.5, 127.65), (  0.0,  -2.0, 126.9), 23.0),
        (164, (  0.0,   -8.2, 127.35), (  0.0,  -1.4, 126.85), 22.0),
        (188, ( -0.8,   -7.6, 127.20), (  0.2,  -1.0, 126.85), 21.0),
        (218, ( -1.5,   -7.3, 127.14), (  0.4,  -0.8, 126.85), 21.0),
        (240, ( -1.65,  -7.1, 127.14), (  0.45, -0.75,126.85), 21.0),
    ]
    for fr, cloc, tloc, lens in mobile_keys:
        c_mob.location = Vector(cloc)
        c_mob.keyframe_insert("location", frame=fr)
        t_mob.location = Vector(tloc)
        t_mob.keyframe_insert("location", frame=fr)
        cm_data.lens = lens
        cm_data.keyframe_insert("lens", frame=fr)

    smooth_fcurves(c_mob)
    smooth_fcurves(t_mob)
    smooth_fcurves(cm_data)
    return cam, c_mob


def configure_default_render(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    if hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 48
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True


# ---------------------------------------------------------------------------
# Standalone Simplified Architectural Study Model (for GLB + WebGL fallbacks)
# ---------------------------------------------------------------------------
def build_standalone_study_blend():
    scene = reset_scene()
    col_model = get_or_create_collection("Tower_Study_Model")
    col_light = get_or_create_collection("Study_Lighting")
    mats = build_materials()

    build_tower_architecture(col_model, mats, include_interior_portal=False)

    # Clean travertine architectural plinth under podium
    bm_base = bmesh.new()
    add_rounded_rect_slab(bm_base, 41.0, 28.0, 11.0, 0.0, PROMENADE_Z, corner_segs=12, cx=0.0, cy=2.0)
    link_mesh_obj("Study_Presentation_Base", bm_base, col_model, mats["travertine"], bevel_width=0.08)

    # Obsidian-green studio world (#101916)
    world = bpy.data.worlds.new("World_Study_Obsidian")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.0052, 0.0096, 0.0079, 1.0)
    bg.inputs["Strength"].default_value = 0.42
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    def add_studio_light(name, loc, target, energy, sz, kelvin):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.size = sz
        ld.energy = energy
        ld.use_temperature = True
        ld.temperature = kelvin
        lo = bpy.data.objects.new(name, ld)
        col_light.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lo.visible_glossy = False

    center = Vector((0.0, 0.0, 74.0))
    add_studio_light("Study_Key", (145, -165, 165), center, 440000.0, 90.0, 3800.0)
    add_studio_light("Study_Fill", (-175, -110, 95), center, 175000.0, 120.0, 6200.0)
    add_studio_light("Study_Rim", (-70, 185, 195), center, 280000.0, 80.0, 3400.0)

    cam_d = bpy.data.cameras.new("Camera_Study_Data")
    cam_d.lens = 50.0
    cam_d.clip_end = 2000.0
    cam = bpy.data.objects.new("Camera_Study", cam_d)
    col_light.objects.link(cam)
    cam.location = Vector((112, -215, 92))
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.20
    configure_default_render(scene)

    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_STUDY)
    print(f"[OK] Saved standalone study model v2: {OUT_STUDY} ({len(bpy.data.objects)} objects)")


def main():
    os.makedirs(SCRIPT_DIR, exist_ok=True)
    scene = reset_scene()

    col_env = get_or_create_collection("Environment")
    col_tower = get_or_create_collection("Tower_Architecture")
    col_room = get_or_create_collection("Penthouse_Interior")
    col_lc = get_or_create_collection("Lighting_And_Camera")

    mats = build_materials()
    build_environment(col_env, mats)
    build_tower_architecture(col_tower, mats, include_interior_portal=True)
    build_penthouse_interior(col_room, mats)
    build_lighting(col_lc)
    build_cameras(col_lc)
    configure_default_render(scene)

    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_SCENE)
    total_verts = sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH")
    print(f"[OK] Saved full scene v2: {OUT_SCENE} ({len(bpy.data.objects)} objects, {total_verts} verts)")

    build_standalone_study_blend()


if __name__ == "__main__":
    main()
