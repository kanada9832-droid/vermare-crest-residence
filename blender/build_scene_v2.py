"""
VERMARE Private Real Estate — The Crest Residence (v2 Photoreal Upgrade — Pass 2)
Separate working scene builder preserving v1 (`build_scene.py`, `crest_residence_scene.blend`) untouched.

Saves:
  - blender/crest_residence_scene_v2.blend   (240 frames @ 24fps, Camera_Hero + Camera_Mobile)
"""

import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Matrix
from bpy_extras import anim_utils


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_SCENE_V2 = os.path.join(SCRIPT_DIR, "crest_residence_scene_v2.blend")

# ---------------------------------------------------------------------------
# Architectural Constants (identical tower silhouette to v1 so GLB stays synced)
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
MEZZ_TOP_Z = PENTHOUSE_Z + 9.2                       # 134.55 m
DRUM_TOP_Z = PENTHOUSE_Z + 10.6                      # 135.95 m


def crown_z_at(theta: float) -> float:
    """Signature sweeping asymmetric open bronze crown (higher +X right, lower -X left)."""
    return PENTHOUSE_Z + 14.4 + 9.4 * math.cos(theta - 0.14)


# ---------------------------------------------------------------------------
# Scene & Mesh Helpers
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


def link_mesh_obj(name: str, bm: bmesh.types.BMesh, col, mat=None, smooth=False,
                  bevel_width=0.0, bevel_segs=2, subsurf=0):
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
        bev.segments = bevel_segs
        bev.limit_method = "ANGLE"
        bev.angle_limit = math.radians(32.0)
    if subsurf > 0:
        ss = obj.modifiers.new("Subsurf", "SUBSURF")
        ss.levels = subsurf
        ss.render_levels = subsurf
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


def add_polygon_prism(bm, pts_2d, z0, z1):
    bot = [bm.verts.new((x, y, z0)) for x, y in pts_2d]
    top = [bm.verts.new((x, y, z1)) for x, y in pts_2d]
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)


def sample_catmull_rom(ctrl_pts, samples_per_seg=6):
    """Smoothly interpolates a shoreline polyline so canal banks curve organically."""
    out = []
    n = len(ctrl_pts)
    for i in range(n - 1):
        p0 = Vector(ctrl_pts[max(0, i - 1)])
        p1 = Vector(ctrl_pts[i])
        p2 = Vector(ctrl_pts[i + 1])
        p3 = Vector(ctrl_pts[min(n - 1, i + 2)])
        for s in range(samples_per_seg):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            pt = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            out.append((pt.x, pt.y))
    out.append(ctrl_pts[-1])
    return out


def add_tapered_segment(bm, p0: Vector, p1: Vector, r0: float, r1: float, segs=8):
    v = p1 - p0
    if v.length < 1e-5:
        return
    z_axis = v.normalized()
    up = Vector((0, 0, 1)) if abs(z_axis.z) < 0.95 else Vector((1, 0, 0))
    x_axis = up.cross(z_axis).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    v0, v1 = [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        dir_r = x_axis * math.cos(a) + y_axis * math.sin(a)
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
    add_polygon_prism(bm, pts, z0, z1)


# ---------------------------------------------------------------------------
# Calibrated Luminous Golden-Hour Aerial Perspective (matches physical sky horizon!)
# ---------------------------------------------------------------------------
def add_aerial_haze(nt, bsdf_out, out_node, start_dist=320.0, end_dist=2500.0, max_fac=0.92,
                    haze_col=(0.94, 0.86, 0.74, 1.0), haze_strength=1.06):
    """Smooth atmospheric scatter blending distant architecture into warm golden-cream
    horizon air matching the physical Multiple Scattering sky horizon radiance."""
    cam = nt.nodes.new("ShaderNodeCameraData")
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.clamp = True
    rng.interpolation_type = "SMOOTHSTEP"
    rng.inputs["From Min"].default_value = start_dist
    rng.inputs["From Max"].default_value = end_dist
    rng.inputs["To Min"].default_value = 0.0
    rng.inputs["To Max"].default_value = max_fac

    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.35

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = haze_col
    em.inputs["Strength"].default_value = haze_strength

    mix_s = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(cam.outputs["View Z Depth"], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], mix_s.inputs["Fac"])
    nt.links.new(bsdf_out, mix_s.inputs[1])
    nt.links.new(em.outputs["Emission"], mix_s.inputs[2])
    nt.links.new(mix_s.outputs["Shader"], out_node.inputs["Surface"])


# ---------------------------------------------------------------------------
# Photorealistic PBR Materials (calibrated to VERMARE gallery photos)
# ---------------------------------------------------------------------------
def build_materials():
    mats = {}

    def new_mat(name, haze=False, haze_start=260.0, haze_end=2100.0, haze_max=0.92):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (900, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (260, 0)
        if haze:
            add_aerial_haze(nt, bsdf.outputs["BSDF"], out, haze_start, haze_end, haze_max)
        else:
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m, nt, bsdf

    # 1. Luminous Satin Brushed Champagne Bronze (matches warm champagne sheen of Photos 03 & 08!)
    m, nt, bsdf = new_mat("Mat_Champagne_Bronze")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (18.0, 18.0, 0.65)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 28.0
    noise.inputs["Detail"].default_value = 7.0
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.22
    ramp_col.color_ramp.elements[0].color = (0.58, 0.45, 0.30, 1.0)
    ramp_col.color_ramp.elements[1].position = 0.80
    ramp_col.color_ramp.elements[1].color = (0.82, 0.68, 0.49, 1.0)
    ramp_r = nt.nodes.new("ShaderNodeMapRange")
    ramp_r.inputs["To Min"].default_value = 0.19
    ramp_r.inputs["To Max"].default_value = 0.31
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.022
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp_col.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], ramp_r.inputs["Value"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Metallic"].default_value = 0.88
    if "Anisotropic" in bsdf.inputs:
        bsdf.inputs["Anisotropic"].default_value = 0.55
    bsdf.inputs["Coat Weight"].default_value = 0.26
    bsdf.inputs["Coat Roughness"].default_value = 0.07
    mats["bronze"] = m

    # 2. Warm Architectural Bronze Parapet / Fascia Trim (matches upper crown drum in Photo 08!)
    m, nt, bsdf = new_mat("Mat_Warm_Bronze_Trim")
    bsdf.inputs["Base Color"].default_value = (0.46, 0.37, 0.27, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.82
    bsdf.inputs["Roughness"].default_value = 0.26
    bsdf.inputs["Coat Weight"].default_value = 0.22
    mats["bronze_trim"] = m

    # 3. Deep Bronze Spandrel / Window Mullion
    m, nt, bsdf = new_mat("Mat_Dark_Bronze")
    bsdf.inputs["Base Color"].default_value = (0.24, 0.19, 0.145, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.78
    bsdf.inputs["Roughness"].default_value = 0.30
    mats["dark_bronze"] = m

    # 4. Honed Cream Roman Travertine (subtle organic mineral veining & fine pores — ZERO zebra stripes!)
    m, nt, bsdf = new_mat("Mat_Travertine_Honed")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.1, 0.32, 0.85)
    n_vein = nt.nodes.new("ShaderNodeTexNoise")
    n_vein.inputs["Scale"].default_value = 4.2
    n_vein.inputs["Detail"].default_value = 11.0
    n_vein.inputs["Roughness"].default_value = 0.68
    n_vein.inputs["Distortion"].default_value = 0.95
    n_pores = nt.nodes.new("ShaderNodeTexNoise")
    n_pores.inputs["Scale"].default_value = 26.0
    n_pores.inputs["Detail"].default_value = 9.0
    n_pores.inputs["Roughness"].default_value = 0.72
    mix_f = nt.nodes.new("ShaderNodeMix")
    mix_f.data_type = "FLOAT"
    mix_f.inputs["Factor"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.55, 0.48, 0.40, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.71, 0.64, 0.54, 1.0)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.44
    r_map.inputs["To Max"].default_value = 0.66
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    nt.links.new(tex.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_vein.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_pores.inputs["Vector"])
    nt.links.new(n_vein.outputs["Fac"], mix_f.inputs["A"])
    nt.links.new(n_pores.outputs["Fac"], mix_f.inputs["B"])
    nt.links.new(mix_f.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(mix_f.outputs["Result"], r_map.inputs["Value"])
    nt.links.new(n_pores.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["travertine"] = m

    # 5. Penthouse Large-Format Honed Travertine Floor Slabs (natural subtle clouding & stone pores!)
    m, nt, bsdf = new_mat("Mat_Travertine_Floor")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 0.85
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Brick Width"].default_value = 1.20
    brick.inputs["Row Height"].default_value = 1.20
    brick.inputs["Color1"].default_value = (0.58, 0.51, 0.42, 1.0)
    brick.inputs["Color2"].default_value = (0.52, 0.46, 0.37, 1.0)
    brick.inputs["Mortar"].default_value = (0.33, 0.28, 0.22, 1.0)
    mp_v = nt.nodes.new("ShaderNodeMapping")
    mp_v.inputs["Scale"].default_value = (0.45, 1.4, 1.0)
    vein = nt.nodes.new("ShaderNodeTexNoise")
    vein.inputs["Scale"].default_value = 2.8
    vein.inputs["Detail"].default_value = 10.0
    vein.inputs["Roughness"].default_value = 0.68
    vein.inputs["Distortion"].default_value = 0.85
    pores = nt.nodes.new("ShaderNodeTexNoise")
    pores.inputs["Scale"].default_value = 22.0
    pores.inputs["Detail"].default_value = 9.0
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs["B"].default_value = (0.47, 0.41, 0.34, 1.0)
    fac_map = nt.nodes.new("ShaderNodeMapRange")
    fac_map.inputs["To Min"].default_value = 0.06
    fac_map.inputs["To Max"].default_value = 0.28
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.36
    r_map.inputs["To Max"].default_value = 0.58
    mix_b = nt.nodes.new("ShaderNodeMix")
    mix_b.data_type = "FLOAT"
    mix_b.inputs["Factor"].default_value = 0.35
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.065
    nt.links.new(tex.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], mp_v.inputs["Vector"])
    nt.links.new(mp_v.outputs["Vector"], vein.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], pores.inputs["Vector"])
    nt.links.new(vein.outputs["Fac"], fac_map.inputs["Value"])
    nt.links.new(brick.outputs["Color"], mix_c.inputs["A"])
    nt.links.new(fac_map.outputs["Result"], mix_c.inputs["Factor"])
    nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(vein.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(brick.outputs["Fac"], mix_b.inputs["A"])
    nt.links.new(pores.outputs["Fac"], mix_b.inputs["B"])
    nt.links.new(mix_b.outputs["Result"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["travertine_floor"] = m

    # 6. Warm Sand-Alabaster Roman Limewash Plaster + Neutral Airy Ceiling Plaster
    m, nt, bsdf = new_mat("Mat_Limewash_Plaster")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.95
    n1.inputs["Detail"].default_value = 10.0
    n1.inputs["Roughness"].default_value = 0.70
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.48, 0.42, 0.35, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.63, 0.56, 0.48, 1.0)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.78
    r_map.inputs["To Max"].default_value = 0.92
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

    m, nt, bsdf = new_mat("Mat_Ceiling_Plaster")
    bsdf.inputs["Base Color"].default_value = (0.62, 0.59, 0.54, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["ceiling_plaster"] = m

    # 7. Straight-Grain Warm American Walnut (credenza, sofa plinth, hallway door)
    m, nt, bsdf = new_mat("Mat_American_Walnut")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (24.0, 24.0, 1.0)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 8.5
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.68
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.085, 0.042, 0.022, 1.0)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.19, 0.10, 0.052, 1.0)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.34
    r_map.inputs["To Max"].default_value = 0.48
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.035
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

    # 8. Woven Cream Belgian Linen (fine cross-hatch weave + matte textile sheen like Photo 05!)
    m, nt, bsdf = new_mat("Mat_Ivory_Linen")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    w_x = nt.nodes.new("ShaderNodeTexWave")
    w_x.wave_type = "BANDS"
    w_x.bands_direction = "X"
    w_x.inputs["Scale"].default_value = 85.0
    w_y = nt.nodes.new("ShaderNodeTexWave")
    w_y.wave_type = "BANDS"
    w_y.bands_direction = "Y"
    w_y.inputs["Scale"].default_value = 85.0
    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "FLOAT"
    mix_w.inputs["Factor"].default_value = 0.5
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.inputs["Scale"].default_value = 7.0
    n_macro.inputs["Detail"].default_value = 7.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.2
    ramp.color_ramp.elements[0].color = (0.58, 0.52, 0.45, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.71, 0.65, 0.57, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.003
    nt.links.new(tex.outputs["Object"], w_x.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], w_y.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], n_macro.inputs["Vector"])
    nt.links.new(w_x.outputs["Fac"], mix_w.inputs["A"])
    nt.links.new(w_y.outputs["Fac"], mix_w.inputs["B"])
    nt.links.new(n_macro.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(mix_w.outputs["Result"], bump.inputs["Height"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.50
    if "Sheen Roughness" in bsdf.inputs:
        bsdf.inputs["Sheen Roughness"].default_value = 0.58
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["linen"] = m

    # 9. Muted Terracotta-Clay Woven Linen (throw pillows — Photo 05 earthy sienna-terracotta!)
    m, nt, bsdf = new_mat("Mat_Terracotta_Linen")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 95.0
    noise.inputs["Detail"].default_value = 8.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.31, 0.135, 0.072, 1.0)
    ramp.color_ramp.elements[1].color = (0.43, 0.21, 0.12, 1.0)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.10
    nt.links.new(tex.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.90
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.45
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["terracotta"] = m

    # 10. Cool Sky-Reflective Low-Iron Curtain-Wall Glass (tower shaft — matches Photo 03 blue-silver reflection!)
    m, nt, bsdf = new_mat("Mat_Tower_Glass")
    bsdf.inputs["Base Color"].default_value = (0.20, 0.30, 0.40, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.44
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Coat Weight"].default_value = 0.88
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    mats["tower_glass"] = m

    # 11. Transparent Sky-Reflective Crown Pavilion Glass (shows warm halo & sky reflection!)
    m, nt, bsdf = new_mat("Mat_Crown_Pavilion_Glass")
    bsdf.inputs["Base Color"].default_value = (0.58, 0.72, 0.84, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.24
    bsdf.inputs["Roughness"].default_value = 0.035
    bsdf.inputs["IOR"].default_value = 1.52
    bsdf.inputs["Transmission Weight"].default_value = 0.80
    bsdf.inputs["Coat Weight"].default_value = 0.82
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    bsdf.inputs["Alpha"].default_value = 0.42
    m.surface_render_method = "BLENDED"
    mats["crown_glass"] = m

    # 12. Ultra-Clear Low-Iron Sliding Door & Balustrade Glass
    m, nt, bsdf = new_mat("Mat_Clear_Glass")
    bsdf.inputs["Base Color"].default_value = (0.90, 0.94, 0.98, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.025
    bsdf.inputs["IOR"].default_value = 1.50
    bsdf.inputs["Transmission Weight"].default_value = 0.94
    bsdf.inputs["Coat Weight"].default_value = 0.58
    bsdf.inputs["Alpha"].default_value = 0.14
    m.surface_render_method = "BLENDED"
    mats["clear_glass"] = m

    # 13. Warm Interior Architectural Glow (chandelier halo & warm lit lobbies/apartments)
    m, nt, bsdf = new_mat("Mat_Warm_Interior_Glow")
    bsdf.inputs["Base Color"].default_value = (0.88, 0.74, 0.54, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.60
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.84, 0.58, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 3.2
    mats["warm_glow"] = m

    # 14. Photorealistic Dubai Creek Water (dual-scale capillary ripples + shimmering golden reflections + horizon mist!)
    m, nt, bsdf = new_mat("Mat_Canal_Water", haze=True, haze_start=320.0, haze_end=2200.0, haze_max=0.94)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    mp1 = nt.nodes.new("ShaderNodeMapping")
    mp1.inputs["Scale"].default_value = (0.14, 0.08, 1.0)
    n_swell = nt.nodes.new("ShaderNodeTexNoise")
    n_swell.inputs["Scale"].default_value = 1.8
    n_swell.inputs["Detail"].default_value = 6.0
    n_swell.inputs["Roughness"].default_value = 0.55

    mp2 = nt.nodes.new("ShaderNodeMapping")
    mp2.inputs["Scale"].default_value = (0.85, 0.45, 1.0)
    n_rip = nt.nodes.new("ShaderNodeTexNoise")
    n_rip.inputs["Scale"].default_value = 14.0
    n_rip.inputs["Detail"].default_value = 9.0
    n_rip.inputs["Roughness"].default_value = 0.62

    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "FLOAT"
    mix_w.inputs["Factor"].default_value = 0.45

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.115
    bump.inputs["Distance"].default_value = 0.12

    nt.links.new(tex.outputs["Object"], mp1.inputs["Vector"])
    nt.links.new(mp1.outputs["Vector"], n_swell.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], mp2.inputs["Vector"])
    nt.links.new(mp2.outputs["Vector"], n_rip.inputs["Vector"])
    nt.links.new(n_swell.outputs["Fac"], mix_w.inputs["A"])
    nt.links.new(n_rip.outputs["Fac"], mix_w.inputs["B"])
    nt.links.new(mix_w.outputs["Result"], bump.inputs["Height"])

    bsdf.inputs["Base Color"].default_value = (0.025, 0.082, 0.095, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.075
    bsdf.inputs["IOR"].default_value = 1.333
    bsdf.inputs["Coat Weight"].default_value = 0.92
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    mats["water"] = m

    # 15. Podium Reflection Pool Water
    m, nt, bsdf = new_mat("Mat_Pool_Water")
    bsdf.inputs["Base Color"].default_value = (0.06, 0.30, 0.36, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.04
    bsdf.inputs["IOR"].default_value = 1.333
    mats["pool_water"] = m

    # 16. Rich Multi-Scale Urban Environment Materials (with luminous aerial haze!)
    # 16a. Waterfront Quay Paving & Textured Urban Ground Carpet
    m, nt, bsdf = new_mat("Mat_Quay_Stone", haze=True, haze_start=260.0, haze_end=1950.0, haze_max=0.94)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 0.08
    brick.inputs["Mortar Size"].default_value = 0.03
    brick.inputs["Color1"].default_value = (0.48, 0.43, 0.36, 1.0)
    brick.inputs["Color2"].default_value = (0.39, 0.36, 0.31, 1.0)
    brick.inputs["Mortar"].default_value = (0.24, 0.23, 0.21, 1.0)
    n_g = nt.nodes.new("ShaderNodeTexNoise")
    n_g.inputs["Scale"].default_value = 0.035
    n_g.inputs["Detail"].default_value = 8.0
    mix_g = nt.nodes.new("ShaderNodeMix")
    mix_g.data_type = "RGBA"
    mix_g.inputs["Factor"].default_value = 0.35
    mix_g.inputs["B"].default_value = (0.32, 0.30, 0.26, 1.0)
    bump_g = nt.nodes.new("ShaderNodeBump")
    bump_g.inputs["Strength"].default_value = 0.08
    nt.links.new(tex.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], n_g.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], mix_g.inputs["A"])
    nt.links.new(n_g.outputs["Fac"], mix_g.inputs["Factor"])
    nt.links.new(mix_g.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(brick.outputs["Fac"], bump_g.inputs["Height"])
    nt.links.new(bump_g.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.80
    mats["quay_stone"] = m

    # 16a2. Dark Granite Waterfront Seawall Coping
    m, nt, bsdf = new_mat("Mat_Seawall_Granite", haze=True, haze_start=260.0, haze_end=1900.0, haze_max=0.92)
    bsdf.inputs["Base Color"].default_value = (0.28, 0.25, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    mats["seawall"] = m

    # 16b. Lush Coastal Park Grass with Organic Variation
    m, nt, bsdf = new_mat("Mat_Lawn_Green", haze=True, haze_start=260.0, haze_end=1900.0, haze_max=0.92)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.14
    n.inputs["Detail"].default_value = 7.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.09, 0.15, 0.065, 1.0)
    ramp.color_ramp.elements[1].color = (0.16, 0.23, 0.10, 1.0)
    nt.links.new(tex.outputs["Object"], n.inputs["Vector"])
    nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["lawn"] = m

    # 16c. Waterfront Asphalt Boulevard & Bridge Deck
    m, nt, bsdf = new_mat("Mat_Road_Asphalt", haze=True, haze_start=260.0, haze_end=1900.0, haze_max=0.92)
    bsdf.inputs["Base Color"].default_value = (0.14, 0.14, 0.145, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    mats["road"] = m

    # 16d. Bridge Light Limestone / Travertine Structure
    m, nt, bsdf = new_mat("Mat_Bridge_Concrete", haze=True, haze_start=260.0, haze_end=1900.0, haze_max=0.92)
    bsdf.inputs["Base Color"].default_value = (0.62, 0.56, 0.48, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.64
    mats["bridge_concrete"] = m

    # 16e. City Building Facade A — Real 2D Architectural Window Grid + Warm Limestone Spandrels!
    m, nt, bsdf = new_mat("Mat_City_Sandstone", haze=True, haze_start=240.0, haze_end=1750.0, haze_max=0.94)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    # Combine X+Y horizontally with Z vertically so brick grid renders crisp windows on ALL 4 building faces!
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    win = nt.nodes.new("ShaderNodeTexBrick")
    win.offset = 0.0
    win.inputs["Scale"].default_value = 0.28
    win.inputs["Brick Width"].default_value = 1.4
    win.inputs["Row Height"].default_value = 1.05
    win.inputs["Mortar Size"].default_value = 0.16
    win.inputs["Mortar Smooth"].default_value = 0.02
    win.inputs["Color1"].default_value = (0.10, 0.16, 0.22, 1.0)   # dark reflective apartment glass
    win.inputs["Color2"].default_value = (0.20, 0.24, 0.26, 1.0)   # shaded interior curtains
    win.inputs["Mortar"].default_value = (0.64, 0.57, 0.48, 1.0)   # sunlit Dubai limestone facade grid!
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.12  # glossy windows
    r_map.inputs["To Max"].default_value = 0.78  # matte limestone piers/slabs
    m_map = nt.nodes.new("ShaderNodeMapRange")
    m_map.inputs["To Min"].default_value = 0.42
    m_map.inputs["To Max"].default_value = 0.02
    bump_w = nt.nodes.new("ShaderNodeBump")
    bump_w.inputs["Strength"].default_value = 0.22
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], win.inputs["Vector"])
    nt.links.new(win.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(win.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(win.outputs["Fac"], m_map.inputs["Value"])
    nt.links.new(win.outputs["Fac"], bump_w.inputs["Height"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(m_map.outputs["Result"], bsdf.inputs["Metallic"])
    nt.links.new(bump_w.outputs["Normal"], bsdf.inputs["Normal"])
    mats["city_sandstone"] = m

    # 16f. City Building Facade B — Sleek Sky-Reflective Curtain-Wall High-Rises (2D mullion grid + sunset glint!)
    m, nt, bsdf = new_mat("Mat_City_Glass_Tower", haze=True, haze_start=240.0, haze_end=1750.0, haze_max=0.94)
    tex = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    add_xy = nt.nodes.new("ShaderNodeMath")
    add_xy.operation = "ADD"
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    win = nt.nodes.new("ShaderNodeTexBrick")
    win.offset = 0.0
    win.inputs["Scale"].default_value = 0.30
    win.inputs["Brick Width"].default_value = 0.85
    win.inputs["Row Height"].default_value = 1.15
    win.inputs["Mortar Size"].default_value = 0.07
    win.inputs["Mortar Smooth"].default_value = 0.01
    win.inputs["Color1"].default_value = (0.14, 0.23, 0.32, 1.0)
    win.inputs["Color2"].default_value = (0.24, 0.30, 0.36, 1.0)
    win.inputs["Mortar"].default_value = (0.42, 0.39, 0.35, 1.0)
    r_map = nt.nodes.new("ShaderNodeMapRange")
    r_map.inputs["To Min"].default_value = 0.08
    r_map.inputs["To Max"].default_value = 0.45
    nt.links.new(tex.outputs["Object"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["X"], add_xy.inputs[0])
    nt.links.new(sep.outputs["Y"], add_xy.inputs[1])
    nt.links.new(add_xy.outputs["Value"], comb.inputs["X"])
    nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs["Vector"], win.inputs["Vector"])
    nt.links.new(win.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(win.outputs["Fac"], r_map.inputs["Value"])
    nt.links.new(r_map.outputs["Result"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.56
    bsdf.inputs["Coat Weight"].default_value = 0.65
    mats["city_glass"] = m

    # 16g. City Coastal Cream Villas & Podium Limestone
    m, nt, bsdf = new_mat("Mat_City_Cream_Villa", haze=True, haze_start=260.0, haze_end=1850.0, haze_max=0.92)
    bsdf.inputs["Base Color"].default_value = (0.68, 0.61, 0.52, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    mats["city_villa"] = m

    # 16h. Marina Yacht White Hull, Teak Deck & Wake Foam
    m, nt, bsdf = new_mat("Mat_Yacht_White", haze=True, haze_start=280.0, haze_end=1800.0, haze_max=0.90)
    bsdf.inputs["Base Color"].default_value = (0.88, 0.87, 0.84, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.16
    bsdf.inputs["Coat Weight"].default_value = 0.6
    mats["yacht_white"] = m

    m, nt, bsdf = new_mat("Mat_Marina_Wood", haze=True, haze_start=280.0, haze_end=1800.0, haze_max=0.90)
    bsdf.inputs["Base Color"].default_value = (0.30, 0.21, 0.13, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.72
    mats["marina_wood"] = m

    m, nt, bsdf = new_mat("Mat_Wake_Foam", haze=True, haze_start=280.0, haze_end=1800.0, haze_max=0.90)
    bsdf.inputs["Base Color"].default_value = (0.86, 0.90, 0.92, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Alpha"].default_value = 0.28
    m.surface_render_method = "BLENDED"
    mats["wake"] = m

    # 17. Interior Accent & Foliage Materials
    m, nt, bsdf = new_mat("Mat_Art_Clay")
    bsdf.inputs["Base Color"].default_value = (0.48, 0.34, 0.26, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    mats["art_clay"] = m

    m, nt, bsdf = new_mat("Mat_Dark_Book")
    bsdf.inputs["Base Color"].default_value = (0.042, 0.048, 0.052, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.56
    mats["dark_book"] = m

    m, nt, bsdf = new_mat("Mat_Book_Pages")
    bsdf.inputs["Base Color"].default_value = (0.80, 0.75, 0.68, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.90
    mats["book_pages"] = m

    m, nt, bsdf = new_mat("Mat_Foliage", haze=True, haze_start=280.0, haze_end=1900.0, haze_max=0.80)
    bsdf.inputs["Base Color"].default_value = (0.095, 0.145, 0.068, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    mats["foliage"] = m

    m, nt, bsdf = new_mat("Mat_Olive_Leaf")
    bsdf.inputs["Base Color"].default_value = (0.15, 0.20, 0.12, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.58
    mats["olive_leaf"] = m

    m, nt, bsdf = new_mat("Mat_Bark", haze=True, haze_start=280.0, haze_end=1900.0, haze_max=0.92)
    bsdf.inputs["Base Color"].default_value = (0.19, 0.15, 0.11, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.86
    mats["bark"] = m

    m, nt, bsdf = new_mat("Mat_Sheer_Curtain")
    bsdf.inputs["Base Color"].default_value = (0.76, 0.71, 0.63, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.88
    bsdf.inputs["Alpha"].default_value = 0.82
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.35
    m.surface_render_method = "BLENDED"
    mats["curtain"] = m

    m, nt, bsdf = new_mat("Mat_Ceramic_Vessel")
    tex = nt.nodes.new("ShaderNodeTexCoord")
    n_c = nt.nodes.new("ShaderNodeTexNoise")
    n_c.inputs["Scale"].default_value = 28.0
    n_c.inputs["Detail"].default_value = 7.0
    b_c = nt.nodes.new("ShaderNodeBump")
    b_c.inputs["Strength"].default_value = 0.06
    nt.links.new(tex.outputs["Object"], n_c.inputs["Vector"])
    nt.links.new(n_c.outputs["Fac"], b_c.inputs["Height"])
    nt.links.new(b_c.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Base Color"].default_value = (0.48, 0.42, 0.35, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.68
    mats["ceramic"] = m

    m, nt, bsdf = new_mat("Mat_Shadow_Gap_Black")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.015, 0.015, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    mats["shadow_gap"] = m

    return mats


# ---------------------------------------------------------------------------
# Upgraded Tower Architecture & Transparent Double-Tier Open Crown
# ---------------------------------------------------------------------------
def build_tower_architecture(col, mats):
    # 1. Stepped 3-Tier Travertine Podium (matching Photo 01 & Photo 07!)
    bm_pod = bmesh.new()
    bm_pod_glass = bmesh.new()
    bm_pod_glow = bmesh.new()
    bm_pod_rail = bmesh.new()
    bm_pod_mull = bmesh.new()

    for rx, ry, z0, z1, yoff in PODIUM_TIERS:
        slab_h = 0.92
        add_rounded_rect_slab(bm_pod, rx, ry, min(rx, ry) * 0.28, z0, z0 + 0.55, corner_segs=10, cx=0.0, cy=yoff)
        add_rounded_rect_slab(bm_pod, rx, ry, min(rx, ry) * 0.28, z1 - slab_h, z1, corner_segs=10, cx=0.0, cy=yoff)
        add_rounded_rect_slab(bm_pod_glass, rx - 1.45, ry - 1.45, min(rx, ry) * 0.24, z0 + 0.55, z1 - slab_h, corner_segs=10, cx=0.0, cy=yoff)
        add_rounded_rect_slab(bm_pod_glow, rx - 2.35, ry - 2.35, min(rx, ry) * 0.22, z0 + 0.85, z1 - slab_h - 0.35, corner_segs=8, cx=0.0, cy=yoff)
        add_rounded_rect_slab(bm_pod_rail, rx - 0.35, ry - 0.35, min(rx, ry) * 0.27, z1, z1 + 1.05, corner_segs=10, cx=0.0, cy=yoff)
        for m_i in range(30):
            th = 2.0 * math.pi * m_i / 30.0
            mx = (rx - 1.38) * math.cos(th)
            my = yoff + (ry - 1.38) * math.sin(th)
            add_box(bm_pod_mull, (mx, my, (z0 + z1) * 0.5), (0.14, 0.14, z1 - z0 - slab_h - 0.5))

    link_mesh_obj("Podium_Travertine_Tiers", bm_pod, col, mats["travertine"], bevel_width=0.06)
    link_mesh_obj("Podium_Glazing", bm_pod_glass, col, mats["tower_glass"], smooth=True)
    link_mesh_obj("Podium_Warm_Core", bm_pod_glow, col, mats["warm_glow"], smooth=True)
    link_mesh_obj("Podium_Balustrades", bm_pod_rail, col, mats["clear_glass"], smooth=True)
    link_mesh_obj("Podium_Mullions", bm_pod_mull, col, mats["dark_bronze"])

    bm_pool = bmesh.new()
    add_box(bm_pool, (-15.0, -9.0, 14.92), (10.5, 4.6, 0.16))
    add_box(bm_pool, (15.5, -8.5, 14.92), (9.5, 4.4, 0.16))
    link_mesh_obj("Podium_Reflection_Pools", bm_pool, col, mats["pool_water"])

    # 2. Elliptical Glass Tower Shaft with Signature Recessed Dual-Column Loggia Balconies (Photo 01 & 03!)
    bm_glass = bmesh.new()
    add_elliptical_prism(
        bm_glass, TOWER_RX - 0.45, TOWER_RY - 0.45,
        TOWER_Z0, PENTHOUSE_Z, segs=72, cap_bottom=True, cap_top=True
    )
    link_mesh_obj("Tower_Curtain_Wall_Glass", bm_glass, col, mats["tower_glass"], smooth=True)

    bm_slabs = bmesh.new()
    bm_glow = bmesh.new()
    bm_balc = bmesh.new()
    bm_balc_rail = bmesh.new()
    bm_balc_back = bmesh.new()
    rng = random.Random(52)

    for fl in range(NUM_SHAFT_FLOORS + 1):
        z_fl = TOWER_Z0 + fl * FLOOR_H
        add_elliptical_ring(
            bm_slabs,
            TOWER_RX - 1.15, TOWER_RY - 1.15,
            TOWER_RX - 0.24, TOWER_RY - 0.24,
            z_fl - 0.16, z_fl + 0.24, segs=72
        )
        if fl < NUM_SHAFT_FLOORS and (fl % 2 == 0 or rng.random() > 0.40):
            add_elliptical_ring(
                bm_glow,
                TOWER_RX - 2.3, TOWER_RY - 2.3,
                TOWER_RX - 0.85, TOWER_RY - 0.85,
                z_fl + 0.45, z_fl + FLOOR_H - 0.45, segs=56
            )
        # Signature recessed travertine loggia balconies flanking the central glass bay (Photo 01 & 03!)
        if fl < NUM_SHAFT_FLOORS:
            for th_c in (-math.pi * 0.66, -math.pi * 0.34, math.pi * 0.34, math.pi * 0.66):
                # Deep warm travertine balcony slab + underside soffit
                add_elliptical_ring(
                    bm_balc,
                    TOWER_RX - 2.2, TOWER_RY - 2.2,
                    TOWER_RX + 0.12, TOWER_RY + 0.12,
                    z_fl, z_fl + 0.36, segs=10,
                    theta_start=th_c - 0.155, theta_end=th_c + 0.155, closed=False
                )
                # Shaded bronze loggia side piers framing each balcony bay
                add_elliptical_ring(
                    bm_balc_back,
                    TOWER_RX - 0.42, TOWER_RY - 0.42,
                    TOWER_RX + 0.08, TOWER_RY + 0.08,
                    z_fl + 0.36, z_fl + FLOOR_H, segs=2,
                    theta_start=th_c - 0.155, theta_end=th_c - 0.138, closed=False
                )
                add_elliptical_ring(
                    bm_balc_back,
                    TOWER_RX - 0.42, TOWER_RY - 0.42,
                    TOWER_RX + 0.08, TOWER_RY + 0.08,
                    z_fl + 0.36, z_fl + FLOOR_H, segs=2,
                    theta_start=th_c + 0.138, theta_end=th_c + 0.155, closed=False
                )
                # Frameless glass balustrade
                add_elliptical_ring(
                    bm_balc_rail,
                    TOWER_RX - 0.12, TOWER_RY - 0.12,
                    TOWER_RX - 0.04, TOWER_RY - 0.04,
                    z_fl + 0.36, z_fl + 1.32, segs=10,
                    theta_start=th_c - 0.145, theta_end=th_c + 0.145, closed=False
                )

    link_mesh_obj("Tower_Spandrel_Rings", bm_slabs, col, mats["dark_bronze"], smooth=True)
    link_mesh_obj("Tower_Warm_Floor_Ribbons", bm_glow, col, mats["warm_glow"], smooth=True)
    link_mesh_obj("Tower_Balcony_Decks", bm_balc, col, mats["travertine"])
    link_mesh_obj("Tower_Balcony_Piers", bm_balc_back, col, mats["bronze_trim"])
    link_mesh_obj("Tower_Balcony_Glass_Railings", bm_balc_rail, col, mats["clear_glass"], smooth=True)

    # 3. 44 Beveled Satin Brushed Champagne-Bronze Vertical Fins & Asymmetric Open Crown
    bm_fins = bmesh.new()
    num_fins = 44
    fin_w = 0.25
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

        if i == 0:
            h_low = PENTHOUSE_Z - TOWER_Z0
            add_box(bm_fins, (x + nx * 0.24, y + ny * 0.24, TOWER_Z0 + h_low * 0.5), (fin_d, fin_w, h_low), rot_z)
            z_resume = PENTHOUSE_CEIL_Z + 0.55
            h_hi = z_top - z_resume
            if h_hi > 0.5:
                add_box(bm_fins, (x + nx * 0.24, y + ny * 0.24, z_resume + h_hi * 0.5), (fin_d, fin_w, h_hi), rot_z)
        else:
            h_full = z_top - TOWER_Z0
            add_box(bm_fins, (x + nx * 0.24, y + ny * 0.24, TOWER_Z0 + h_full * 0.5), (fin_d, fin_w, h_full), rot_z)

    # Continuous sweeping top bronze crown rail (smooth 96-seg arc with crisp bevel)
    segs_crown = 96
    rail_h = 0.68
    rail_d = 0.92
    in_b, in_t, out_b, out_t = [], [], [], []
    for i in range(segs_crown):
        th = 2.0 * math.pi * i / segs_crown
        c, s = math.cos(th), math.sin(th)
        zt = crown_z_at(th)
        in_b.append(bm_fins.verts.new(((TOWER_RX - 0.16) * c, (TOWER_RY - 0.16) * s, zt - rail_h)))
        in_t.append(bm_fins.verts.new(((TOWER_RX - 0.16) * c, (TOWER_RY - 0.16) * s, zt + 0.18)))
        out_b.append(bm_fins.verts.new(((TOWER_RX + rail_d - 0.22) * c, (TOWER_RY + rail_d - 0.22) * s, zt - rail_h)))
        out_t.append(bm_fins.verts.new(((TOWER_RX + rail_d - 0.22) * c, (TOWER_RY + rail_d - 0.22) * s, zt + 0.18)))
    for i in range(segs_crown):
        j = (i + 1) % segs_crown
        bm_fins.faces.new((out_b[i], out_b[j], out_t[j], out_t[i]))
        bm_fins.faces.new((in_b[j], in_b[i], in_t[i], in_t[j]))
        bm_fins.faces.new((out_t[i], out_t[j], in_t[j], in_t[i]))
        bm_fins.faces.new((in_b[i], in_b[j], out_b[j], out_b[i]))

    add_elliptical_ring(
        bm_fins, TOWER_RX - 0.3, TOWER_RY - 0.3, TOWER_RX + 0.56, TOWER_RY + 0.56,
        PENTHOUSE_Z - 0.45, PENTHOUSE_Z + 0.04, segs=72
    )
    add_elliptical_ring(
        bm_fins, TOWER_RX - 0.25, TOWER_RY - 0.25, TOWER_RX + 0.50, TOWER_RY + 0.50,
        PENTHOUSE_CEIL_Z + 0.25, PENTHOUSE_CEIL_Z + 0.68, segs=72
    )
    link_mesh_obj("Tower_Bronze_Fins_And_Crown", bm_fins, col, mats["bronze"], bevel_width=0.045, bevel_segs=3)

    # 4. Sky Terrace Floor, Balustrade & Planters (kept cleanly outside interior right view!)
    bm_terr = bmesh.new()
    add_elliptical_prism(bm_terr, TOWER_RX - 0.2, TOWER_RY - 0.2, PENTHOUSE_Z - 0.5, PENTHOUSE_Z, segs=72)
    link_mesh_obj("Crown_Sky_Terrace_Deck", bm_terr, col, mats["travertine"])

    bm_t_rail = bmesh.new()
    add_elliptical_ring(
        bm_t_rail, TOWER_RX - 0.56, TOWER_RY - 0.56, TOWER_RX - 0.48, TOWER_RY - 0.48,
        PENTHOUSE_Z, PENTHOUSE_Z + 1.05, segs=72
    )
    link_mesh_obj("Crown_Sky_Terrace_Balustrade", bm_t_rail, col, mats["clear_glass"], smooth=True)

    bm_hand = bmesh.new()
    add_elliptical_ring(
        bm_hand, TOWER_RX - 0.59, TOWER_RY - 0.59, TOWER_RX - 0.45, TOWER_RY - 0.45,
        PENTHOUSE_Z + 1.05, PENTHOUSE_Z + 1.12, segs=72
    )
    link_mesh_obj("Crown_Sky_Terrace_Handrail", bm_hand, col, mats["bronze"], smooth=True)

    # Terrace planters positioned gracefully on left/rear arc (100% unobstructed view out penthouse right window!)
    bm_planters = bmesh.new()
    bm_p_trees = bmesh.new()
    terrace_planter_angles = [
        -math.pi * 0.86, -math.pi * 0.74, -math.pi * 0.30,
        math.pi * 0.38, math.pi * 0.52, math.pi * 0.76, math.pi * 0.90,
    ]
    for a in terrace_planter_angles:
        px = (TOWER_RX - 2.3) * math.cos(a)
        py = (TOWER_RY - 2.1) * math.sin(a)
        add_elliptical_prism(bm_planters, 0.72, 0.72, PENTHOUSE_Z, PENTHOUSE_Z + 0.68, segs=16, cx=px, cy=py)
        for dx, dy, dz, rad in [(0, 0, 1.35, 0.66), (0.32, -0.18, 1.72, 0.46), (-0.28, 0.22, 1.65, 0.44)]:
            ret = bmesh.ops.create_icosphere(bm_p_trees, subdivisions=2, radius=rad)
            for v in ret["verts"]:
                v.co += Vector((px + dx, py + dy, PENTHOUSE_Z + dz))
    link_mesh_obj("Crown_Terrace_Planters", bm_planters, col, mats["travertine"], smooth=True)
    link_mesh_obj("Crown_Terrace_Greenery", bm_p_trees, col, mats["foliage"], smooth=True)

    # 5. REBUILT TRANSPARENT DOUBLE-TIER CROWN SKY PAVILION (exact architectural match to Photos 03 & 08!)
    drum_rx = 13.4
    drum_ry = 9.7

    # 5a. Clean Bronze Mezzanine Slab & Recessed Flat Architectural Roof Cap (NO bulky oval dome button!)
    bm_slab_mid = bmesh.new()
    add_elliptical_prism(bm_slab_mid, drum_rx + 0.22, drum_ry + 0.22, PENTHOUSE_CEIL_Z + 0.04, PENTHOUSE_CEIL_Z + 0.52, segs=72)
    # Clean warm bronze upper attic fascia ring (like Photo 08!)
    add_elliptical_ring(
        bm_slab_mid, drum_rx - 0.55, drum_ry - 0.55, drum_rx + 0.24, drum_ry + 0.24,
        MEZZ_TOP_Z - 0.25, DRUM_TOP_Z, segs=72
    )
    link_mesh_obj("Crown_Pavilion_Bronze_Slabs", bm_slab_mid, col, mats["bronze_trim"], smooth=True, bevel_width=0.04)

    # Honed light travertine flat roof terrace surface inside parapet (looks clean & architectural from above!)
    bm_roof_deck = bmesh.new()
    add_elliptical_prism(bm_roof_deck, drum_rx - 0.52, drum_ry - 0.52, MEZZ_TOP_Z - 0.20, MEZZ_TOP_Z + 0.28, segs=64)
    # Subtle recessed mechanical/skylight architectural penthouse clerestory frame
    add_elliptical_ring(bm_roof_deck, 6.2, 4.4, 6.7, 4.8, MEZZ_TOP_Z + 0.28, MEZZ_TOP_Z + 0.65, segs=48)
    link_mesh_obj("Crown_Rooftop_Stone_Deck", bm_roof_deck, col, mats["travertine"], smooth=True)

    # 5b. Upper Mezzanine Clerestory Transparent Sky Glass (Z = 130.27..134.30) + Warm Halo Inside!
    bm_mezz_gl = bmesh.new()
    add_elliptical_ring(
        bm_mezz_gl, drum_rx - 0.34, drum_ry - 0.34, drum_rx - 0.22, drum_ry - 0.22,
        PENTHOUSE_CEIL_Z + 0.52, MEZZ_TOP_Z - 0.25, segs=64
    )
    link_mesh_obj("Crown_Mezzanine_Sky_Glass", bm_mezz_gl, col, mats["crown_glass"], smooth=True)

    # Slender vertical champagne-bronze mullions around the Upper Mezzanine Clerestory (44 crisp vertical ribs!)
    bm_mezz_mull = bmesh.new()
    for m_i in range(44):
        th = 2.0 * math.pi * m_i / 44.0
        mx = (drum_rx - 0.16) * math.cos(th)
        my = (drum_ry - 0.16) * math.sin(th)
        rz = math.atan2(math.sin(th) / drum_ry, math.cos(th) / drum_rx)
        add_box(bm_mezz_mull, (mx, my, (PENTHOUSE_CEIL_Z + 0.52 + MEZZ_TOP_Z - 0.25) * 0.5),
                (0.28, 0.10, MEZZ_TOP_Z - PENTHOUSE_CEIL_Z - 0.77), rz)
    add_elliptical_ring(
        bm_mezz_mull, drum_rx - 0.28, drum_ry - 0.28, drum_rx - 0.08, drum_ry - 0.08,
        PENTHOUSE_CEIL_Z + 2.65, PENTHOUSE_CEIL_Z + 2.80, segs=64
    )
    link_mesh_obj("Crown_Mezzanine_Mullions", bm_mezz_mull, col, mats["bronze"], bevel_width=0.015)

    # Warm lit architectural lounge core + signature glowing circular pendant halo visible through upper glass (Photo 03!)
    bm_mezz_in = bmesh.new()
    add_elliptical_prism(bm_mezz_in, drum_rx - 2.6, drum_ry - 2.3, PENTHOUSE_CEIL_Z + 0.52, MEZZ_TOP_Z - 0.35, segs=48)
    link_mesh_obj("Crown_Mezzanine_Interior_Core", bm_mezz_in, col, mats["plaster"], smooth=True)

    bm_mezz_ring = bmesh.new()
    add_elliptical_ring(
        bm_mezz_ring, drum_rx - 1.95, drum_ry - 1.75, drum_rx - 1.45, drum_ry - 1.25,
        MEZZ_TOP_Z - 0.65, MEZZ_TOP_Z - 0.42, segs=56
    )
    add_elliptical_ring(bm_mezz_ring, 3.0, 2.3, 3.25, 2.55, MEZZ_TOP_Z - 1.55, MEZZ_TOP_Z - 1.38, segs=48)
    link_mesh_obj("Crown_Mezzanine_Warm_Halo", bm_mezz_ring, col, mats["warm_glow"], smooth=True)

    bm_p_glass = bmesh.new()
    add_elliptical_ring(
        bm_p_glass, drum_rx - 0.35, drum_ry - 0.35, drum_rx - 0.20, drum_ry - 0.20,
        PENTHOUSE_Z, PENTHOUSE_CEIL_Z + 0.04, segs=36,
        theta_start=math.pi * 0.26, theta_end=math.pi * 1.06, closed=False
    )
    link_mesh_obj("Crown_Pavilion_Rear_Glazing", bm_p_glass, col, mats["crown_glass"], smooth=True)


# ---------------------------------------------------------------------------
# Photorealistic Penthouse Living Salon (Tailored Italian Craft matching Photos 04 & 05!)
# ---------------------------------------------------------------------------
def build_penthouse_interior(col, mats):
    z0 = PENTHOUSE_Z
    z_ceil = PENTHOUSE_CEIL_Z
    h = z_ceil - z0

    # 1. Seamless Honed Veined Travertine Salon Floor
    bm_floor = bmesh.new()
    add_box(bm_floor, (-0.2, -3.2, z0 - 0.08), (13.4, 10.8, 0.20))
    link_mesh_obj("Penthouse_Floor_Travertine", bm_floor, col, mats["travertine_floor"])

    # 2. Roman Limewash Plaster Walls, Neutral Plaster Ceiling, Recessed Credenza Niche & Door Alcove
    bm_ceil = bmesh.new()
    add_box(bm_ceil, (-0.55, -3.1, z_ceil + 0.16), (12.4, 10.6, 0.32))
    add_box(bm_ceil, (6.15, -3.1, z_ceil + 0.24), (0.65, 10.6, 0.18))
    link_mesh_obj("Penthouse_Ceiling_Plaster", bm_ceil, col, mats["ceiling_plaster"])

    bm_walls = bmesh.new()
    # Left wall & hallway opening
    add_box(bm_walls, (-6.55, -3.2, z0 + h * 0.5), (0.42, 10.8, h))
    add_box(bm_walls, (-5.75, -5.8, z0 + h * 0.5), (1.30, 1.9, h))
    # Back hallway & full-height walnut door alcove (visible on far left of Photo 05!)
    add_box(bm_walls, (-5.45, 2.35, z0 + h * 0.5), (2.4, 0.30, h))
    add_box(bm_walls, (-4.42, 1.38, z0 + h * 0.5), (0.42, 1.25, h))
    # Recessed credenza niche (clean sharp architectural proportions like Photo 05!)
    add_box(bm_walls, (-2.30, 1.98, z0 + h * 0.5), (4.10, 0.28, h))
    add_box(bm_walls, (-2.30, 1.48, z_ceil - 0.42), (4.10, 0.90, 0.84))
    # Main back-right gallery plaster wall
    add_box(bm_walls, (2.75, 1.48, z0 + h * 0.5), (6.1, 0.82, h))
    # Subtle honed travertine floor skirting
    add_box(bm_walls, (2.75, 1.06, z0 + 0.065), (6.05, 0.035, 0.13))
    add_box(bm_walls, (-2.30, 1.82, z0 + 0.065), (4.05, 0.035, 0.13))
    link_mesh_obj("Penthouse_Walls_Plaster", bm_walls, col, mats["plaster"], bevel_width=0.012)

    # Dark recessed architectural ceiling shadow-gap curtain & linear AC slot (exact Photo 04 detail!)
    bm_sgap = bmesh.new()
    add_box(bm_sgap, (5.68, -3.4, z_ceil + 0.05), (0.14, 9.8, 0.14))
    link_mesh_obj("Penthouse_Ceiling_Shadow_Slot", bm_sgap, col, mats["shadow_gap"])

    # 3. Full-Height American Walnut Hallway Door + Matte Bronze Lever (left frame edge of Photo 05!)
    bm_door = bmesh.new()
    add_box(bm_door, (-5.35, 2.16, z0 + 1.68), (1.06, 0.08, 3.36))
    add_box(bm_door, (-5.92, 2.14, z0 + 1.70), (0.08, 0.14, 3.40))
    add_box(bm_door, (-4.78, 2.14, z0 + 1.70), (0.08, 0.14, 3.40))
    add_box(bm_door, (-5.35, 2.14, z0 + 3.40), (1.22, 0.14, 0.08))
    link_mesh_obj("Penthouse_Walnut_Door", bm_door, col, mats["walnut"], bevel_width=0.008)

    # 4. Champagne-Bronze Sliding Glass Door Frames & Panoramic Glazing
    bm_frames = bmesh.new()
    bm_p_glass = bmesh.new()
    # Front wall (Y = -8.3): WIDE OPEN central portal X in [-2.85, +2.85] (5.7m clear!)
    add_box(bm_frames, (-0.1, -8.3, z0 + 0.02), (12.6, 0.24, 0.05))
    add_box(bm_frames, (-0.1, -8.3, z_ceil - 0.06), (12.6, 0.28, 0.16))
    for mx in (-6.30, -4.60, -2.88, 2.88, 4.55, 6.15):
        add_box(bm_frames, (mx, -8.3, z0 + h * 0.5), (0.14, 0.22, h))
    add_box(bm_p_glass, (-4.60, -8.26, z0 + h * 0.5), (3.35, 0.035, h - 0.14))
    add_box(bm_p_glass, (4.52, -8.26, z0 + h * 0.5), (3.20, 0.035, h - 0.14))

    # Right panoramic sliding glass doors (X = +6.15, Y from -8.3 to +1.15)
    add_box(bm_frames, (6.15, -3.55, z0 + 0.02), (0.24, 9.6, 0.05))
    add_box(bm_frames, (6.15, -3.55, z_ceil - 0.06), (0.26, 9.6, 0.16))
    for my in (-8.3, -5.0, -1.7, 1.15):
        add_box(bm_frames, (6.15, my, z0 + h * 0.5), (0.18, 0.12, h))
    # Double sliding door track overlap rail + sleek bronze pull handle (Photo 04/05!)
    add_box(bm_frames, (6.02, -4.88, z0 + 1.18), (0.04, 0.03, 0.40))
    add_box(bm_p_glass, (6.15, -3.55, z0 + h * 0.5), (0.035, 9.4, h - 0.14))

    # Slim architectural bronze fins outside the sky terrace (wide clean sunlit spacing — NO zebra shadows!)
    for my in (-6.8, -1.6, 2.2):
        add_box(bm_frames, (9.4, my, z0 + h * 0.55), (0.42, 0.22, h * 1.15))

    link_mesh_obj("Penthouse_Bronze_Glazing_Frames", bm_frames, col, mats["bronze"], bevel_width=0.012)
    link_mesh_obj("Penthouse_Sliding_Glass_Panels", bm_p_glass, col, mats["clear_glass"])

    # 5. Soft High-Resolution Flowing Sheer Ivory Linen Drapery (single smooth surface -> ZERO EEVEE alpha dot artifacts!)
    bm_curt = bmesh.new()
    n_u = 84
    n_v = 18
    grid_v = []
    for iv in range(n_v + 1):
        vf = iv / n_v
        zz = z0 + 0.015 + (h - 0.03) * vf
        row = []
        for iu in range(n_u + 1):
            uf = iu / n_u
            yy = 1.04 - uf * 1.04
            amp = 0.042 + 0.034 * (1.0 - vf)
            fold = math.sin(uf * math.pi * 12.0) + 0.24 * math.sin(uf * math.pi * 22.0 + 0.7)
            sway = -0.035 * (1.0 - vf) * (1.0 - vf)
            xx = 5.74 + fold * amp + sway
            row.append(bm_curt.verts.new((xx, yy, zz)))
        grid_v.append(row)
    for iv in range(n_v):
        for iu in range(n_u):
            bm_curt.faces.new((grid_v[iv][iu], grid_v[iv][iu + 1], grid_v[iv + 1][iu + 1], grid_v[iv + 1][iu]))
    link_mesh_obj("Penthouse_Sheer_Drapery", bm_curt, col, mats["curtain"], smooth=True)

    # 6. Floating Vertical-Grain American Walnut Credenza inside Niche (Photo 05 exact proportions!)
    bm_cred = bmesh.new()
    add_box(bm_cred, (-2.30, 1.52, z0 + 1.04), (3.92, 0.56, 0.76))
    for k in range(6):
        px = -3.89 + k * 0.636
        add_box(bm_cred, (px, 1.225, z0 + 1.04), (0.618, 0.030, 0.73))
    link_mesh_obj("Penthouse_Walnut_Credenza", bm_cred, col, mats["walnut"], bevel_width=0.006)

    # 7. TAILORED ITALIAN L-SHAPED CREAM LINEN SOFA ON SLIM RECESSED WALNUT PLINTH (exact Photo 05 craft!)
    # Recessed black contact-shadow kick (3cm high inset deeply underneath walnut plinth)
    bm_kick = bmesh.new()
    add_box(bm_kick, (-2.68, -1.78, z0 + 0.015), (1.02, 2.84, 0.03))
    add_box(bm_kick, (0.10, -0.76, z0 + 0.015), (4.22, 0.96, 0.03))
    add_box(bm_kick, (1.84, -1.24, z0 + 0.015), (0.98, 1.54, 0.03))
    link_mesh_obj("Penthouse_Sofa_Shadow_Kick", bm_kick, col, mats["shadow_gap"])

    # Refined Slim American Walnut Plinth (10.5cm tall, recessed flush under sofa upholstery like Photo 05!)
    bm_plinth = bmesh.new()
    add_box(bm_plinth, (-2.68, -1.78, z0 + 0.085), (1.16, 2.98, 0.11))
    add_box(bm_plinth, (0.10, -0.76, z0 + 0.085), (4.38, 1.10, 0.11))
    add_box(bm_plinth, (1.84, -1.24, z0 + 0.085), (1.12, 1.70, 0.11))
    link_mesh_obj("Penthouse_Sofa_Walnut_Plinth", bm_plinth, col, mats["walnut"], bevel_width=0.010)

    def merge_bmesh(dst, src):
        vmap = {}
        for v in src.verts:
            vmap[v] = dst.verts.new(v.co)
        for f in src.faces:
            try:
                dst.faces.new([vmap[v] for v in f.verts])
            except ValueError:
                pass

    def add_tailored_cushion(bm, center, size, crown=0.014, sag=0.005, rot_x=0.0, rot_y=0.0):
        """Crisp Italian tailored upholstery block (NO marshmallow ballooning!) with soft top crown."""
        sx, sy, sz = size
        cx, cy, cz = center
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.subdivide_edges(tmp, edges=list(tmp.edges), cuts=3, use_grid_fill=True)
        rot_m = Matrix.Rotation(rot_y, 4, "Y") @ Matrix.Rotation(rot_x, 4, "X")
        for v in tmp.verts:
            nx, ny, nz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
            r2 = nx * nx + ny * ny
            # Very subtle 1.5% side tension + gentle tailored crown on top face only
            bulge = 1.0 + 0.014 * (1.0 - nz * nz) * max(0.0, 1.0 - 0.35 * r2)
            z_off = 0.0
            if nz > 0.45:
                dome = max(0.0, 1.0 - 0.48 * r2)
                z_off = crown * dome - sag * math.exp(-4.0 * r2)
            local = Vector((v.co.x * sx * bulge, v.co.y * sy * bulge, v.co.z * sz + z_off))
            v.co = Vector((cx, cy, cz)) + (rot_m @ local)
        merge_bmesh(bm, tmp)
        tmp.free()

    bm_sofa = bmesh.new()
    # Tailored crisp boxy upholstered outer arm & rear frame (Photo 05 clean wrap-around!)
    add_tailored_cushion(bm_sofa, (-3.16, -1.78, z0 + 0.44), (0.26, 3.08, 0.60), crown=0.004, sag=0.0)
    add_tailored_cushion(bm_sofa, (-0.42, -0.24, z0 + 0.44), (5.52, 0.26, 0.60), crown=0.004, sag=0.0)
    # 5 Tight-fitted tailored seat cushions sitting flush over walnut plinth (Z = z0+0.14..0.41)
    add_tailored_cushion(bm_sofa, (-2.56, -2.56, z0 + 0.275), (0.98, 1.44, 0.27), crown=0.016, sag=0.005)
    add_tailored_cushion(bm_sofa, (-2.56, -1.10, z0 + 0.275), (0.98, 1.44, 0.27), crown=0.016, sag=0.005)
    add_tailored_cushion(bm_sofa, (-1.18, -0.84, z0 + 0.275), (1.72, 0.98, 0.27), crown=0.016, sag=0.005)
    add_tailored_cushion(bm_sofa, (0.48, -0.84, z0 + 0.275), (1.56, 0.98, 0.27), crown=0.016, sag=0.005)
    add_tailored_cushion(bm_sofa, (1.84, -1.24, z0 + 0.275), (1.16, 1.76, 0.27), crown=0.018, sag=0.005)
    # Tailored slightly reclined back cushions sitting flush inside outer shell (no awkward front step!)
    add_tailored_cushion(bm_sofa, (-2.90, -1.78, z0 + 0.62), (0.24, 2.38, 0.44), crown=0.010, sag=0.0, rot_y=-0.08)
    add_tailored_cushion(bm_sofa, (-1.40, -0.46, z0 + 0.62), (1.42, 0.24, 0.44), crown=0.010, sag=0.0, rot_x=0.08)
    add_tailored_cushion(bm_sofa, (0.04, -0.46, z0 + 0.62), (1.42, 0.24, 0.44), crown=0.010, sag=0.0, rot_x=0.08)
    add_tailored_cushion(bm_sofa, (1.48, -0.46, z0 + 0.62), (1.42, 0.24, 0.44), crown=0.010, sag=0.0, rot_x=0.08)
    link_mesh_obj("Penthouse_Sofa_Linen", bm_sofa, col, mats["linen"], smooth=True, bevel_width=0.026, bevel_segs=3)

    # 8. Slouched Organic Square-Pinched Terracotta Throw Pillows (tucked tightly against back cushions like Photo 05!)
    bm_pil = bmesh.new()
    def add_sculpted_pillow(bm, center, sx, sy, sz, rz, rx_a, ry_a):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        bmesh.ops.subdivide_edges(tmp, edges=list(tmp.edges), cuts=3, use_grid_fill=True)
        mat_p = (
            Matrix.Translation(Vector(center))
            @ Matrix.Rotation(rz, 4, "Z")
            @ Matrix.Rotation(ry_a, 4, "Y")
            @ Matrix.Rotation(rx_a, 4, "X")
        )
        for v in tmp.verts:
            ux, uy, uz = v.co.x * 2.0, v.co.y * 2.0, v.co.z * 2.0
            edge_dist = max(abs(uy), abs(uz))
            puff = max(0.18, math.cos(edge_dist * math.pi * 0.46))
            corner_flare = 1.0 + 0.08 * abs(uy * uz)
            top_chop = -0.024 * (1.0 - uy * uy) if uz > 0.62 else 0.0
            local = Vector((
                v.co.x * sx * puff,
                v.co.y * sy * corner_flare,
                v.co.z * sz * corner_flare + top_chop,
            ))
            v.co = mat_p @ local
        merge_bmesh(bm, tmp)
        tmp.free()

    # Two overlapping plush terracotta pillows nestled into left back cushion + one in L-corner (Photo 05!)
    add_sculpted_pillow(bm_pil, (-2.68, -2.02, z0 + 0.56), 0.24, 0.48, 0.45, 0.16, 0.04, -0.24)
    add_sculpted_pillow(bm_pil, (-2.62, -1.62, z0 + 0.55), 0.23, 0.46, 0.44, 0.44, 0.05, -0.22)
    add_sculpted_pillow(bm_pil, (-1.92, -0.66, z0 + 0.58), 0.24, 0.48, 0.46, -1.32, 0.04, -0.24)
    link_mesh_obj("Penthouse_Terracotta_Pillows", bm_pil, col, mats["terracotta"], smooth=True, subsurf=1)

    # 9. Paired Sculptural Round Honed Travertine Coffee Tables (substantial inset cross-slab legs like Photo 05!)
    bm_tab = bmesh.new()
    t1x, t1y, t1r, t1h = -0.25, -2.52, 0.68, 0.36
    add_elliptical_prism(bm_tab, t1r, t1r, z0 + t1h - 0.056, z0 + t1h, segs=52, cx=t1x, cy=t1y)
    add_box(bm_tab, (t1x, t1y, z0 + (t1h - 0.056) * 0.5), (t1r * 1.04, 0.085, t1h - 0.056), rot_z=0.35)
    add_box(bm_tab, (t1x, t1y, z0 + (t1h - 0.056) * 0.5), (0.085, t1r * 1.04, t1h - 0.056), rot_z=0.35)
    t2x, t2y, t2r, t2h = 0.68, -2.20, 0.44, 0.46
    add_elliptical_prism(bm_tab, t2r, t2r, z0 + t2h - 0.052, z0 + t2h, segs=48, cx=t2x, cy=t2y)
    add_box(bm_tab, (t2x, t2y, z0 + (t2h - 0.052) * 0.5), (t2r * 0.98, 0.075, t2h - 0.052), rot_z=-0.22)
    add_box(bm_tab, (t2x, t2y, z0 + (t2h - 0.052) * 0.5), (0.075, t2r * 0.98, t2h - 0.052), rot_z=-0.22)
    link_mesh_obj("Penthouse_Travertine_Tables", bm_tab, col, mats["travertine"], smooth=True, bevel_width=0.008)

    # Hardcover Architectural Monograph Book (overhanging cover boards + spine + cream page block!)
    bx, by, bz, brz = t1x - 0.16, t1y - 0.05, z0 + t1h, 0.16
    bm_b_cov = bmesh.new()
    add_box(bm_b_cov, (bx, by, bz + 0.004), (0.35, 0.43, 0.006), rot_z=brz)
    add_box(bm_b_cov, (bx, by, bz + 0.042), (0.35, 0.43, 0.006), rot_z=brz)
    sp_off = Matrix.Rotation(brz, 4, "Z") @ Vector((-0.171, 0.0, 0.0))
    add_box(bm_b_cov, (bx + sp_off.x, by + sp_off.y, bz + 0.023), (0.010, 0.43, 0.044), rot_z=brz)
    link_mesh_obj("Penthouse_Monograph_Cover", bm_b_cov, col, mats["dark_book"], bevel_width=0.002)

    bm_b_pg = bmesh.new()
    pg_off = Matrix.Rotation(brz, 4, "Z") @ Vector((0.005, 0.0, 0.0))
    add_box(bm_b_pg, (bx + pg_off.x, by + pg_off.y, bz + 0.023), (0.332, 0.414, 0.033), rot_z=brz)
    link_mesh_obj("Penthouse_Monograph_Pages", bm_b_pg, col, mats["book_pages"])

    # Hollow Lathe-Turned Carved Travertine Vessel/Bowl (Photo 05!)
    bm_bowl = bmesh.new()
    bvx, bvy = t1x + 0.28, t1y + 0.16
    prof = [
        (0.072, 0.000), (0.128, 0.026), (0.164, 0.068), (0.174, 0.104),
        (0.162, 0.114), (0.146, 0.104), (0.128, 0.060), (0.082, 0.030), (0.014, 0.024),
    ]
    rings = []
    for rv, hv in prof:
        rings.append([
            bm_bowl.verts.new((bvx + rv * math.cos(2 * math.pi * k / 36),
                               bvy + rv * math.sin(2 * math.pi * k / 36),
                               z0 + t1h + hv))
            for k in range(36)
        ])
    for r_i in range(len(rings) - 1):
        for k in range(36):
            kn = (k + 1) % 36
            bm_bowl.faces.new((rings[r_i][k], rings[r_i][kn], rings[r_i + 1][kn], rings[r_i + 1][k]))
    bm_bowl.faces.new(list(reversed(rings[0])))
    bm_bowl.faces.new(rings[-1])
    link_mesh_obj("Penthouse_Stone_Bowl", bm_bowl, col, mats["travertine"], smooth=True)

    # 10. Sculptural Sand & Terracotta-Clay Architectural Relief Artwork (clean monolithic bas-relief slabs like Photo 05!)
    bm_art_base = bmesh.new()
    art_x, art_y, art_z = 1.25, 1.05, z0 + 2.30
    add_box(bm_art_base, (art_x, art_y, art_z), (1.38, 0.048, 1.68))
    add_box(bm_art_base, (art_x - 0.24, art_y - 0.032, art_z - 0.18), (0.72, 0.036, 1.06))
    add_box(bm_art_base, (art_x + 0.16, art_y - 0.026, art_z - 0.42), (0.64, 0.032, 0.54))
    add_box(bm_art_base, (art_x - 0.30, art_y - 0.044, art_z + 0.34), (0.48, 0.028, 0.56))
    link_mesh_obj("Penthouse_Relief_Art_Sand", bm_art_base, col, mats["plaster"], bevel_width=0.010)

    bm_art_clay = bmesh.new()
    add_box(bm_art_clay, (art_x + 0.34, art_y - 0.034, art_z + 0.36), (0.42, 0.038, 0.70))
    link_mesh_obj("Penthouse_Relief_Art_Clay", bm_art_clay, col, mats["art_clay"], bevel_width=0.008)

    # 11. Tall Honed Travertine Monolith Plinth + Ceramic Jar + Arching Olive Branches (Photo 05!)
    px, py = 3.50, 0.52
    bm_ped = bmesh.new()
    add_box(bm_ped, (px, py, z0 + 0.62), (0.48, 0.48, 1.24))
    link_mesh_obj("Penthouse_Travertine_Plinth", bm_ped, col, mats["travertine"], bevel_width=0.010)

    bm_vase = bmesh.new()
    vase_r = [(0.092, 0.0), (0.182, 0.10), (0.194, 0.21), (0.145, 0.30), (0.075, 0.35), (0.084, 0.38)]
    v_rings = []
    for rv, hv in vase_r:
        v_rings.append([
            bm_vase.verts.new((px + rv * math.cos(2 * math.pi * k / 32),
                               py + rv * math.sin(2 * math.pi * k / 32),
                               z0 + 1.24 + hv))
            for k in range(32)
        ])
    for r_i in range(len(v_rings) - 1):
        for k in range(32):
            kn = (k + 1) % 32
            bm_vase.faces.new((v_rings[r_i][k], v_rings[r_i][kn], v_rings[r_i + 1][kn], v_rings[r_i + 1][k]))
    bm_vase.faces.new(list(reversed(v_rings[0])))
    link_mesh_obj("Penthouse_Ceramic_Vessel", bm_vase, col, mats["ceramic"], smooth=True)

    bm_stems = bmesh.new()
    bm_leaves = bmesh.new()
    base_pt = Vector((px, py, z0 + 1.59))
    branches = [
        [base_pt, base_pt + Vector((-0.18, -0.05, 0.26)), base_pt + Vector((-0.44, -0.09, 0.50)), base_pt + Vector((-0.66, -0.11, 0.64))],
        [base_pt, base_pt + Vector((-0.08, -0.04, 0.32)), base_pt + Vector((-0.26, -0.06, 0.60)), base_pt + Vector((-0.44, -0.08, 0.80))],
        [base_pt, base_pt + Vector((0.08, -0.05, 0.26)), base_pt + Vector((0.24, -0.08, 0.48)), base_pt + Vector((0.36, -0.10, 0.62))],
        [base_pt + Vector((-0.18, -0.05, 0.26)), base_pt + Vector((-0.34, 0.05, 0.44)), base_pt + Vector((-0.50, 0.10, 0.56))],
        [base_pt + Vector((-0.08, -0.04, 0.32)), base_pt + Vector((0.04, 0.06, 0.52)), base_pt + Vector((0.14, 0.10, 0.72))],
    ]
    for b_idx, pts in enumerate(branches):
        for s_i in range(len(pts) - 1):
            p0, p1 = pts[s_i], pts[s_i + 1]
            add_tapered_segment(bm_stems, p0, p1, 0.0075 - s_i * 0.0016, 0.0050 - s_i * 0.0014, segs=6)
            for f in (0.22, 0.48, 0.74, 0.96):
                lp = p0.lerp(p1, f)
                for side in (-1.0, 1.0):
                    ang = b_idx * 1.15 + s_i * 0.75 + side * 0.88
                    offset = Vector((math.cos(ang) * 0.038, math.sin(ang) * 0.038, 0.008))
                    add_box(bm_leaves, lp + offset, (0.082, 0.022, 0.004), rot_z=ang, rot_y=0.25 * side)
    link_mesh_obj("Penthouse_Olive_Stems", bm_stems, col, mats["bark"], smooth=True)
    link_mesh_obj("Penthouse_Olive_Leaves", bm_leaves, col, mats["olive_leaf"], smooth=True)


# ---------------------------------------------------------------------------
# Photorealistic Dubai Creek Waterfront Environment, Organic Shores & Layered City
# ---------------------------------------------------------------------------
def add_yacht_mesh(bm_hull, bm_deck, bm_glass, x, y, yaw, length=16.5):
    w = length * 0.26
    c, s = math.cos(yaw), math.sin(yaw)
    def tf(lx, ly, lz):
        return (x + lx * c - ly * s, y + lx * s + ly * c, WATER_Z + lz)

    hull_pts = [
        (length * 0.52, 0.0), (length * 0.22, w * 0.46), (-length * 0.46, w * 0.48),
        (-length * 0.50, 0.0), (-length * 0.46, -w * 0.48), (length * 0.22, -w * 0.46),
    ]
    bot = [bm_hull.verts.new(tf(px * 0.9, py * 0.85, -0.35)) for px, py in hull_pts]
    top = [bm_hull.verts.new(tf(px, py, 1.45)) for px, py in hull_pts]
    n = len(hull_pts)
    for i in range(n):
        j = (i + 1) % n
        bm_hull.faces.new((bot[i], bot[j], top[j], top[i]))
    bm_hull.faces.new(top)
    bm_hull.faces.new(list(reversed(bot)))

    add_box(bm_deck, tf(-length * 0.28, 0.0, 1.50), (length * 0.34, w * 0.82, 0.12), rot_z=yaw)
    add_box(bm_hull, tf(length * 0.02, 0.0, 2.15), (length * 0.46, w * 0.72, 1.15), rot_z=yaw)
    add_box(bm_glass, tf(length * 0.08, 0.0, 2.25), (length * 0.34, w * 0.75, 0.55), rot_z=yaw)
    add_box(bm_hull, tf(-length * 0.04, 0.0, 2.95), (length * 0.28, w * 0.56, 0.55), rot_z=yaw)


def add_arching_palm(bm_trunks, bm_fronds, px, py, pz, ph, seed=0.0):
    """Realistic curved Date Palm with 11 multi-segment arching pinnate fronds (not stick spikes!)."""
    lean_x = math.sin(seed * 2.1) * 0.45
    lean_y = math.cos(seed * 1.7) * 0.45
    # 3-segment gently curved trunk
    p0 = Vector((px, py, pz))
    p1 = Vector((px + lean_x * 0.3, py + lean_y * 0.3, pz + ph * 0.40))
    p2 = Vector((px + lean_x * 0.75, py + lean_y * 0.75, pz + ph * 0.75))
    p3 = Vector((px + lean_x, py + lean_y, pz + ph))
    add_tapered_segment(bm_trunks, p0, p1, 0.30, 0.25, segs=7)
    add_tapered_segment(bm_trunks, p1, p2, 0.25, 0.21, segs=7)
    add_tapered_segment(bm_trunks, p2, p3, 0.21, 0.18, segs=7)

    # 11 arching 3-segment drooping fronds
    for f in range(11):
        ang = f * (2.0 * math.pi / 11.0) + seed
        c, s = math.cos(ang), math.sin(ang)
        scale = 0.88 + 0.22 * math.sin(f * 2.3 + seed)
        # Inner ascending -> mid arching -> outer drooping tip
        segs_data = [
            (0.65 * scale, 0.35 * scale, 1.45 * scale, 0.62, -0.32),
            (1.90 * scale, 0.40 * scale, 1.45 * scale, 0.74,  0.22),
            (2.95 * scale, -0.20 * scale, 1.25 * scale, 0.46,  0.76),
        ]
        for dist, dz, flen, fw, pitch in segs_data:
            fx = p3.x + c * dist
            fy = p3.y + s * dist
            fz = p3.z + dz
            mat_f = (
                Matrix.Translation((fx, fy, fz))
                @ Matrix.Rotation(ang, 4, "Z")
                @ Matrix.Rotation(pitch, 4, "Y")
                @ Matrix.Diagonal((flen, fw, 0.08, 1.0))
            )
            bmesh.ops.create_cube(bm_fronds, size=1.0, matrix=mat_f)


def build_environment(col, mats):
    # 1. Vast Dubai Creek Canal Water Surface
    bm_w = bmesh.new()
    bmesh.ops.create_grid(
        bm_w, x_segments=40, y_segments=40, size=12000.0,
        matrix=Matrix.Translation((0.0, 0.0, WATER_Z))
    )
    link_mesh_obj("Water_Canal", bm_w, col, mats["water"], smooth=True)

    # 2. ORGANIC SMOOTHLY CURVED DUBAI CREEK SHORELINES & CONTINUOUS DISTANT URBAN LANDMASS
    bm_quay = bmesh.new()
    bm_seawall = bmesh.new()
    bm_lawn = bmesh.new()
    bm_road = bmesh.new()

    # 2a. Tower Peninsula (curving promenade wrapping our podium)
    add_rounded_rect_slab(bm_quay, 72.0, 44.0, 26.0, -2.0, PROMENADE_Z, corner_segs=18, cx=12.0, cy=14.0)
    # Smoothly curved right-inland waterfront bank
    right_shore = sample_catmull_rom([
        (-16, 62), (48, 96), (118, 148), (195, 222), (285, 305),
        (410, 390), (590, 435), (880, 460), (1450, 480),
    ], samples_per_seg=5)
    peninsula_poly = right_shore + [(2800, 480), (2800, -1400), (720, -1400), (420, -120), (165, 20), (65, 42), (-32, 42)]
    add_polygon_prism(bm_quay, peninsula_poly, -2.0, PROMENADE_Z - 0.12)

    # 2b. Smoothly Curved Left Waterfront Embankment (real organic canal S-bend, ZERO jagged corners!)
    left_shore = sample_catmull_rom([
        (-225, -520), (-208, -320), (-194, -155), (-180, -25), (-158, 90),
        (-122, 205), (-72, 325), (-8, 445), (78, 565), (195, 680),
    ], samples_per_seg=5)
    left_poly = left_shore + [(-2600, 740), (-2600, -1200)]
    add_polygon_prism(bm_quay, left_poly, -2.0, PROMENADE_Z - 0.08)

    # 2c. Continuous Vast Northern & Horizon Landmass extending past water (ELIMINATES hard blue line at horizon!)
    far_shore = sample_catmull_rom([
        (-5800, 740), (-580, 720), (-120, 710), (185, 680), (380, 565),
        (610, 485), (960, 465), (5800, 480),
    ], samples_per_seg=5)
    far_poly = far_shore + [(5800, 9600), (-5800, 9600)]
    add_polygon_prism(bm_quay, far_poly, -2.0, PROMENADE_Z + 0.15)

    # Granite seawall coping ribbon along left & right canal embankments
    for shore_pts in (left_shore, right_shore[:22]):
        for i in range(len(shore_pts) - 1):
            p0, p1 = Vector((shore_pts[i][0], shore_pts[i][1], 0)), Vector((shore_pts[i + 1][0], shore_pts[i + 1][1], 0))
            mid = (p0 + p1) * 0.5
            seg = p1 - p0
            if seg.length > 0.2:
                add_box(bm_seawall, (mid.x, mid.y, PROMENADE_Z * 0.52), (seg.length + 0.4, 2.2, PROMENADE_Z + 0.5),
                        rot_z=math.atan2(seg.y, seg.x))

    # Rich coastal park strips & green villa gardens along both embankments
    for cx, cy, hx, hy in [
        (100, 20, 36, 12), (185, 88, 48, 22), (145, 165, 36, 20), (265, 175, 58, 32),
        (-228, -90, 26, 95), (-200, 85, 28, 72), (-148, 245, 34, 78), (-55, 425, 48, 52),
    ]:
        add_rounded_rect_slab(bm_lawn, hx, hy, min(hx, hy) * 0.4, PROMENADE_Z - 0.1, PROMENADE_Z + 0.10, cx=cx, cy=cy)

    # Waterfront avenues
    add_box(bm_road, (165.0, 52.0, PROMENADE_Z - 0.04), (360.0, 14.0, 0.16), rot_z=-0.16)
    add_box(bm_road, (-258.0, 80.0, PROMENADE_Z - 0.03), (15.0, 580.0, 0.16), rot_z=-0.16)
    add_box(bm_road, (235.0, 205.0, PROMENADE_Z - 0.04), (320.0, 14.0, 0.16), rot_z=0.62)

    link_mesh_obj("Waterfront_Quays_And_Banks", bm_quay, col, mats["quay_stone"])
    link_mesh_obj("Waterfront_Seawalls", bm_seawall, col, mats["seawall"])
    link_mesh_obj("Waterfront_Coastal_Lawns", bm_lawn, col, mats["lawn"])
    link_mesh_obj("Waterfront_Boulevards", bm_road, col, mats["road"])

    # 3. GRACEFUL CURVED WATERFRONT BRIDGE SPANNING DUBAI CREEK
    bm_br_conc = bmesh.new()
    bm_br_road = bmesh.new()
    bm_br_masts = bmesh.new()
    br_segs = 32

    def bridge_pt(t):
        x = -215.0 + 325.0 * t
        y = 178.0 - 48.0 * t + 26.0 * math.sin(t * math.pi)
        z = 4.2 + 12.8 * math.sin(t * math.pi)
        return Vector((x, y, z))

    br_w = 18.0
    for i in range(br_segs):
        t0, t1 = i / br_segs, (i + 1) / br_segs
        p0, p1 = bridge_pt(t0), bridge_pt(t1)
        mid = (p0 + p1) * 0.5
        seg_v = p1 - p0
        seg_len = seg_v.length + 0.35
        yaw = math.atan2(seg_v.y, seg_v.x)
        pitch = -math.asin(max(-0.9, min(0.9, seg_v.z / max(seg_v.length, 1e-4))))
        add_box(bm_br_conc, mid - Vector((0, 0, 1.05)), (seg_len, br_w, 2.0), rot_z=yaw, rot_y=pitch)
        add_box(bm_br_road, mid + Vector((0, 0, 0.08)), (seg_len, br_w - 2.4, 0.18), rot_z=yaw, rot_y=pitch)
        n_side = Vector((-math.sin(yaw), math.cos(yaw), 0))
        add_box(bm_br_conc, mid + n_side * (br_w * 0.47) + Vector((0, 0, 0.65)), (seg_len, 0.75, 1.25), rot_z=yaw, rot_y=pitch)
        add_box(bm_br_conc, mid - n_side * (br_w * 0.47) + Vector((0, 0, 0.65)), (seg_len, 0.75, 1.25), rot_z=yaw, rot_y=pitch)
        if i in (5, 11, 16, 21, 27):
            add_box(bm_br_conc, (mid.x, mid.y, mid.z * 0.5 - 1.0), (2.5, br_w * 0.64, mid.z + 2.0), rot_z=yaw)
        if i % 3 == 1:
            add_box(bm_br_masts, mid + Vector((0, 0, 5.2)), (0.20, 0.20, 9.2), rot_z=yaw)

    link_mesh_obj("Creek_Bridge_Structure", bm_br_conc, col, mats["bridge_concrete"], bevel_width=0.08)
    link_mesh_obj("Creek_Bridge_Deck", bm_br_road, col, mats["road"])
    link_mesh_obj("Creek_Bridge_Light_Masts", bm_br_masts, col, mats["bronze_trim"])

    # 4. PRIVATE YACHT MARINA + GLIDING CANAL YACHTS
    bm_piers = bmesh.new()
    bm_yhull = bmesh.new()
    bm_ydeck = bmesh.new()
    bm_yglass = bmesh.new()
    bm_wake = bmesh.new()

    add_box(bm_piers, (-74.0, 20.0, 0.65), (3.4, 52.0, 0.45), rot_z=-0.12)
    for py in (-2.0, 12.0, 26.0, 40.0):
        add_box(bm_piers, (-86.0, py, 0.62), (24.0, 1.9, 0.40), rot_z=-0.12)
        add_box(bm_piers, (-62.0, py + 2.0, 0.62), (18.0, 1.9, 0.40), rot_z=-0.12)

    marina_yachts = [
        (-86, 4.5, -0.12, 14.5), (-87, 18.5, -0.12, 16.0), (-88, 32.5, -0.12, 13.8),
        (-96, 5.8, -0.12, 15.2), (-97, 19.8, -0.12, 17.0), (-98, 33.8, -0.12, 14.2),
        (-61, 8.5, 3.02, 13.5),  (-62, 22.5, 3.02, 15.0),  (-63, 36.5, 3.02, 14.0),
        (-108, 12.0, -0.12, 18.5), (-110, 27.0, -0.12, 16.5), (-76, -11.5, -1.45, 19.0),
    ]
    for yx, yy, yyaw, ylen in marina_yachts:
        add_yacht_mesh(bm_yhull, bm_ydeck, bm_yglass, yx, yy, yyaw, ylen)

    for yx, yy, yyaw, ylen in [(-112.0, -142.0, 0.92, 19.5), (-32.0, 265.0, 0.48, 22.0)]:
        add_yacht_mesh(bm_yhull, bm_ydeck, bm_yglass, yx, yy, yyaw, ylen)
        bx = yx - math.cos(yyaw) * (ylen * 0.95)
        by = yy - math.sin(yyaw) * (ylen * 0.95)
        add_box(bm_wake, (bx, by, 0.04), (ylen * 1.6, 4.2, 0.04), rot_z=yyaw)

    link_mesh_obj("Marina_Timber_Piers", bm_piers, col, mats["marina_wood"])
    link_mesh_obj("Marina_Yacht_Hulls", bm_yhull, col, mats["yacht_white"], smooth=True)
    link_mesh_obj("Marina_Yacht_Decks", bm_ydeck, col, mats["marina_wood"])
    link_mesh_obj("Marina_Yacht_Windows", bm_yglass, col, mats["tower_glass"])
    link_mesh_obj("Canal_Yacht_Wakes", bm_wake, col, mats["wake"])

    # 5. HUMAN-SCALE PROMENADE + LUSH ARCHING PALM AVENUES & COASTAL CANOPY TREES
    bm_prail = bmesh.new()
    bm_cabana = bmesh.new()
    for i in range(48):
        th = -math.pi * 0.92 + i * (math.pi * 0.88 / 47.0)
        px = 12.0 + 70.5 * math.cos(th)
        py = 14.0 + 42.5 * math.sin(th)
        if py < 8.0:
            add_box(bm_prail, (px, py, PROMENADE_Z + 0.55), (0.08, 0.08, 1.1))
    for cx, cy in [(-24.0, -18.5), (-14.5, -20.0), (15.0, -19.5), (25.0, -17.5)]:
        add_box(bm_prail, (cx, cy, PROMENADE_Z + 1.4), (0.14, 0.14, 2.8))
        add_box(bm_cabana, (cx, cy, PROMENADE_Z + 2.85), (3.6, 3.6, 0.16))
    link_mesh_obj("Promenade_Railings_And_Posts", bm_prail, col, mats["dark_bronze"])
    link_mesh_obj("Promenade_Cabana_Canopies", bm_cabana, col, mats["city_villa"])

    bm_trunks = bmesh.new()
    bm_fronds = bmesh.new()
    palm_spots = [
        # Tower promenade & podium terraces (matching Photos 01 & 07!)
        (-34.0, -21.0, PROMENADE_Z, 7.6), (-24.0, -23.5, PROMENADE_Z, 8.2),
        (-13.5, -24.5, PROMENADE_Z, 7.2), (-4.0, -24.8, PROMENADE_Z, 7.5),
        (6.5, -24.5, PROMENADE_Z, 7.9), (17.5, -23.8, PROMENADE_Z, 8.4),
        (28.5, -22.2, PROMENADE_Z, 7.6), (39.5, -19.5, PROMENADE_Z, 8.1),
        (51.0, -15.0, PROMENADE_Z, 7.5), (-44.0, -16.0, PROMENADE_Z, 7.2),
        (-24.0, -13.5, 10.6, 5.6), (-17.5, -14.8, 10.6, 6.0),
        (17.0, -14.2, 10.6, 6.2), (24.5, -12.5, 10.6, 5.8),
        (-13.0, -11.5, 14.8, 5.2), (14.5, -11.2, 14.8, 5.5), (20.5, -8.0, 14.8, 5.2),
        # Coastal parks & opposite bank promenade palms
        (68, 16, PROMENADE_Z, 8.6), (82, 14, PROMENADE_Z, 8.0), (96, 12, PROMENADE_Z, 8.8),
        (110, 10, PROMENADE_Z, 7.9), (124, 7, PROMENADE_Z, 8.4), (138, 4, PROMENADE_Z, 8.0),
        (-202, -195, PROMENADE_Z, 8.4), (-198, -145, PROMENADE_Z, 8.0), (-193, -95, PROMENADE_Z, 8.6),
        (-188, -45, PROMENADE_Z, 7.8), (-180, 10, PROMENADE_Z, 8.2), (-170, 62, PROMENADE_Z, 8.5),
        (-156, 115, PROMENADE_Z, 8.0), (-140, 165, PROMENADE_Z, 8.3),
    ]
    for idx, (px, py, pz, ph) in enumerate(palm_spots):
        add_arching_palm(bm_trunks, bm_fronds, px, py, pz, ph, seed=idx * 0.73)

    # Organic multi-crown matte coastal tree clusters (displaced irregular foliage — ZERO shiny green marbles!)
    rng_t = random.Random(108)
    for tx, ty in [
        (85, 28), (112, 24), (138, 18), (165, 30), (195, 76), (148, 130), (218, 155),
        (-216, -210), (-212, -165), (-206, -120), (-200, -70), (-194, -18), (-184, 38),
        (-172, 92), (-154, 142), (-132, 210), (-106, 268), (-82, 325), (-55, 410), (-20, 485),
    ]:
        for k in range(4):
            ox, oy = rng_t.uniform(-9, 9), rng_t.uniform(-9, 9)
            rad = rng_t.uniform(2.0, 3.6)
            add_tapered_segment(bm_trunks, Vector((tx + ox, ty + oy, PROMENADE_Z)),
                                Vector((tx + ox, ty + oy, PROMENADE_Z + rad * 0.9)), 0.28, 0.20, segs=5)
            ret = bmesh.ops.create_icosphere(bm_fronds, subdivisions=2, radius=rad)
            for v in ret["verts"]:
                j = 0.72 + 0.56 * rng_t.random()
                v.co.x *= j
                v.co.y *= j
                v.co.z *= 0.58 * j
                v.co += Vector((tx + ox, ty + oy, PROMENADE_Z + rad * 0.95))

    link_mesh_obj("Environment_Palm_Trunks", bm_trunks, col, mats["bark"], smooth=True)
    link_mesh_obj("Environment_Foliage_Canopies", bm_fronds, col, mats["foliage"], smooth=True)

    # 6. RICH MULTI-LAYERED DUBAI CREEK CITY QUARTERS (85+ varied architectural structures fading into golden haze!)
    bm_city_sand = bmesh.new()
    bm_city_glass = bmesh.new()
    bm_city_villa = bmesh.new()
    bm_city_trim = bmesh.new()

    def add_terraced_midrise(x, y, w, d, h, yaw):
        """Type A: Terraced Mediterranean/Dubai waterfront mid-rise with stepped upper terrace & dark glazing."""
        add_box(bm_city_villa, (x, y, PROMENADE_Z + 2.5), (w * 1.06, d * 1.06, 5.0), rot_z=yaw)
        add_box(bm_city_sand, (x, y, PROMENADE_Z + 5.0 + h * 0.34), (w, d, h * 0.68), rot_z=yaw)
        add_box(bm_city_trim, (x, y, PROMENADE_Z + 5.0 + h * 0.68), (w * 1.04, d * 1.04, 0.9), rot_z=yaw)
        add_box(bm_city_sand, (x, y, PROMENADE_Z + 5.0 + h * 0.80), (w * 0.78, d * 0.80, h * 0.22), rot_z=yaw)
        add_box(bm_city_trim, (x, y, PROMENADE_Z + 5.0 + h * 0.92), (w * 0.82, d * 0.84, 0.9), rot_z=yaw)
        add_box(bm_city_glass, (x, y, PROMENADE_Z + 5.0 + h * 0.98), (w * 0.44, d * 0.44, h * 0.12), rot_z=yaw)

    def add_glass_highrise(x, y, w, d, h, yaw, twin=False, spire=False):
        """Type B: Contemporary Dubai Creek Harbour reflective glass skyscraper with stepped crown."""
        offsets = [(-w * 0.70, 0.0), (w * 0.70, 0.0)] if twin else [(0.0, 0.0)]
        for ox, oy in offsets:
            c, s = math.cos(yaw), math.sin(yaw)
            bx, by = x + ox * c - oy * s, y + ox * s + oy * c
            add_box(bm_city_villa, (bx, by, PROMENADE_Z + 5.5), (w * 1.24, d * 1.24, 11.0), rot_z=yaw)
            add_box(bm_city_glass, (bx, by, PROMENADE_Z + 11.0 + h * 0.41), (w, d, h * 0.82), rot_z=yaw)
            add_box(bm_city_sand, (bx, by, PROMENADE_Z + 11.0 + h * 0.89), (w * 0.80, d * 0.80, h * 0.14), rot_z=yaw)
            add_box(bm_city_trim, (bx, by, PROMENADE_Z + 11.0 + h * 0.98), (w * 0.84, d * 0.84, 2.2), rot_z=yaw)
            if spire:
                add_box(bm_city_glass, (bx, by, PROMENADE_Z + 11.0 + h * 1.07), (w * 0.42, d * 0.42, h * 0.16), rot_z=yaw)
                add_box(bm_city_trim, (bx, by, PROMENADE_Z + 11.0 + h * 1.20), (1.4, 1.4, h * 0.16), rot_z=yaw)

    def add_sandstone_tower(x, y, w, d, h, yaw):
        """Type C: Stepped warm limestone residential tower with recessed window grid."""
        add_box(bm_city_villa, (x, y, PROMENADE_Z + 4.8), (w * 1.28, d * 1.20, 9.6), rot_z=yaw)
        add_box(bm_city_sand, (x, y, PROMENADE_Z + 9.6 + h * 0.40), (w, d, h * 0.80), rot_z=yaw)
        add_box(bm_city_sand, (x, y, PROMENADE_Z + 9.6 + h * 0.86), (w * 0.76, d * 0.76, h * 0.16), rot_z=yaw)
        add_box(bm_city_trim, (x, y, PROMENADE_Z + 9.6 + h * 0.95), (w * 0.79, d * 0.79, 1.6), rot_z=yaw)

    def add_luxury_villa(x, y, w, d, h, yaw):
        """Type D: Multi-level cantilevered Dubai waterfront villa (replacing boxy garages!)."""
        c, s = math.cos(yaw), math.sin(yaw)
        # Ground floor limestone plinth & recessed glass facade
        add_box(bm_city_villa, (x, y, PROMENADE_Z + h * 0.28), (w, d, h * 0.56), rot_z=yaw)
        add_box(bm_city_glass, (x, y, PROMENADE_Z + h * 0.30), (w * 1.02, d * 0.76, h * 0.44), rot_z=yaw)
        # Cantilevered upper floor offset toward water with crisp white overhang slab & dark pergola
        ox, oy = 1.8 * c, 1.8 * s
        add_box(bm_city_villa, (x + ox, y + oy, PROMENADE_Z + h * 0.76), (w * 0.84, d * 0.82, h * 0.44), rot_z=yaw)
        add_box(bm_city_glass, (x + ox, y + oy, PROMENADE_Z + h * 0.76), (w * 0.86, d * 0.64, h * 0.30), rot_z=yaw)
        add_box(bm_city_trim, (x + ox, y + oy, PROMENADE_Z + h * 1.01), (w * 0.94, d * 0.92, 0.55), rot_z=yaw)

    # Quarter 1: Near-right peninsula coastal mid-rises & boutique waterfront towers
    add_terraced_midrise(116, 68, 34, 24, 34, -0.18)
    add_terraced_midrise(164, 82, 38, 26, 42, -0.15)
    add_sandstone_tower(195, 22, 26, 22, 70, -0.12)
    add_glass_highrise(242, 48, 24, 22, 94, -0.20)
    add_terraced_midrise(235, 118, 42, 28, 38, -0.25)
    add_sandstone_tower(292, 16, 28, 24, 86, -0.08)
    add_glass_highrise(318, 95, 24, 22, 112, -0.15, twin=True)
    add_terraced_midrise(156, 152, 36, 26, 36, -0.45)
    add_sandstone_tower(248, 215, 28, 24, 82, -0.35)
    add_glass_highrise(340, 225, 28, 26, 122, -0.22)
    add_sandstone_tower(415, 145, 32, 26, 102, -0.10)
    add_glass_highrise(465, 55, 28, 26, 126, -0.05, spire=True)
    add_terraced_midrise(385, 295, 44, 30, 46, -0.30)
    add_sandstone_tower(490, 265, 30, 26, 98, -0.18)
    add_glass_highrise(565, 185, 30, 28, 134, -0.10, twin=True)

    # Quarter 2: Left opposite canal bank — luxury villas along the water + stepped mid-rises & Creek Harbour skyline!
    for vy, vx, vh, vyaw in [
        (-255, -242, 9.0, -0.08), (-212, -238, 10.5, -0.10), (-168, -232, 9.5, -0.10),
        (-124, -226, 11.0, -0.12), (-80, -220, 10.0, -0.12), (-36, -214, 11.2, -0.14),
        (10, -206, 9.8, -0.15), (56, -196, 11.5, -0.18), (102, -184, 10.2, -0.22),
    ]:
        add_luxury_villa(vx, vy, 22, 26, vh, vyaw)

    add_terraced_midrise(-295, -155, 36, 42, 32, -0.12)
    add_terraced_midrise(-288, -62, 34, 44, 38, -0.12)
    add_terraced_midrise(-278, 36, 36, 42, 44, -0.14)
    add_sandstone_tower(-335, 115, 28, 24, 82, -0.18)
    add_glass_highrise(-275, 195, 24, 24, 102, -0.22, twin=True)
    add_sandstone_tower(-215, 265, 26, 24, 92, -0.28)
    add_glass_highrise(-165, 345, 28, 24, 124, -0.32)
    add_terraced_midrise(-138, 238, 36, 28, 40, -0.30)
    add_sandstone_tower(-365, 245, 30, 26, 112, -0.15)
    add_glass_highrise(-318, 355, 28, 28, 136, -0.20, spire=True)
    add_sandstone_tower(-235, 435, 32, 26, 116, -0.25)
    add_terraced_midrise(-92, 375, 40, 28, 34, -0.38)

    # Quarter 2b: Fill left-bank curving neighborhood (Y = 260..660, X = -420..-15) so Frame 69 shows real coastal quarters, NOT empty grey ground!
    for vx, vy, vh, vyaw in [
        (-155, 195, 11.0, -0.25), (-125, 265, 11.5, -0.32), (-92, 330, 10.5, -0.36),
        (-52, 395, 12.0, -0.40), (-10, 465, 11.0, -0.44), (35, 530, 11.5, -0.46),
        (-185, 455, 12.5, -0.28), (-135, 515, 12.0, -0.32), (-78, 565, 11.5, -0.36),
        (-20, 615, 11.0, -0.38), (55, 635, 12.0, -0.30),
    ]:
        add_luxury_villa(vx, vy, 24, 28, vh, vyaw)
    add_terraced_midrise(-225, 520, 44, 30, 36, -0.24)
    add_terraced_midrise(-145, 595, 46, 30, 32, -0.22)
    add_terraced_midrise(-45, 655, 44, 28, 28, -0.15)
    add_terraced_midrise(-305, 465, 42, 32, 46, -0.18)

    # Quarter 3: Multi-Depth Dubai Skyline Districts across Far Northern Shore & Distant Horizon
    # STRICT RULE: Preserve an OPEN LUMINOUS VISTA directly behind The Crest's bronze crown (X in [-60, +250], Y > 650)!
    rng_sky = random.Random(2026)
    skyline_clusters = [
        # West-North Creek Cluster (left horizon behind bridge & canal turn!)
        (-620, 790, 32, 28, 112, 0.12, "sand"), (-540, 820, 30, 28, 142, -0.08, "glass"),
        (-455, 760, 28, 26, 122, 0.05, "glass"), (-385, 845, 34, 28, 156, -0.14, "spire"),
        (-310, 780, 30, 26, 128, 0.10, "sand"), (-245, 860, 32, 28, 144, -0.06, "glass"),
        (-175, 830, 28, 26, 108, 0.15, "sand"),
        # Low-rise coastal ribbon along far northern bay shore (keeps open sky above crown!)
        (-190, 745, 54, 26, 26, -0.04, "mid"), (-85, 755, 56, 26, 24, -0.06, "mid"),
        (30, 765, 54, 26, 22, -0.08, "mid"), (145, 740, 54, 26, 24, -0.14, "mid"),
        (265, 650, 56, 26, 28, -0.22, "mid"), (390, 580, 58, 26, 32, -0.16, "mid"),
        # East-North Creek Harbour Cluster (gracefully right of the SW->NE open crown vista!)
        (560, 620, 30, 26, 128, 0.10, "sand"), (640, 565, 32, 28, 148, -0.15, "glass"),
        (725, 535, 36, 30, 126, 0.06, "sand"), (815, 550, 34, 28, 162, -0.10, "spire"),
    ]
    for fx, fy, fw, fd, fh, fyaw, kind in skyline_clusters:
        if kind == "spire":
            add_glass_highrise(fx, fy, fw, fd, fh, fyaw, spire=True)
        elif kind == "glass":
            add_glass_highrise(fx, fy, fw, fd, fh, fyaw)
        elif kind == "sand":
            add_sandstone_tower(fx, fy, fw, fd, fh, fyaw)
        else:
            add_terraced_midrise(fx, fy, fw, fd, fh, fyaw)

    # Ultra-distant soft skyline silhouettes (Y = 1150..2100) — left & far-right clusters ONLY, keeping SW->NE crown vista pure open sky!
    for i in range(36):
        dx = -1150.0 + i * 68.0 + rng_sky.uniform(-16, 16)
        # Keep the open sightline behind The Crest's bronze crown (both N and NE from SW camera) completely clear!
        if -140.0 < dx < 620.0:
            continue
        dy = rng_sky.uniform(1150.0, 2050.0)
        dh = rng_sky.uniform(68.0, 168.0)
        dw = rng_sky.uniform(26.0, 42.0)
        dd = rng_sky.uniform(24.0, 36.0)
        dyaw = rng_sky.uniform(-0.22, 0.22)
        if i % 3 == 0:
            add_glass_highrise(dx, dy, dw, dd, dh, dyaw, spire=(dh > 148.0))
        elif i % 3 == 1:
            add_sandstone_tower(dx, dy, dw, dd, dh, dyaw)
        else:
            add_terraced_midrise(dx, dy, dw * 1.4, dd * 1.1, min(dh, 56.0), dyaw)

    link_mesh_obj("City_Quarters_Sandstone", bm_city_sand, col, mats["city_sandstone"])
    link_mesh_obj("City_Quarters_Glass_Towers", bm_city_glass, col, mats["city_glass"])
    link_mesh_obj("City_Quarters_Villas_Podiums", bm_city_villa, col, mats["city_villa"])
    link_mesh_obj("City_Quarters_Bronze_Trim", bm_city_trim, col, mats["bronze_trim"])


# ---------------------------------------------------------------------------
# Luminous Golden-Hour Physical Sky, Balanced Lighting & Subtle Optical Bloom
# ---------------------------------------------------------------------------
def build_lighting_and_compositor(col):
    scene = bpy.context.scene

    # World: Luminous golden-hour Dubai Creek sky with warm sunlit horizon blending seamlessly into aerial haze!
    world = bpy.data.worlds.new("World_Golden_Hour_V2")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(6.8)
    sky.sun_rotation = math.radians(-102.0)
    sky.altitude = 45.0
    sky.air_density = 1.35
    sky.aerosol_density = 3.20
    sky.ozone_density = 1.35

    # Warm horizon airglow band smoothly matching add_aerial_haze so distant land melts seamlessly into sky!
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    rng_h = nt.nodes.new("ShaderNodeMapRange")
    rng_h.clamp = True
    rng_h.interpolation_type = "SMOOTHSTEP"
    rng_h.inputs["From Min"].default_value = -0.02
    rng_h.inputs["From Max"].default_value = 0.22
    rng_h.inputs["To Min"].default_value = 0.72
    rng_h.inputs["To Max"].default_value = 0.0
    mix_sky = nt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.inputs["B"].default_value = (6.4, 5.85, 5.05, 1.0)  # * 0.165 = (1.06, 0.97, 0.83) exact match to aerial haze!

    bg.inputs["Strength"].default_value = 0.165
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], rng_h.inputs["Value"])
    nt.links.new(sky.outputs["Color"], mix_sky.inputs["A"])
    nt.links.new(rng_h.outputs["Result"], mix_sky.inputs["Factor"])
    nt.links.new(mix_sky.outputs["Result"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Primary Sun Lamp: golden late-afternoon directional sun grazing bronze crown & penthouse terrace!
    sun_data = bpy.data.lights.new("Sun_Golden_Hour", type="SUN")
    sun_data.energy = 4.2
    sun_data.angle = math.radians(2.8)       # softer penumbra -> broad crisp sunbeam, zero harsh zebra bars!
    sun_data.use_temperature = True
    sun_data.temperature = 4050.0
    sun_obj = bpy.data.objects.new("Sun_Golden_Hour", sun_data)
    col.objects.link(sun_obj)
    az = math.radians(64.0)                  # diagonal golden sun grazing right terrace & bronze front-right fins!
    el = math.radians(13.5)
    sun_dir = Vector((-math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), -math.sin(el)))
    sun_obj.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    # Interior Penthouse Balanced Architectural Daylight
    def add_interior_area(name, loc, target, energy, sx, sy, kelvin, spread_deg):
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
    # Broad golden oblique sunbeam entering from right sliding doors onto floor, coffee tables & credenza niche!
    add_interior_area(
        "Penthouse_Window_Sun_Key",
        (5.55, -2.5, z0 + 2.30), (-2.4, -1.6, z0 + 0.35),
        energy=420.0, sx=5.4, sy=2.9, kelvin=3850.0, spread_deg=48.0
    )
    # Cool airy sky bounce from front open terrace (balanced shadow depth -> rich Architectural Digest tonal contrast!)
    add_interior_area(
        "Penthouse_Sky_Bounce_Fill",
        (-0.5, -7.4, z0 + 2.65), (-0.8, 0.5, z0 + 1.25),
        energy=105.0, sx=5.4, sy=2.8, kelvin=5800.0, spread_deg=118.0
    )

    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.08

    # Subtle Blender 5.3 Compositor Optical Bloom (gentle sunlit sheen on bronze edges & bright horizon!)
    ng = bpy.data.node_groups.new("VERMARE_Compositor", "CompositorNodeTree")
    scene.compositing_node_group = ng
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.55
    glare.inputs["Strength"].default_value = 0.16
    glare.inputs["Size"].default_value = 0.72
    glare.inputs["Tint"].default_value = (1.0, 0.94, 0.85, 1.0)
    out_c = ng.nodes.new("NodeGroupOutput")
    ng.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ng.links.new(glare.outputs["Image"], out_c.inputs["Image"])


# ---------------------------------------------------------------------------
# Redesigned Cinematic Camera Choreography (Tuned from Frame 69 Showstopper!)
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

    # Desktop 16:9 Hero Camera (exact required name: Camera_Hero)
    target = bpy.data.objects.new("Camera_Target", None)
    target.empty_display_type = "PLAIN_AXES"
    col.objects.link(target)

    cam_data = bpy.data.cameras.new("Camera_Hero_Data")
    cam_data.sensor_width = 36.0
    cam_data.lens = 28.0
    cam_data.clip_start = 0.15
    cam_data.clip_end = 14000.0
    cam = bpy.data.objects.new("Camera_Hero", cam_data)
    col.objects.link(cam)
    con = cam.constraints.new("TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    scene.camera = cam

    # Horizon-balanced camera arc:
    # - Frame 1: Monumental Dubai Creek waterfront establishing (Photo 01 composition)
    # - Frame 69: Above crown peak (153m > 149.15m) looking gently down (-6 deg) ->
    #             35% luminous golden sky above horizon, curving canal + bridge + city below,
    #             and the open bronze crown centered right-of-headline with massive 1536x674 headroom!
    # - Frame 91 & 108: 3/4 orbit around open crown rising proudly into bright golden sky (ref_4_5s!)
    # - Frame 142 -> 154 -> 164: Clean zero-clip descent through open bronze portal & terrace doors
    # - Frame 218 -> 240: Composed Photo 05 salon framing (walnut door, niche, sofa, tables, sunlight!)
    desktop_keys = [
        # (frame, cam_xyz, target_xyz, lens_mm)
        (1,   (-168.0, -335.0,  44.0),  (-46.0,   0.0,  82.0), 28.0),
        (28,  (-152.0, -264.0,  86.0),  (-40.0,   0.0, 102.0), 28.0),
        (46,  (-130.0, -192.0, 128.0),  (-32.0,   0.0, 120.0), 28.5),
        (69,  ( -90.0, -140.0, 152.5),  (-21.0,   0.0, 136.5), 29.0),  # HERO 3-SECOND SHOWSTOPPER!
        (91,  ( -50.0, -104.0, 145.5),  (-11.5,   0.0, 137.5), 29.0),  # 3/4 Open Crown rising into bright sky!
        (108, ( -24.0,  -82.0, 141.0),  ( -6.0,   0.0, 137.0), 28.5),  # Full crown readable for Ch 02!
        (120, (  -9.0,  -56.0, 135.5),  ( -3.0,  -2.0, 132.0), 29.0),  # Descending toward sunlit salon
        (142, (  -0.9,  -21.0, 128.65), ( -0.4,  -3.5, 127.0), 28.5),  # Aligned to open bronze portal
        (154, (  -0.2,  -12.5, 127.65), (  0.2,  -2.0, 126.9), 28.0),  # Passing between gleaming bronze fins
        (164, (   0.0,   -8.2, 127.35), (  0.3,  -1.4, 126.85),27.0),  # Crossing open terrace threshold
        (188, (  -1.35,  -7.50,127.08), (  0.40, -0.75,126.80),25.5),  # Gliding laterally inside salon
        (218, (  -2.05,  -7.35,126.92), (  0.30, -0.45,126.78),25.0),  # Photo 05 editorial composition (door -> terrace)!
        (240, (  -2.18,  -7.25,126.92), (  0.35, -0.40,126.78),25.0),  # Gentle calm finish hold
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

    # Mobile 9:16 Vertical Camera (exact required name: Camera_Mobile)
    t_mob = bpy.data.objects.new("Camera_Mobile_Target", None)
    col.objects.link(t_mob)
    cm_data = bpy.data.cameras.new("Camera_Mobile_Data")
    cm_data.sensor_width = 36.0
    cm_data.sensor_fit = "VERTICAL"
    cm_data.lens = 26.0
    cm_data.clip_start = 0.15
    cm_data.clip_end = 14000.0
    c_mob = bpy.data.objects.new("Camera_Mobile", cm_data)
    col.objects.link(c_mob)
    con_m = c_mob.constraints.new("TRACK_TO")
    con_m.target = t_mob
    con_m.track_axis = "TRACK_NEGATIVE_Z"
    con_m.up_axis = "UP_Y"

    mobile_keys = [
        (1,   (-108.0, -335.0,  46.0),  (  0.0,   0.0,  78.0), 25.0),
        (28,  ( -96.0, -262.0,  88.0),  (  0.0,   0.0,  98.0), 25.5),
        (46,  ( -82.0, -195.0, 128.0),  (  0.0,   0.0, 118.0), 26.0),
        (69,  ( -58.0, -148.0, 152.5),  (  0.0,   0.0, 134.0), 26.5),
        (91,  ( -34.0, -114.0, 145.5),  (  0.0,   0.0, 136.0), 27.0),
        (108, ( -15.0,  -88.0, 141.0),  (  0.0,   0.0, 136.0), 26.5),
        (120, (  -6.0,  -60.0, 135.5),  (  0.0,  -2.0, 131.5), 26.0),
        (142, (  -0.8,  -22.0, 128.5),  (  0.0,  -3.5, 127.0), 24.5),
        (154, (  -0.1,  -12.5, 127.65), (  0.0,  -2.0, 126.9), 23.0),
        (164, (   0.0,   -8.2, 127.35), (  0.0,  -1.4, 126.85),22.0),
        (188, (  -0.9,   -7.5, 127.10), (  0.15, -0.9, 126.82),21.0),
        (218, (  -1.4,   -7.2, 126.95), (  0.10, -0.6, 126.80),21.0),
        (240, (  -1.5,   -7.1, 126.95), (  0.15, -0.55,126.80),21.0),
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


def main():
    os.makedirs(SCRIPT_DIR, exist_ok=True)
    scene = reset_scene()

    col_env = get_or_create_collection("Environment")
    col_tower = get_or_create_collection("Tower_Architecture")
    col_room = get_or_create_collection("Penthouse_Interior")
    col_lc = get_or_create_collection("Lighting_And_Camera")

    mats = build_materials()
    build_environment(col_env, mats)
    build_tower_architecture(col_tower, mats)
    build_penthouse_interior(col_room, mats)
    build_lighting_and_compositor(col_lc)
    build_cameras(col_lc)
    configure_default_render(scene)

    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_SCENE_V2)
    total_verts = sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH")
    print(f"[OK] Saved v2 photoreal scene: {OUT_SCENE_V2} ({len(bpy.data.objects)} objects, {total_verts} verts)")


if __name__ == "__main__":
    main()
