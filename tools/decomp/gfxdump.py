#!/usr/bin/env python3
"""Render ROM banks as 2bpp tile sheets (PNG) to find and catalogue graphics.

  gfxdump.py [BANK ...]        # default: every bank; writes docs/gfx/bank_XX.png (16 tiles per row, 4-shade grey)
Requires Pillow.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from PIL import Image  # noqa: E402

SHADES = (255, 170, 85, 0)


def render(data: bytes, cols: int = 16) -> Image.Image:
    n = len(data) // 16
    rows = (n + cols - 1) // cols
    im = Image.new("L", (cols * 8, rows * 8), 255)
    px = im.load()
    for t in range(n):
        tx, ty = (t % cols) * 8, (t // cols) * 8
        for y in range(8):
            lo, hi = data[t * 16 + y * 2], data[t * 16 + y * 2 + 1]
            for x in range(8):
                bit = 7 - x
                px[tx + x, ty + y] = SHADES[((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)]
    return im


def main() -> int:
    rom = common.baserom().read_bytes()
    banks = [int(x, 16) for x in sys.argv[1:]] or range(len(rom) // 0x4000)
    out = common.DOCS / "gfx"
    out.mkdir(parents=True, exist_ok=True)
    for b in banks:
        render(rom[b * 0x4000:(b + 1) * 0x4000]).save(out / f"bank_{b:02X}.png")
    print(f"gfxdump: {len(list(banks))} bank(s) -> docs/gfx/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
