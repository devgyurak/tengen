#!/usr/bin/env python3
"""Draws the icon of the app: a black stone on the centre of the board, which is called tengen.

    python3 scripts/release/icon.py <file.icns>
"""

import math
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

WOOD, LINE, STONE = (222, 184, 120), (92, 66, 34), (28, 28, 30)


def covered(distance):
    """How much of a pixel is inside a shape whose edge is that far away, in pixels. Negative is inside."""
    return min(1.0, max(0.0, 0.5 - distance))


def mix(below, above, share):
    return tuple(b + (a - b) * share for b, a in zip(below, above))


def pixel(x, y, size):
    """Red, green, blue and opacity. Lengths are in parts of the whole icon, in the proportions of macOS."""
    u, v = (x + 0.5) / size - 0.5, (y + 0.5) / size - 0.5
    half, corner = 0.402, 0.18
    dx, dy = abs(u) - (half - corner), abs(v) - (half - corner)
    edge = math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - corner
    inside = covered(edge * size)
    if not inside:
        return 0, 0, 0, 0
    color = mix(WOOD, (255, 255, 255), max(0.0, -v) * 0.25)
    width = max(0.0055, 0.5 / size)
    for at in (-0.27, 0.0, 0.27):
        color = mix(color, LINE, max(covered((abs(u - at) - width) * size), covered((abs(v - at) - width) * size)))
    radius = 0.2
    shadow = math.hypot(u, v - 0.018) - radius
    color = mix(color, (60, 40, 15), 0.45 * min(1.0, max(0.0, -shadow / 0.03 + 0.6)))
    shine = max(0.0, 1 - math.hypot(u + 0.07, v + 0.08) / 0.17)
    color = mix(color, mix(STONE, (150, 150, 158), shine * shine * 0.75), covered((math.hypot(u, v) - radius) * size))
    return *(round(c) for c in color), round(255 * inside)


def png(size):
    rows = b"".join(b"\0" + bytes(c for x in range(size) for c in pixel(x, y, size)) for y in range(size))

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def write(target):
    with tempfile.TemporaryDirectory() as folder:
        icons = Path(folder, "tengen.iconset")
        icons.mkdir()
        drawn = {size: png(size) for size in (16, 32, 64, 128, 256, 512, 1024)}
        for size in (16, 32, 128, 256, 512):
            (icons / f"icon_{size}x{size}.png").write_bytes(drawn[size])
            (icons / f"icon_{size}x{size}@2x.png").write_bytes(drawn[2 * size])
        subprocess.run(["/usr/bin/iconutil", "-c", "icns", "-o", str(target), str(icons)], check=True)


if __name__ == "__main__":
    write(sys.argv[1])
