import json
import struct
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "mods" / "lucky_slots" / "models" / "slot_machine.glb"
OUT = ROOT / "docs" / "lucky_slots" / "prototype" / "slot_machine_preview.png"
VIEWS = (("Front-right 3/4", (1.0, 0.5, 1.0)), ("Right side", (1.0, 0.0, 0.0)))
WIDTH, HEIGHT = 800, 900
SAMPLES = 2
FIT = 0.86
UP = np.array([0.0, 1.0, 0.0])
LIGHT = np.array([0.45, 0.6, 0.66])
AMBIENT, DIFFUSE = 0.45, 0.55
BACKGROUND = 0.93
COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}
CODE = {5123: "H", 5126: "f"}


def load(path):
    data = path.read_bytes()
    json_size = struct.unpack_from("<I", data, 12)[0]
    start = 20 + json_size
    bin_size = struct.unpack_from("<I", data, start)[0]
    return json.loads(data[20:start]), data[start + 8:start + 8 + bin_size]


def read(doc, blob, index):
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    width = COMPONENTS[accessor["type"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    flat = struct.unpack_from(f"<{accessor['count'] * width}{CODE[accessor['componentType']]}", blob, start)
    return np.array(flat).reshape(accessor["count"], width)


def triangles(doc, blob):
    tris, colors, lit = [], [], []
    for prim in doc["meshes"][0]["primitives"]:
        material = doc["materials"][prim["material"]]
        positions = read(doc, blob, prim["attributes"]["POSITION"])
        corners = positions[read(doc, blob, prim["indices"]).astype(int).ravel()].reshape(-1, 3, 3)
        tris.append(corners)
        colors.append(np.tile(material["pbrMetallicRoughness"]["baseColorFactor"][:3], (len(corners), 1)))
        lit.append(np.full(len(corners), "emissiveFactor" in material))
    return np.concatenate(tris), np.concatenate(colors), np.concatenate(lit)


def render(model, to_eye):
    tris, colors, lit = model
    to_eye = np.array(to_eye, dtype=float)
    forward = -to_eye / np.linalg.norm(to_eye)
    right = np.cross(forward, UP)
    up = np.cross(right, forward)
    local = tris - tris.reshape(-1, 3).mean(axis=0)
    face = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    face /= np.linalg.norm(face, axis=1)[:, None]
    shade = np.where(lit, 1.0, AMBIENT + DIFFUSE * np.clip(face @ LIGHT, 0, 1))
    visible = (face @ to_eye) > 0
    width, height = WIDTH * SAMPLES, HEIGHT * SAMPLES
    x, y, z = local @ right, local @ up, local @ forward
    scale = FIT * min(width / np.ptp(x), height / np.ptp(y))
    px = (x - (x.max() + x.min()) / 2) * scale + width / 2
    py = (y - (y.max() + y.min()) / 2) * scale + height / 2
    image = np.full((height, width, 3), BACKGROUND)
    depth = np.full((height, width), np.inf)
    for i in np.flatnonzero(visible):
        (xa, ya, za), (xb, yb, zb), (xc, yc, zc) = np.stack([px[i], py[i], z[i]], axis=1)
        x0, x1 = max(0, int(min(xa, xb, xc))), min(width, int(max(xa, xb, xc)) + 1)
        y0, y1 = max(0, int(min(ya, yb, yc))), min(height, int(max(ya, yb, yc)) + 1)
        if x0 == x1 or y0 == y1:
            continue
        xs, ys = np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5
        wa = (xc - xb) * (ys - yb)[:, None] - (yc - yb) * (xs - xb)[None, :]
        wb = (xa - xc) * (ys - yc)[:, None] - (ya - yc) * (xs - xc)[None, :]
        wc = (xb - xa) * (ys - ya)[:, None] - (yb - ya) * (xs - xa)[None, :]
        total = wa + wb + wc
        hit = (wa * total >= 0) & (wb * total >= 0) & (wc * total >= 0)
        znew = (wa * za + wb * zb + wc * zc) / total
        near, pixels = depth[y0:y1, x0:x1], image[y0:y1, x0:x1]
        hit &= znew < near
        near[hit] = znew[hit]
        pixels[hit] = colors[i] * shade[i]
    return image.reshape(HEIGHT, SAMPLES, WIDTH, SAMPLES, 3).mean(axis=(1, 3))[::-1]


def main():
    model = triangles(*load(MODEL))
    fig, axes = plt.subplots(1, len(VIEWS), figsize=(16, 9))
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1, wspace=0)
    for ax, (title, to_eye) in zip(axes, VIEWS):
        ax.imshow(render(model, to_eye))
        ax.axis("off")
        ax.text(0.5, 0.98, title, transform=ax.transAxes, ha="center", va="top")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=100)
    print(f"PREVIEW_OK {OUT}")


if __name__ == "__main__":
    main()
