#!/usr/bin/env python3
"""Hyanga attack_b v6 — studio BG → clean RGBA + 1216 cell pack + loop GIF."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOW = ROOT / "_hyanga_show"
CELL = 1216
PAD_BOTTOM = 16
FOOT = (CELL // 2, CELL - PAD_BOTTOM)


def sample_bg_key(rgba: np.ndarray) -> tuple[int, int, int]:
    h, w = rgba.shape[:2]
    pts = [
        rgba[8, 8, :3],
        rgba[8, w - 9, :3],
        rgba[h - 9, 8, :3],
        rgba[h - 9, w - 9, :3],
        rgba[h // 2, 8, :3],
        rgba[8, w // 2, :3],
    ]
    return tuple(int(x) for x in np.median(pts, axis=0))


def bg_mask_flood(rgba: np.ndarray, key: tuple[int, int, int], tol: int = 34) -> np.ndarray:
    """Mark studio background via corner flood on L1 color distance."""
    from collections import deque

    h, w = rgba.shape[:2]
    rgb = rgba[:, :, :3].astype(np.int16)
    kr, kg, kb = key
    dist = np.abs(rgb[:, :, 0] - kr) + np.abs(rgb[:, :, 1] - kg) + np.abs(rgb[:, :, 2] - kb)
    bg_like = dist <= tol
    bg = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for y, x in [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]:
        if bg_like[y, x] and not bg[y, x]:
            bg[y, x] = True
            q.append((y, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and not bg[ny, nx] and bg_like[ny, nx]:
                bg[ny, nx] = True
                q.append((ny, nx))
    return bg


def despill(rgba: np.ndarray, key: tuple[int, int, int], strength: float = 0.65) -> np.ndarray:
    """Pull foreground RGB away from studio key (reduces gray/green fringe on white)."""
    out = rgba.copy()
    alpha = out[:, :, 3]
    fg = alpha > 0
    if not fg.any():
        return out
    kr, kg, kb = key
    rgb = out[:, :, :3].astype(np.float32)
    for c, k in enumerate((kr, kg, kb)):
        ch = rgb[:, :, c]
        spill = np.maximum(0.0, k - ch) * strength
        rgb[:, :, c] = np.clip(ch + spill, 0, 255)
    out[:, :, :3] = rgb.astype(np.uint8)
    return out


def remove_studio_bg(im: Image.Image, *, tol: int = 34, soft: int = 14) -> Image.Image:
    rgba = np.array(im.convert("RGBA"))
    key = sample_bg_key(rgba)
    bg = bg_mask_flood(rgba, key, tol=tol)
    rgb = rgba[:, :, :3].astype(np.int16)
    kr, kg, kb = key
    dist = np.abs(rgb[:, :, 0] - kr) + np.abs(rgb[:, :, 1] - kg) + np.abs(rgb[:, :, 2] - kb)

    alpha = np.zeros(rgba.shape[:2], dtype=np.uint8)
    # Outside flood: transparent
    alpha[bg] = 0
    # Foreground: fully opaque
    alpha[~bg] = 255
    # Soft edge band on boundary pixels
    edge = (~bg) & (dist <= tol + soft)
    if edge.any():
        alpha[edge] = np.clip(((dist[edge] - tol) / max(1, soft) * 255), 0, 255).astype(np.uint8)

    # Harden: no hazy body — opaque inside silhouette
    alpha = _harden_alpha(alpha, min_opaque=200)

    out = rgba.copy()
    out[:, :, 3] = alpha
    transparent = alpha == 0
    out[transparent, :3] = 0
    out = despill(out, key)
    return Image.fromarray(out)


def _harden_alpha(alpha: np.ndarray, min_opaque: int = 200) -> np.ndarray:
    """Remove semi-transparent speckles; keep crisp body."""
    a = alpha.astype(np.uint8).copy()
    h, w = a.shape
    # Morphological close small holes in foreground (3x3)
    fg = a >= min_opaque
    for _ in range(2):
        fg2 = fg.copy()
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                if fg[y, x]:
                    continue
                if fg[y - 1 : y + 2, x - 1 : x + 2].sum() >= 6:
                    fg2[y, x] = True
        fg = fg2
    a[fg] = 255
    a[~fg] = 0
    return a


def trim(im: Image.Image, th: int = 8) -> Image.Image:
    a = np.array(im)
    ys, xs = np.where(a[:, :, 3] > th)
    if len(xs) == 0:
        return im
    return im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def hem_center(im: Image.Image, th: int = 16) -> tuple[int, int]:
    a = np.array(im)
    ys, xs = np.where(a[:, :, 3] > th)
    y1, y0 = int(ys.max()), int(ys.min())
    x0, x1 = int(xs.min()), int(xs.max())
    mid = y1 - 70
    cols = np.any(a[max(0, mid - 12) : mid + 13, :, 3] > th, axis=0)
    cx = np.where(cols)[0]
    return (int(cx[0] + cx[-1]) // 2, y1)


def place_cell(im: Image.Image, hem: tuple[int, int]) -> Image.Image:
    canvas = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    hx, hy = hem
    x = FOOT[0] - hx
    y = FOOT[1] - hy
    canvas.alpha_composite(im, (x, y))
    return canvas


def crop_union(frames: list[Image.Image], pad: int = 24) -> tuple[int, int, int, int]:
    boxes = []
    for im in frames:
        a = np.array(im)
        ys, xs = np.where(a[:, :, 3] > 16)
        boxes.append((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    x0 = max(0, min(b[0] for b in boxes) - pad)
    y0 = max(0, min(b[1] for b in boxes) - pad)
    x1 = max(b[2] for b in boxes) + pad
    y1 = max(b[3] for b in boxes) + pad
    return x0, y0, x1, y1


def alpha_stats(im: Image.Image, label: str) -> dict:
    a = np.array(im)[:, :, 3]
    fg = a > 200
    semi = (a > 0) & (a < 200)
    return {
        "label": label,
        "semi_px": int(semi.sum()),
        "fg_px": int(fg.sum()),
        "transparent_px": int((a == 0).sum()),
    }


def main() -> None:
    SHOW.mkdir(parents=True, exist_ok=True)
    peak_src = SHOW / "hyanga_attack_b_peak_v6.png"
    loop_src = SHOW / "hyanga_attack_b_peak_loop_v6.png"
    if not peak_src.exists():
        raise FileNotFoundError(peak_src)

    peak_rgba = trim(remove_studio_bg(Image.open(peak_src)))
    loop_rgba = trim(remove_studio_bg(Image.open(loop_src))) if loop_src.exists() else peak_rgba

    peak_rgba.save(SHOW / "hyanga_attack_b_peak_v6_alpha.png")
    loop_rgba.save(SHOW / "hyanga_attack_b_peak_loop_v6_alpha.png")

    pk = place_cell(peak_rgba, hem_center(peak_rgba))
    lp = place_cell(loop_rgba, hem_center(loop_rgba))
    pk.save(SHOW / "attack_b_00_peak_cell1216.png")
    lp.save(SHOW / "attack_b_01_loop_cell1216.png")

    sheet = Image.new("RGBA", (CELL * 4, CELL), (0, 0, 0, 0))
    for i, fr in enumerate([pk, lp, pk, lp]):
        sheet.paste(fr, (i * CELL, 0))
    sheet.save(SHOW / "attack_b_sheet_v6_loop.png")

    box = crop_union([pk, lp], pad=28)
    g0, g1 = pk.crop(box), lp.crop(box)

    def checker(im: Image.Image) -> Image.Image:
        """Dark checkerboard to expose alpha halos."""
        w, h = im.size
        bg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(bg)
        s = 16
        for y in range(0, h, s):
            for x in range(0, w, s):
                c = (40, 40, 48, 255) if ((x // s + y // s) % 2 == 0) else (24, 24, 28, 255)
                d.rectangle([x, y, x + s - 1, y + s - 1], fill=c)
        bg.alpha_composite(im)
        return bg

    checker(g0).save(SHOW / "hyanga_attack_b_peak_alpha_check.png")
    checker(g1).save(SHOW / "hyanga_attack_b_loop_alpha_check.png")

    cmp = Image.new("RGBA", (g0.size[0] * 2 + 20, g0.size[1] + 40), (24, 24, 28, 255))
    cmp.alpha_composite(g0, (10, 36))
    cmp.alpha_composite(g1, (g0.size[0] + 20, 36))
    d = ImageDraw.Draw(cmp)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    d.text((12, 8), "peak alpha", fill=(255, 220, 120), font=font)
    d.text((g0.size[0] + 22, 8), "loop alpha", fill=(255, 220, 120), font=font)
    cmp.save(SHOW / "hyanga_attack_b_peak_vs_loop_alpha.png")

    # White BG preview (easier to spot fringe vs checker)
    white_cmp = Image.new("RGBA", (g0.size[0] * 2 + 20, g0.size[1] + 40), (245, 248, 247, 255))
    white_cmp.alpha_composite(g0, (10, 36))
    white_cmp.alpha_composite(g1, (g0.size[0] + 20, 36))
    white_cmp.save(SHOW / "hyanga_attack_b_peak_vs_loop_white.png")

    def gif_frame(im: Image.Image) -> Image.Image:
        bg = Image.new("RGBA", im.size, (245, 248, 247, 255))
        bg.alpha_composite(im)
        # No dither — keeps white robe clean
        return bg.convert("RGB").convert("P", palette=Image.ADAPTIVE, colors=256, dither=Image.Dither.NONE)

    gif_path = SHOW / "hyanga_attack_b_v6_loop.gif"
    frames = [gif_frame(g0), gif_frame(g1)]
    frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=160, loop=0, disposal=2)

    meta = {
        "art_version": "attack_b_v6_alpha_harden_2026-09-10",
        "cell": CELL,
        "pivot": "bottom-center",
        "pad_bottom": PAD_BOTTOM,
        "playback": "attack_b_peak_peak_loop",
        "frames": [
            {"index": 0, "role": "peak", "file": "attack_b_00_peak_cell1216.png", "duration_ms": 160},
            {"index": 1, "role": "peak_loop", "file": "attack_b_01_loop_cell1216.png", "duration_ms": 160},
            {"index": 2, "role": "peak", "file": "attack_b_00_peak_cell1216.png", "duration_ms": 160},
            {"index": 3, "role": "peak_loop", "file": "attack_b_01_loop_cell1216.png", "duration_ms": 160},
        ],
        "alpha": {
            "peak": alpha_stats(peak_rgba, "peak"),
            "loop": alpha_stats(loop_rgba, "loop"),
        },
    }
    (SHOW / "attack_b_v6_loop.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(json.dumps(meta["alpha"], indent=2))
    print("wrote", SHOW)


if __name__ == "__main__":
    main()
