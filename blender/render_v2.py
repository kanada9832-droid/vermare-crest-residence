"""
v2 Render & Benchmark Helper (works on `blender/crest_residence_scene_v2.blend`,
writes exclusively to `blender/renders_v2/` so v1 renders stay untouched for comparison).

Modes:
  - frame69      : Renders Hero Frame 69 + Frame 1 + Frame 91 + Frame 218 for rapid lookdev
  - checkpoints  : Renders all 12 spec §5.1 frames (1, 46, 69, 91, 108, 120, 142, 154, 164, 188, 218, 240)
  - compare      : Benchmarks EEVEE Raytracing vs Cycles CUDA on 1 exterior (f69) + 1 interior (f218)
  - draft        : Renders low-res draft animation sequence
  - final        : Resumable high-res final 240-frame sequence (1920x1080 desktop / 720x1280 mobile)
"""

import argparse
import ctypes
import os
import sys
import time
import bpy


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def get_mem_mb():
    try:
        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(pmc)
        h = ctypes.windll.kernel32.GetCurrentProcess()
        ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
        return pmc.WorkingSetSize / (1024 * 1024), pmc.PeakWorkingSetSize / (1024 * 1024)
    except Exception:
        return 0.0, 0.0


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
RENDERS_V2 = os.path.join(SCRIPT_DIR, "renders_v2")


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", required=True, choices=["frame69", "checkpoints", "compare", "draft", "final"])
    p.add_argument("--engine", default="BLENDER_EEVEE", choices=["BLENDER_EEVEE", "CYCLES"])
    p.add_argument("--camera", default="desktop", choices=["desktop", "mobile"])
    p.add_argument("--width", type=int, default=0)
    p.add_argument("--height", type=int, default=0)
    p.add_argument("--samples", type=int, default=0)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--resume", action="store_true")
    return p.parse_args(argv)


def configure_engine(scene, engine: str, samples: int):
    scene.render.engine = engine
    if engine == "BLENDER_EEVEE":
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples or 36
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = True
    else:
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


def render_one(scene, frame: int, filepath: str):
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

    if args.mode == "frame69":
        out = os.path.join(RENDERS_V2, "lookdev")
        os.makedirs(out, exist_ok=True)
        select_camera(scene, args.camera, args.width or 1280, args.height or 720)
        configure_engine(scene, args.engine, args.samples or 32)
        for fr in (69, 1, 91, 218):
            fp = os.path.join(out, f"lookdev_f{fr:03d}.png")
            dt = render_one(scene, fr, fp)
            print(f"[LOOKDEV] f{fr:03d} -> {os.path.basename(fp)} ({dt:.2f}s)")

    elif args.mode == "checkpoints":
        out = os.path.join(RENDERS_V2, f"checkpoints_{args.camera}")
        os.makedirs(out, exist_ok=True)
        w = args.width or (1280 if args.camera == "desktop" else 540)
        h = args.height or (720 if args.camera == "desktop" else 960)
        select_camera(scene, args.camera, w, h)
        configure_engine(scene, args.engine, args.samples or 32)
        # Exact 12 frames from Spec §5.1
        frames = [1, 46, 69, 91, 108, 120, 142, 154, 164, 188, 218, 240]
        total = 0.0
        for fr in frames:
            pct = round((fr - 1) / 239.0 * 100)
            fp = os.path.join(out, f"cp_f{fr:03d}_{pct:03d}pct.png")
            dt = render_one(scene, fr, fp)
            total += dt
            print(f"[CP] f{fr:03d} ({pct:3d}%) -> {os.path.basename(fp)} ({dt:.2f}s)")
        print(f"[DONE] 12 checkpoints ({args.camera}) in {total:.1f}s (avg {total/len(frames):.2f}s/f)")

    elif args.mode == "compare":
        out = os.path.join(RENDERS_V2, "engine_compare")
        os.makedirs(out, exist_ok=True)
        select_camera(scene, "desktop", args.width or 1280, args.height or 720)
        for eng, smp in [("BLENDER_EEVEE", 40), ("CYCLES", 32)]:
            configure_engine(scene, eng, smp)
            times = []
            for label, fr in [("ext_f069", 69), ("ext_f070", 70), ("int_f218", 218), ("int_f219", 219)]:
                fp = os.path.join(out, f"{eng.lower()}_{label}.png")
                dt = render_one(scene, fr, fp)
                cur_mb, peak_mb = get_mem_mb()
                times.append(dt)
                print(f"[COMPARE] {eng} {label}: {dt:.2f}s | RAM={cur_mb:.0f}MB (peak {peak_mb:.0f}MB)")
            avg = sum(times) / len(times)
            print(f"[SUMMARY] {eng} avg={avg:.2f}s/f | est 240f={avg*240/60:.1f} min")

    elif args.mode in ("draft", "final"):
        is_draft = (args.mode == "draft")
        out = os.path.join(RENDERS_V2, f"{args.mode}_{args.camera}")
        os.makedirs(out, exist_ok=True)
        if is_draft:
            w = args.width or (960 if args.camera == "desktop" else 450)
            h = args.height or (540 if args.camera == "desktop" else 800)
            smp = args.samples or 14
        else:
            w = args.width or (1920 if args.camera == "desktop" else 720)
            h = args.height or (1080 if args.camera == "desktop" else 1280)
            smp = args.samples or (32 if args.camera == "desktop" else 24)
        select_camera(scene, args.camera, w, h)
        configure_engine(scene, args.engine, smp)
        t0 = time.perf_counter()
        rendered, skipped = 0, 0
        for fr in range(scene.frame_start, scene.frame_end + 1, args.step):
            fp = os.path.join(out, f"frame_{fr:04d}.png")
            if args.resume and os.path.exists(fp) and os.path.getsize(fp) > 2048:
                skipped += 1
                continue
            render_one(scene, fr, fp)
            rendered += 1
            if rendered % 20 == 0 or fr == scene.frame_end:
                el = time.perf_counter() - t0
                rate = el / max(rendered, 1)
                rem = ((scene.frame_end - fr) // args.step) * rate
                print(f"[{args.mode.upper()}] f{fr:03d}/{scene.frame_end} | {rate:.2f}s/f | ETA {rem:.0f}s")
        print(f"[DONE] {args.mode} ({args.camera}): rendered={rendered}, skipped={skipped}, total={time.perf_counter()-t0:.1f}s")


if __name__ == "__main__":
    main()
