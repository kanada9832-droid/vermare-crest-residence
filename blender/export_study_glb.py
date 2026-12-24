"""
Exports the standalone simplified architectural study model (`crest_tower_study.blend`)
to a clean, Y-up, normalized, web-ready GLB (`public/models/crest-tower.glb`).

Preserves key architectural node names for Three.js inspection and hotspot framing:
  - Podium_Travertine_Tiers
  - Tower_Curtain_Wall_Glass
  - Tower_Bronze_Fins_And_Crown
  - Crown_Penthouse_Drum
  - Crown_Sky_Terrace_Deck
  - Study_Presentation_Base
"""

import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
OUT_GLB = os.path.join(PROJECT_DIR, "public", "models", "crest-tower.glb")


def bake_clean_pbr_materials_for_gltf():
    """Simplifies procedural shader graphs into glTF-exportable PBR Principled BSDF
    properties so Three.js renders identical bronze, travertine, dark glass, and warm glow
    without procedural Blender-only noise nodes dropping to flat grey."""
    presets = {
        "Mat_Champagne_Bronze":  ((0.56, 0.44, 0.29, 1.0), 0.90, 0.28, (0, 0, 0, 1), 0.0, 1.0),
        "Mat_Dark_Bronze":       ((0.16, 0.13, 0.10, 1.0), 0.80, 0.36, (0, 0, 0, 1), 0.0, 1.0),
        "Mat_Travertine_Honed":  ((0.76, 0.70, 0.60, 1.0), 0.02, 0.52, (0, 0, 0, 1), 0.0, 1.0),
        "Mat_Tower_Glass":       ((0.16, 0.27, 0.37, 1.0), 0.38, 0.10, (0, 0, 0, 1), 0.0, 1.0),
        "Mat_Clear_Glass":       ((0.78, 0.86, 0.90, 1.0), 0.10, 0.08, (0, 0, 0, 1), 0.0, 0.28),
        "Mat_Warm_Interior_Glow":((0.86, 0.72, 0.50, 1.0), 0.00, 0.65, (1.0, 0.80, 0.52, 1.0), 1.45, 1.0),
        "Mat_Pool_Water":        ((0.09, 0.34, 0.39, 1.0), 0.15, 0.08, (0, 0, 0, 1), 0.0, 1.0),
    }
    for mat in bpy.data.materials:
        if mat.name not in presets:
            continue
        col, met, rough, em_col, em_str, alpha = presets[mat.name]
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Metallic"].default_value = met
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Emission Color"].default_value = em_col
        bsdf.inputs["Emission Strength"].default_value = em_str
        bsdf.inputs["Alpha"].default_value = alpha
        if alpha < 0.99:
            mat.surface_render_method = "BLENDED"
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def main():
    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)

    # Remove lights & cameras before export; keep only architectural study meshes
    study_col = bpy.data.collections.get("Tower_Study_Model")
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or (study_col and obj.name not in study_col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)

    # Normalize scale so tower height (~150m) becomes ~3.0 Three.js units centered cleanly at base Y=0
    scale_factor = 0.02  # 150m -> 3.0m hero scale for smooth Three.js OrbitControls!
    root = bpy.data.objects.new("The_Crest_Residence_Root", None)
    bpy.context.scene.collection.objects.link(root)
    for obj in list(bpy.data.objects):
        if obj.type == "MESH":
            obj.parent = root
    root.scale = (scale_factor, scale_factor, scale_factor)
    bpy.context.view_layer.update()

    bake_clean_pbr_materials_for_gltf()

    # Export clean Y-up glTF binary with applied modifiers (bevels baked!)
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_draco_mesh_compression_enable=False,
    )

    size_kb = os.path.getsize(OUT_GLB) / 1024.0
    mesh_count = sum(1 for o in bpy.data.objects if o.type == "MESH")
    print(f"[OK] Exported GLB: {OUT_GLB} ({size_kb:.1f} KB, {mesh_count} meshes)")


if __name__ == "__main__":
    main()
