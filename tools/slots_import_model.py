"""把下载的 GLB 转成游戏能用的家具模型：烘平节点变换、原点移到底面中心、等比缩放、贴图压到 1024。

用法：python -I tools/slots_import_model.py <输入.glb> <输出.glb> [--scale 0.9] [--yaw 0] [--light x y z]
"""
import argparse
import io
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

COMPONENT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
TEXTURE_LIMIT = 1024
MODIFIED = "Rescaled, re-centred on the floor and reduced to a 1024 texture for Survival Log."
GENERATOR = "survivallog-workshop-mods tools/slots_import_model.py"


def read_glb(path):
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data)
    if magic != b"glTF" or version != 2 or length != len(data):
        raise SystemExit(f"{path.name} 不是完整的 GLB")
    size, _ = struct.unpack_from("<I4s", data, 12)
    start = 20 + size
    bin_length, _ = struct.unpack_from("<I4s", data, start)
    return json.loads(data[20:start]), data[start + 8:start + 8 + bin_length]


def accessor(doc, blob, index):
    entry = doc["accessors"][index]
    view = doc["bufferViews"][entry["bufferView"]]
    dtype = np.dtype(COMPONENT[entry["componentType"]])
    width = WIDTH[entry["type"]]
    start = view.get("byteOffset", 0) + entry.get("byteOffset", 0)
    stride = view.get("byteStride") or dtype.itemsize * width
    if stride == dtype.itemsize * width:
        return np.frombuffer(blob, dtype, entry["count"] * width, start).reshape(entry["count"], width)
    rows = np.frombuffer(blob, np.uint8, stride * entry["count"], start).reshape(entry["count"], stride)
    return rows[:, :dtype.itemsize * width].copy().view(dtype).reshape(entry["count"], width)


def node_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=float).reshape(4, 4).T
    matrix = np.eye(4)
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    matrix[:3, :3] = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]) @ np.diag(node.get("scale", [1, 1, 1]))
    matrix[:3, 3] = node.get("translation", [0, 0, 0])
    return matrix


def primitive(doc, blob):
    found = []

    def walk(index, parent):
        node = doc["nodes"][index]
        world = parent @ node_matrix(node)
        if "mesh" in node:
            found.append((world, doc["meshes"][node["mesh"]]["primitives"]))
        for child in node.get("children", []):
            walk(child, world)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(root, np.eye(4))
    if len(found) != 1 or len(found[0][1]) != 1:
        raise SystemExit(f"模型有 {len(found)} 个网格节点、{sum(len(p) for _, p in found)} 个图元，这个脚本只处理单个图元的模型")
    world, (prim,) = found[0]
    attrs = prim["attributes"]
    positions = accessor(doc, blob, attrs["POSITION"]).astype(float)
    return {
        "material": prim.get("material"),
        "positions": (np.c_[positions, np.ones(len(positions))] @ world.T)[:, :3],
        "normals": accessor(doc, blob, attrs["NORMAL"]).astype(float) @ np.linalg.inv(world[:3, :3]),
        "uvs": accessor(doc, blob, attrs["TEXCOORD_0"]),
        "indices": accessor(doc, blob, prim["indices"]).ravel().astype(np.int64),
    }


def place(model, scale, yaw):
    turn = math.radians(yaw)
    spin = np.array([[math.cos(turn), 0, math.sin(turn)], [0, 1, 0], [-math.sin(turn), 0, math.cos(turn)]])
    positions = (model["positions"] @ spin.T) * scale
    normals = model["normals"] @ spin.T
    low, high = positions.min(axis=0), positions.max(axis=0)
    positions += np.array([-(low[0] + high[0]) / 2, -low[1], -(low[2] + high[2]) / 2])
    model["positions"] = positions.astype(np.float32)
    model["normals"] = (normals / np.linalg.norm(normals, axis=1)[:, None]).astype(np.float32)


def texture(doc, blob, material):
    base = material["pbrMetallicRoughness"]["baseColorTexture"]
    image = doc["images"][doc["textures"][base["index"]]["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    picture = Image.open(io.BytesIO(blob[start:start + view["byteLength"]]))
    ratio = min(1, TEXTURE_LIMIT / max(picture.size))
    if ratio < 1:
        picture = picture.resize((round(picture.width * ratio), round(picture.height * ratio)), Image.LANCZOS)
    buffer = io.BytesIO()
    if material.get("alphaMode", "OPAQUE") == "OPAQUE":
        picture.convert("RGB").save(buffer, "JPEG", quality=92, subsampling=0, optimize=True)
        return buffer.getvalue(), "image/jpeg"
    picture.convert("RGBA").save(buffer, "PNG", optimize=True)
    return buffer.getvalue(), "image/png"


def build(path, source, model, packed, mime, light):
    material = source["materials"][model["material"]]
    picture = source["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
    positions = np.ascontiguousarray(model["positions"])
    normals = np.ascontiguousarray(model["normals"])
    uvs = np.ascontiguousarray(model["uvs"], dtype=np.float32)
    index_type = 5123 if len(positions) < 65536 else 5125
    indices = np.ascontiguousarray(model["indices"], dtype="<u2" if index_type == 5123 else "<u4")
    arrays = [positions, normals, uvs, indices]
    types = [("VEC3", 5126), ("VEC3", 5126), ("VEC2", 5126), ("SCALAR", index_type)]
    nodes = [{"name": "slot_machine", "children": [1]}, {"name": "mesh", "mesh": 0}]
    if light:
        nodes[0]["children"].append(2)
        nodes.append({"name": "LightPoint", "translation": light})
    doc = {
        "asset": {"version": "2.0", "generator": GENERATOR, "extras": {**source["asset"].get("extras", {}), "modified": MODIFIED}},
        "scene": 0,
        "scenes": [{"name": "Scene", "nodes": [0]}],
        "nodes": nodes,
        "meshes": [{"name": "slot_machine", "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "mode": 4, "material": 0}]}],
        "materials": [material],
        "textures": [{"sampler": 0, "source": 0}],
        "samplers": [source.get("samplers", [{}])[picture.get("sampler", 0)]],
        "images": [{"bufferView": 4, "mimeType": mime}],
    }
    doc["accessors"] = [
        {"bufferView": i, "byteOffset": 0, "count": len(array), "type": kind, "componentType": code}
        for i, (array, (kind, code)) in enumerate(zip(arrays, types))
    ]
    doc["accessors"][0].update(min=positions.min(axis=0).tolist(), max=positions.max(axis=0).tolist())
    write_glb(path, doc, [(array.tobytes(), 34962) for array in arrays[:3]] + [(indices.tobytes(), 34963), (packed, None)])


def write_glb(path, doc, parts):
    blob, views = bytearray(), []
    for part, target in parts:
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(part)} | ({"target": target} if target else {}))
        blob += part + b"\0" * (-len(part) % 4)
    doc["bufferViews"], doc["buffers"] = views, [{"byteLength": len(blob)}]
    body = json.dumps(doc, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 4)
    total = 12 + 8 + len(body) + 8 + len(blob)
    path.write_bytes(b"".join([
        b"glTF", struct.pack("<II", 2, total), struct.pack("<I4s", len(body), b"JSON"), body,
        struct.pack("<I4s", len(blob), b"BIN\x00"), bytes(blob),
    ]))


def main():
    parser = argparse.ArgumentParser(description="把下载的 GLB 转成游戏能用的家具模型")
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--yaw", type=float, default=0)
    parser.add_argument("--light", type=float, nargs=3)
    options = parser.parse_args()
    doc, blob = read_glb(options.source)
    model = primitive(doc, blob)
    packed, mime = texture(doc, blob, doc["materials"][model["material"]])
    place(model, options.scale, options.yaw)
    options.out.parent.mkdir(parents=True, exist_ok=True)
    build(options.out, doc, model, packed, mime, options.light)
    low, high = model["positions"].min(axis=0), model["positions"].max(axis=0)
    print(f"IMPORT_OK 三角形 {len(model['indices']) // 3} 顶点 {len(model['positions'])} 贴图 {mime} {len(packed)} 字节")
    print("尺寸 宽 %.3f 高 %.3f 深 %.3f 米" % tuple(high - low))
    print(f"文件 {options.out.stat().st_size} 字节")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
