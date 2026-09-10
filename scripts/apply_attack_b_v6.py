#!/usr/bin/env python3
"""Apply Hyanga attack_b v6 pack to data / engine / dist."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOW = ROOT / "_hyanga_show"

TARGETS = [
    ROOT / "data/sprites/hyanga/attack_b",
    ROOT / "docs/art/sprites/hyanga/engine/attack_b",
    ROOT / "dist/sprites/hyanga/attack_b",
]

PEAK = SHOW / "attack_b_00_peak_cell1216.png"
LOOP = SHOW / "attack_b_01_loop_cell1216.png"
SHEET = SHOW / "attack_b_sheet_v6_loop.png"


def measure_frame(path: Path) -> dict:
    import numpy as np

    a = __import__("numpy").array(Image.open(path).convert("RGBA"))
    ys, xs = __import__("numpy").where(a[:, :, 3] > 16)
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
    y1 = int(ys.max())
    mid = y1 - 70
    cols = __import__("numpy").any(a[max(0, mid - 12) : mid + 13, :, 3] > 16, axis=0)
    cx = __import__("numpy").where(cols)[0]
    body = int(cx[-1] - cx[0] + 1) if len(cx) else 0
    return {
        "char_size": [x1 - x0 + 1, y1 - y0 + 1],
        "body_band_w": body,
        "foot": [608.0, 1200.0],
        "clipped_top": y0 <= 0,
    }


def save_webp(png: Path, webp: Path, quality: int = 88) -> None:
    Image.open(png).convert("RGBA").save(webp, "WEBP", quality=quality, method=6)


def main() -> None:
    if not PEAK.exists() or not LOOP.exists() or not SHEET.exists():
        raise FileNotFoundError("Run hyanga_alpha_pack.py first")

    frame_specs = [
        (0, "peak", PEAK),
        (1, "peak_loop", LOOP),
        (2, "peak", PEAK),
        (3, "peak_loop", LOOP),
    ]
    m0 = measure_frame(PEAK)
    m1 = measure_frame(LOOP)

    manifest = {
        "id": "attack_b",
        "cell": 1216,
        "pivot": "bottom-center",
        "pad_bottom": 16,
        "size_policy": "v6 redraw peak+peak_loop; alpha harden v2",
        "idle_ref": [258, 430],
        "idle_body_band_w": 195,
        "note": "Hyanga attack_b v6 whole redraw. peak↔peak_loop hair sway. Not idle composite.",
        "playback": "attack_b_peak_peak_loop",
        "cols": 4,
        "rows": 1,
        "frame_count": 4,
        "sheet": "attack_b_sheet.png",
        "loop": True,
        "art_version": "attack_b_v6_alpha_harden_v2_2026-09-10",
        "ref_cell": 512,
        "frames": [],
    }

    metas = [m0, m1, m0, m1]
    sources = ["hyanga_attack_b_peak_v6", "hyanga_attack_b_peak_loop_v6"] * 2

    for (idx, role, src), meta, source in zip(frame_specs, metas, sources):
        manifest["frames"].append(
            {
                "index": idx,
                "name": f"attack_b_{idx:02d}.png",
                "role": role,
                "duration_ms": 160,
                "file": f"frames/attack_b_{idx:02d}.png",
                "source": source,
                "char_size": meta["char_size"],
                "body_band_w": meta["body_band_w"],
                "applied_scale": 1.0,
                "scale_mode": "v6_whole_redraw",
                "foot": meta["foot"],
                "clipped_top": meta["clipped_top"],
            }
        )

    for base in TARGETS:
        frames_dir = base / "frames"
        frames_dir.mkdir(parents=True, exist_ok=True)
        for idx, role, src in frame_specs:
            dst = frames_dir / f"attack_b_{idx:02d}.png"
            shutil.copy2(src, dst)
            if "data" in base.parts:
                save_webp(dst, dst.with_suffix(".webp"))
        shutil.copy2(SHEET, base / "attack_b_sheet.png")
        if "data" in base.parts or "dist" in base.parts:
            save_webp(base / "attack_b_sheet.png", base / "attack_b_sheet.webp")
        (base / "attack_b.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print("applied", base)

    print("done", manifest["art_version"])


if __name__ == "__main__":
    main()
