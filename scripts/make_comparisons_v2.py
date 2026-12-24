"""
Generates 3 crisp side-by-side Before (v1) vs After (v2) comparison plates for Prompt #2 §5.5:
  1. docs/verification_v2/compare-01-panorama.jpg   (Waterfront panorama & skyline context)
  2. docs/verification_v2/compare-02-crown.jpg      (Open bronze crown & horizon headroom)
  3. docs/verification_v2/compare-03-interior.jpg   (Penthouse living salon craft & lighting)
"""

import os
from PIL import Image, ImageDraw, ImageFont

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V1_DIR = os.path.join(PROJECT, "docs", "verification")
V2_DIR = os.path.join(PROJECT, "docs", "verification_v2")


def make_pair(before_path: str, after_path: str, out_path: str, title: str,
              left_label: str = "BEFORE (v1)", right_label: str = "AFTER (v2)"):
    im_a = Image.open(before_path).convert("RGB")
    im_b = Image.open(after_path).convert("RGB")
    target_w, target_h = 960, 600
    im_a = im_a.resize((target_w, target_h), Image.Resampling.LANCZOS)
    im_b = im_b.resize((target_w, target_h), Image.Resampling.LANCZOS)

    header_h = 54
    gap = 12
    canvas = Image.new("RGB", (target_w * 2 + gap, target_h + header_h), (16, 25, 22))
    canvas.paste(im_a, (0, header_h))
    canvas.paste(im_b, (target_w + gap, header_h))

    draw = ImageDraw.Draw(canvas)
    try:
        font_title = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 20)
        font_badge = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 16)
    except Exception:
        font_title = ImageFont.load_default()
        font_badge = ImageFont.load_default()

    draw.text((20, 15), title, fill=(255, 249, 237), font=font_title)
    draw.rectangle([(14, header_h + 14), (170, header_h + 46)], fill=(16, 25, 22))
    draw.text((24, header_h + 21), left_label, fill=(226, 200, 159), font=font_badge)
    draw.rectangle([(target_w + gap + 14, header_h + 14), (target_w + gap + 170, header_h + 46)], fill=(16, 25, 22))
    draw.text((target_w + gap + 24, header_h + 21), right_label, fill=(226, 200, 159), font=font_badge)

    canvas.save(out_path, quality=92)
    print(f"[OK] Saved {out_path}")


def main():
    os.makedirs(V2_DIR, exist_ok=True)
    make_pair(
        os.path.join(V1_DIR, "scroll-fwd-000pct.png"),
        os.path.join(V2_DIR, "vp-desktop-1440x900-000pct.png"),
        os.path.join(V2_DIR, "compare-01-panorama.jpg"),
        "01. PANORAMA & WATERFRONT — Dubai Creek embankments, curved bridge, marina & layered city haze",
    )
    make_pair(
        os.path.join(V1_DIR, "scroll-fwd-050pct.png"),
        os.path.join(V2_DIR, "vp-desktop-1440x900-044pct_crown.png"),
        os.path.join(V2_DIR, "compare-02-crown.jpg"),
        "02. THE OPEN CROWN — Transparent double-tier glazed pavilion, luminous horizon & safe headroom",
    )
    make_pair(
        os.path.join(V1_DIR, "scroll-fwd-100pct.png"),
        os.path.join(V2_DIR, "vp-desktop-1440x900-092pct_interior.png"),
        os.path.join(V2_DIR, "compare-03-interior.jpg"),
        "03. PENTHOUSE LIVING SALON — Tailored linen sofa, travertine tables, monograph, relief art & sunlit balance",
    )


if __name__ == "__main__":
    main()
