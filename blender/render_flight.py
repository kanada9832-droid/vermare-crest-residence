"""
Flexible headless render runner for VERMARE — The Crest Residence (Blender 5.3.1).

Usage:
  blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
    blender/crest_residence_scene.blend --python blender/render_flight.py -- \
    --mode checkpoints|compare|draft|final|study-fallbacks [options]
"""

import argparse
import os
import sys
import time
import bpy
from mathutils import Vector


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
RENDERS_DIR = os.path.join(SCRIPT_DIR, "renders")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", required=True, choices=["checkpoints", "compare", "draft", "final", "study-fallbacks"])
    p.add_argument("--engine", default="BLENDER_EEVEE", choices=["BLENDER_EEVEE", "CYCLES"])
    p.add_argument("--camera", default="desktop", choices=["desktop", "mobile"])
    p.add_argument("--width", type=int, default=0)
    p.add_argument("--height", type=int, default=0)
    p.add_argument("--samples", type=int, default=0)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--outdir", default="")
    p.add_argument("--resume", action="store_true")
    return p.parse_args(argv)


def configure_engine(scene, engine: str, samples: int):
    scene.render.engine = engine
    if engine == "BLENDER_EEVEE":
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples or 48
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
    else:
        # Cycles via CUDA on RTX 3050 Ti (strictly CUDA, not OptiX!)
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = (d.type == "CUDA")
        scene.cycles.device = "GPU"
        scene.cycles.samples = samples or 32
        scene.cycles.use_denoising = True
        scene.cycles.max_bounces = 8
        scene.cycles.diffuse_bounces = 4
        scene.cycles.glossy_bounces = 4
        scene.cycles.transmission_bounces = 6
        scene.cycles.transparent_max_bounces = 8
        scene.cycles.sample_clamp_indirect = 10.0


def select_camera(scene, cam_choice: str, w: int, h: int):
    if cam_choice == "mobile":
        scene.camera = bpy.data.objects["Camera_Mobile"]
        scene.render.resolution_x = w or 720
        scene.render.resolution_y = h or 1280
    else:
        scene.camera = bpy.data.objects["Camera_Hero"]
        scene.render.resolution_x = w or 1920
        scene.render.resolution_y = h or 1080
    scene.render.resolution_percentage = 100


def render_frame(scene, frame: int, filepath: str):
    scene.frame_set(frame)
    scene.render.filepath = filepath
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return time.perf_counter() - t0


def main():
    args = parse_args()
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    if args.mode == "checkpoints":
        out = args.outdir or os.path.join(RENDERS_DIR, f"checkpoints_{args.camera}")
        os.makedirs(out, exist_ok=True)
        w = args.width or (960 if args.camera == "desktop" else 540)
        h = args.height or (540 if args.camera == "desktop" else 960)
        select_camera(scene, args.camera, w, h)
        configure_engine(scene, args.engine, args.samples or 32)
        # Exact checkpoints required by spec §5: 0, 20, 38, 50, 59, 64, 68, 78, 91, 100%
        cps = [
            (0, 1), (20, 48), (38, 91), (50, 120), (59, 142),
            (64, 154), (68, 164), (78, 187), (91, 218), (100, 240),
        ]
        total = 0.0
        for pct, fr in cps:
            fp = os.path.join(out, f"cp_{pct:03d}pct_f{fr:03d}.png")
            dt = render_frame(scene, fr, fp)
            total += dt
            print(f"[CP] {pct:3d}% (f{fr:03d}) -> {os.path.basename(fp)} ({dt:.2f}s)")
        print(f"[DONE] 10 checkpoints in {total:.2f}s (avg {total/len(cps):.2f}s/frame)")

    elif args.mode == "compare":
        out = args.outdir or os.path.join(RENDERS_DIR, "engine_compare")
        os.makedirs(out, exist_ok=True)
        select_camera(scene, "desktop", args.width or 1280, args.height or 720)
        test_frames = [(0, 1), (50, 120), (64, 154), (91, 218)]
        for eng, smp in [("BLENDER_EEVEE", 48), ("CYCLES", 32)]:
            configure_engine(scene, eng, smp)
            times = []
            for pct, fr in test_frames:
                fp = os.path.join(out, f"{eng.lower()}_{pct:03d}pct_f{fr:03d}.png")
                dt = render_frame(scene, fr, fp)
                times.append(dt)
                print(f"[COMPARE] {eng} {pct:3d}% f{fr:03d}: {dt:.2f}s")
            print(f"[SUMMARY] {eng} avg={sum(times)/len(times):.2f}s/frame | est 240f={sum(times)/len(times)*240/60:.1f} min")

    elif args.mode in ("draft", "final"):
        is_draft = (args.mode == "draft")
        default_dir = os.path.join(RENDERS_DIR, f"{args.mode}_{args.camera}")
        out = args.outdir or default_dir
        os.makedirs(out, exist_ok=True)
        if is_draft:
            w = args.width or (854 if args.camera == "desktop" else 480)
            h = args.height or (480 if args.camera == "desktop" else 854)
            smp = args.samples or 16
        else:
            w = args.width or (1920 if args.camera == "desktop" else 720)
            h = args.height or (1080 if args.camera == "desktop" else 1280)
            smp = args.samples or (48 if args.engine == "BLENDER_EEVEE" else 32)
        select_camera(scene, args.camera, w, h)
        configure_engine(scene, args.engine, smp)
        t_start = time.perf_counter()
        rendered = 0
        skipped = 0
        for fr in range(scene.frame_start, scene.frame_end + 1, args.step):
            fp = os.path.join(out, f"frame_{fr:04d}.png")
            if args.resume and os.path.exists(fp) and os.path.getsize(fp) > 1024:
                skipped += 1
                continue
            render_frame(scene, fr, fp)
            rendered += 1
            if rendered % 20 == 0 or fr == scene.frame_end:
                elapsed = time.perf_counter() - t_start
                rate = elapsed / max(rendered, 1)
                rem = ((scene.frame_end - fr) // args.step) * rate
                print(f"[{args.mode.upper()}] f{fr:03d}/{scene.frame_end} | {rate:.2f}s/f | ETA {rem:.0f}s")
        print(f"[DONE] {args.mode} ({args.camera}): rendered={rendered}, skipped={skipped}, total={time.perf_counter()-t_start:.1f}s")

    elif args.mode == "study-fallbacks":
        # Renders 3 static dark-studio fallback images from crest_tower_study.blend
        # for browsers where WebGL is unavailable (spec §7.3!)
        out = args.outdir or os.path.join(PROJECT_DIR, "public", "media", "study-fallbacks")
        os.makedirs(out, exist_ok=True)
        configure_engine(scene, args.engine, args.samples or 48)
        scene.render.resolution_x = args.width or 960
        scene.render.resolution_y = args.height or 1080
        scene.render.image_settings.file_format = "JPEG"
        scene.render.image_settings.quality = 88
        cam = bpy.data.objects["Camera_Study"]
        scene.camera = cam

        views = [
            ("tower",   (112.0, -215.0,  92.0), (0.0, 0.0,  74.0), 48.0),
            ("crown",   ( 46.0,  -88.0, 146.0), (0.0, 0.0, 134.0), 52.0),
            ("podium",  ( 78.0, -108.0,  22.0), (0.0, 0.0,  11.0), 44.0),
        ]
        for key, loc, tgt, lens in views:
            cam.location = Vector(loc)
            cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens = lens
            fp = os.path.join(out, f"study-{key}.jpg")
            dt = render_frame(scene, 1, fp)
            print(f"[STUDY] {key} -> {fp} ({dt:.2f}s)")


if __name__ == "__main__":
    main()
