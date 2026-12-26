import json
import math
import struct
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "mods" / "lucky_slots" / "models" / "slot_machine.glb"
FLOAT = 5126
UINT16 = 5123
CREAM, RED, DARK, LAMP = 0, 1, 2, 3
MATERIALS = [
    {"name": "cream", "pbrMetallicRoughness": {"baseColorFactor": [0.95, 0.87, 0.64, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.6}},
    {"name": "deep_red", "pbrMetallicRoughness": {"baseColorFactor": [0.52, 0.09, 0.09, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.5}},
    {"name": "dark", "pbrMetallicRoughness": {"baseColorFactor": [0.09, 0.08, 0.07, 1.0], "metallicFactor": 0.4, "roughnessFactor": 0.35}},
    {"name": "lamp", "pbrMetallicRoughness": {"baseColorFactor": [1.0, 0.82, 0.40, 1.0], "metallicFactor": 0.3, "roughnessFactor": 0.3},
     "emissiveFactor": [0.85, 0.62, 0.18]},
]
BOX_FACES = (
    ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
    ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)),
    ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)),
    ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
    ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)),
    ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
)
QUAD_UV = ((0, 0), (1, 0), (1, 1), (0, 1))
WINDOWS = [(LAMP, (x - 0.09, 0.78, 0.36), (x + 0.09, 1.14, 0.375)) for x in (-0.24, 0.0, 0.24)]
BOXES = [
    (RED, (-0.45, 0.0, -0.35), (0.45, 0.1, 0.35)),
    (CREAM, (-0.42, 0.1, -0.33), (0.42, 1.25, 0.33)),
    (DARK, (-0.38, 0.72, 0.33), (0.38, 1.2, 0.36)),
    *WINDOWS,
    (RED, (-0.42, 0.55, 0.33), (0.42, 0.72, 0.48)),
    (LAMP, (-0.1, 0.3, 0.33), (0.1, 0.42, 0.37)),
    (RED, (-0.42, 1.25, -0.3), (0.42, 1.58, 0.3)),
    (LAMP, (-0.36, 1.3, 0.3), (0.36, 1.53, 0.315)),
    (RED, (-0.38, 1.58, -0.26), (0.38, 1.66, 0.26)),
    (DARK, (0.42, 0.7, -0.05), (0.47, 0.8, 0.05)),
    (DARK, (0.455, 0.8, -0.015), (0.485, 1.05, 0.015)),
]
BALL = (RED, (0.47, 1.08, 0.0), 0.06)
SEGMENTS = 8
RINGS = 4
LIGHT_POINT = [0.0, 1.45, 0.1]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def unit(v):
    size = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    return v[0] / size, v[1] / size, v[2] / size


def box(lo, hi):
    quads = []
    for face in BOX_FACES:
        quads.append([(tuple(hi[i] if bit else lo[i] for i, bit in enumerate(corner)), uv) for corner, uv in zip(face, QUAD_UV)])
    return quads


def ball(center, radius):
    def point(i, j):
        theta, phi = math.pi * min(i, RINGS - i) / RINGS, 2 * math.pi * (j % SEGMENTS) / SEGMENTS
        ring, height = radius * math.sin(theta), math.cos(theta)
        if i * 2 > RINGS:
            height = -height
        return (center[0] + ring * math.cos(phi), center[1] + radius * height, center[2] + ring * math.sin(phi))

    rows = [[(point(i, j), (j / SEGMENTS, i / RINGS)) for j in range(SEGMENTS + 1)] for i in range(RINGS + 1)]
    tris = []
    for j in range(SEGMENTS):
        tris.append((rows[0][j], rows[1][j + 1], rows[1][j]))
        for i in range(1, RINGS - 1):
            a, b, c, d = rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]
            tris += [(a, b, c), (a, c, d)]
        tris.append((rows[RINGS - 1][j], rows[RINGS - 1][j + 1], rows[RINGS][j]))
    return tris


def build():
    groups = [[] for _ in MATERIALS]
    for material, lo, hi in BOXES:
        groups[material] += box(lo, hi)
    material, center, radius = BALL
    groups[material] += ball(center, radius)
    return groups


def pack(values, code):
    return struct.pack(f"<{len(values)}{code}", *values)


def store(blob, views, data):
    blob += b"\0" * (-len(blob) % 4)
    views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
    blob += data
    return len(views) - 1


def primitive(polys, material, blob, views, accessors):
    positions, normals, uvs, indices = [], [], [], []
    for corners in polys:
        a, b, c = (corner[0] for corner in corners[:3])
        normal = unit(cross(sub(b, a), sub(c, a)))
        base = len(positions) // 3
        for corner, uv in corners:
            positions += list(corner)
            normals += list(normal)
            uvs += list(uv)
        indices += [base, base + 1, base + 2] + ([base, base + 2, base + 3] if len(corners) == 4 else [])
    count = len(positions) // 3
    data = pack(positions, "f")
    stored = struct.unpack(f"<{len(positions)}f", data)
    accessors += [
        {"bufferView": store(blob, views, data), "componentType": FLOAT, "count": count, "type": "VEC3",
         "min": [min(stored[i::3]) for i in range(3)], "max": [max(stored[i::3]) for i in range(3)]},
        {"bufferView": store(blob, views, pack(normals, "f")), "componentType": FLOAT, "count": count, "type": "VEC3"},
        {"bufferView": store(blob, views, pack(uvs, "f")), "componentType": FLOAT, "count": count, "type": "VEC2"},
        {"bufferView": store(blob, views, pack(indices, "H")), "componentType": UINT16, "count": len(indices), "type": "SCALAR"},
    ]
    return {"attributes": {"POSITION": len(accessors) - 4, "NORMAL": len(accessors) - 3, "TEXCOORD_0": len(accessors) - 2},
            "indices": len(accessors) - 1, "mode": 4, "material": material}


def glb(doc, blob):
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(blob)
    return (struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(text), b"JSON") + text
            + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def main():
    polys = build()
    blob, views, accessors = bytearray(), [], []
    prims = [primitive(polys[m], m, blob, views, accessors) for m in range(len(MATERIALS))]
    blob += b"\0" * (-len(blob) % 4)
    doc = {
        "asset": {"version": "2.0"},
        "scene": 0,
        "scenes": [{"nodes": [0, 1]}],
        "nodes": [{"name": "slot_machine", "mesh": 0}, {"name": "LightPoint", "translation": LIGHT_POINT}],
        "materials": MATERIALS,
        "meshes": [{"primitives": prims}],
        "buffers": [{"byteLength": len(blob)}],
        "bufferViews": views,
        "accessors": accessors,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(glb(doc, blob))
    tris = sum(2 if len(poly) == 4 else 1 for group in polys for poly in group)
    verts = sum(len(poly) for group in polys for poly in group)
    print(f"MODEL_OK {tris} {verts}")


if __name__ == "__main__":
    main()
