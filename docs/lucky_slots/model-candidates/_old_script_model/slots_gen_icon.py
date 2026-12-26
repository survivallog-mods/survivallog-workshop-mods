import math
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "mods" / "lucky_slots" / "icons" / "slot_machine.png"
SIZE = 256
SAMPLES = 4
SIDE = SIZE * SAMPLES
SCALE = 128.0
ORIGIN = (124.0, 236.0)


def rgb(r, g, b):
    return round(255 * r), round(255 * g), round(255 * b), 255


RED, CREAM, DARK, GOLD = rgb(0.52, 0.09, 0.09), rgb(0.95, 0.87, 0.64), rgb(0.09, 0.08, 0.07), rgb(1.0, 0.82, 0.40)
WINDOWS = [(GOLD, x - 0.09, 0.78, x + 0.09, 1.14) for x in (-0.24, 0.0, 0.24)]
SHAPES = [
    (RED, -0.45, 0.0, 0.45, 0.1),
    (CREAM, -0.42, 0.1, 0.42, 1.25),
    (RED, -0.42, 1.25, 0.42, 1.58),
    (RED, -0.38, 1.58, 0.38, 1.66),
    (DARK, -0.38, 0.72, 0.38, 1.2),
    (RED, -0.42, 0.55, 0.42, 0.72),
    (GOLD, -0.1, 0.3, 0.1, 0.42),
    (GOLD, -0.36, 1.3, 0.36, 1.53),
    (DARK, 0.42, 0.7, 0.47, 0.8),
    (DARK, 0.455, 0.8, 0.485, 1.05),
    *WINDOWS,
]
BALL = (RED, 0.47, 1.08, 0.06)


def pixel(x, y):
    return (ORIGIN[0] + SCALE * x) * SAMPLES, (ORIGIN[1] - SCALE * y) * SAMPLES


def span(canvas, color, row, left, right):
    canvas[(row * SIDE + left) * 4:(row * SIDE + right) * 4] = bytes(color) * (right - left)


def rect(canvas, color, x0, y0, x1, y1):
    left, bottom = pixel(x0, y0)
    right, top = pixel(x1, y1)
    for row in range(round(top), round(bottom)):
        span(canvas, color, row, round(left), round(right))


def disc(canvas, color, x, y, radius):
    cx, cy = pixel(x, y)
    radius *= SCALE * SAMPLES
    for row in range(round(cy - radius), round(cy + radius)):
        half = math.sqrt(radius * radius - (row + 0.5 - cy) ** 2)
        span(canvas, color, row, round(cx - half), round(cx + half))


def shrink(canvas):
    rows = [canvas[y * SIDE * 4:(y + 1) * SIDE * 4] for y in range(SIDE)]
    out = bytearray()
    for y in range(SIZE):
        for x in range(SIZE):
            block = b"".join(row[x * SAMPLES * 4:(x + 1) * SAMPLES * 4] for row in rows[y * SAMPLES:(y + 1) * SAMPLES])
            sums = [sum(block[c::4]) for c in range(4)]
            out += bytes(value * 255 // sums[3] for value in sums[:3]) if sums[3] else b"\0\0\0"
            out.append(sums[3] // (SAMPLES * SAMPLES))
    return bytes(out)


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def png(pixels):
    rows = b"".join(b"\0" + pixels[y * SIZE * 4:(y + 1) * SIZE * 4] for y in range(SIZE))
    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def main():
    canvas = bytearray(SIDE * SIDE * 4)
    for color, x0, y0, x1, y1 in SHAPES:
        rect(canvas, color, x0, y0, x1, y1)
    disc(canvas, *BALL)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(png(shrink(canvas)))
    print("ICON_OK")


if __name__ == "__main__":
    main()
