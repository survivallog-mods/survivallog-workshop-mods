import math
import struct
import sys
from pathlib import Path

from glb_reader import COMPONENT, WIDTH, apply, cross, dot, image_size, load, primitives, read, read_primitive, sub, triangles

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MOD = ROOT / "mods" / "lucky_slots"
MODEL = MOD / "models" / "slot_machine.glb"
ICON = MOD / "icons" / "slot_machine.png"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
FORBIDDEN = ("extensionsRequired", "skins", "animations", "cameras")
REQUIRED = {"POSITION", "NORMAL", "TEXCOORD_0"}
AXES = "xyz"
BOUNDS = ((-0.6, 0.6), (-0.02, 2.0), (-0.6, 0.6))
JSON_LIMIT, SOURCE_EDGE = 1024 * 1024, 2048
ICON_EDGE, ICON_BYTES = 256, 512 * 1024
EPSILON, ORIGIN = 1e-6, 1e-3
LIMITS = {"三角形": 15000, "顶点": 45000, "节点": 64, "图元": 16, "材质": 4, "嵌入图片": 8, "accessor": 1024, "bufferView": 1024, "mesh": 64, "texture": 64, "scene": 16}
INTEGER = (
    ("accessors", ("count", "componentType", "bufferView", "byteOffset")),
    ("bufferViews", ("buffer", "byteOffset", "byteLength", "target")),
    ("buffers", ("byteLength",)),
    ("images", ("bufferView",)),
    ("scenes", ("nodes",)),
)


def check_document(fail, model):
    doc, blob, size = model
    version = doc.get("asset", {}).get("version")
    if version != "2.0":
        fail(f"asset.version 是 {version!r}，不是 2.0")
    if size > JSON_LIMIT:
        fail(f"JSON 部分有 {size} 字节，超过 1 MB")
    for key in FORBIDDEN:
        if key in doc:
            fail(f"GLB 里不该有 {key}")
    for kind in ("buffers", "images"):
        for i, entry in enumerate(doc.get(kind, [])):
            if "uri" in entry:
                fail(f"{kind}[{i}] 带了 uri，数据应该嵌在文件里")
    for i, material in enumerate(doc.get("materials", [])):
        if material.get("alphaMode", "OPAQUE") == "BLEND":
            fail(f"材质 {i} 用了半透明（BLEND）")
        if any(not 0 <= value <= 1 for value in material.get("emissiveFactor", [0, 0, 0])):
            fail(f"材质 {i} 的 emissiveFactor 超出 0…1")
    for name, fields in INTEGER:
        for i, entry in enumerate(doc.get(name, [])):
            for field in fields:
                if field not in entry:
                    continue
                values = entry[field] if isinstance(entry[field], list) else [entry[field]]
                if any(type(value) is not int for value in values):
                    fail(f"{name}[{i}].{field} 是 {entry[field]!r}，应该是整数")
    for i, image in enumerate(doc.get("images", [])):
        view = doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        size = image_size(image.get("mimeType"), blob[start:start + view["byteLength"]])
        if size is None:
            fail(f"嵌入图片 {i} 的内容和它声明的 mimeType 对不上，或者不是 PNG / JPEG")
        elif max(size) > SOURCE_EDGE:
            fail(f"嵌入图片 {i} 是 {size[0]}×{size[1]}，源图边长超过 {SOURCE_EDGE}")


def check_data(fail, model, found):
    doc, blob, _ = model
    for i, accessor in enumerate(doc.get("accessors", [])):
        view = doc["bufferViews"][accessor["bufferView"]]
        size = struct.calcsize(COMPONENT[accessor["componentType"]]) * WIDTH[accessor["type"]]
        stride = view.get("byteStride") or size
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        limit = min(view.get("byteOffset", 0) + view["byteLength"], len(blob))
        if accessor["count"] and start + stride * (accessor["count"] - 1) + size > limit:
            fail(f"accessor {i} 的数据超出了它所在的 bufferView")
    for i, view in enumerate(doc.get("bufferViews", [])):
        if view.get("byteOffset", 0) + view["byteLength"] > len(blob):
            fail(f"bufferView {i} 超出了 BIN 块")
    for buffer in doc.get("buffers", []):
        if buffer.get("byteLength", 0) > len(blob):
            fail(f"buffer 声明 {buffer.get('byteLength')} 字节，BIN 块只有 {len(blob)} 字节")
    for _, prim in found:
        count = doc["accessors"][prim["attributes"]["POSITION"]]["count"]
        if any(index >= count for index in read(model, prim["indices"])):
            fail(f"材质 {prim.get('material')} 的图元有索引超出顶点数")


def check_structure(fail, model, found):
    doc = model[0]
    counts = {
        "三角形": sum(len(read(model, prim["indices"])) // 3 for _, prim in found if "indices" in prim),
        "顶点": sum(doc["accessors"][prim["attributes"]["POSITION"]]["count"] for _, prim in found),
        "节点": len(doc.get("nodes", [])),
        "图元": len(found),
        "材质": len(doc.get("materials", [])),
        "嵌入图片": len(doc.get("images", [])),
        "accessor": len(doc.get("accessors", [])),
        "bufferView": len(doc.get("bufferViews", [])),
        "mesh": len(doc.get("meshes", [])),
        "texture": len(doc.get("textures", [])),
        "scene": len(doc.get("scenes", [])),
    }
    for name, count in counts.items():
        if count > LIMITS[name]:
            fail(f"{name}有 {count} 个，超过 {LIMITS[name]}")
    usable = True
    for _, prim in found:
        if prim.get("mode", 4) != 4:
            fail(f"材质 {prim.get('material')} 的图元 mode 是 {prim.get('mode')!r}，只收三角形（4）")
        if not REQUIRED <= set(prim.get("attributes", {})):
            fail(f"材质 {prim.get('material')} 的图元缺少 {sorted(REQUIRED - set(prim.get('attributes', {})))} 属性")
            usable = False
        if "indices" not in prim:
            fail(f"材质 {prim.get('material')} 的图元没有索引")
            usable = False
    return usable


def check_bounds(fail, prims):
    points = [point for prim in prims for point in prim["positions"]]
    if not points:
        fail("模型没有顶点")
        return
    for axis, (low, high) in enumerate(BOUNDS):
        values = [point[axis] for point in points]
        if not all(math.isfinite(value) for value in values):
            fail(f"{AXES[axis]} 坐标里有不是有限数的值")
            continue
        if min(values) < low - EPSILON or max(values) > high + EPSILON:
            fail(f"{AXES[axis]} 的范围是 {min(values):.4f}…{max(values):.4f}，应该在 {low}…{high} 里")
        origin = min(values) if axis == 1 else (min(values) + max(values)) / 2
        if abs(origin) > ORIGIN:
            fail(f"原点不在底面中心：{AXES[axis]} 方向偏离 {origin:.4f} 米")


def check_winding(fail, prims):
    for prim in prims:
        positions, normals = prim["positions"], prim["normals"]
        opposite = sum(
            dot(cross(sub(positions[b], positions[a]), sub(positions[c], positions[a])), normals[k]) <= 0
            for a, b, c in triangles(prim) for k in (a, b, c)
        )
        if opposite:
            fail(f"材质 {prim['material']} 的图元有 {opposite} 处顶点法线和三角形绕向相反")


def find(parent, x):
    while parent[x] != x:
        x = parent[x]
    return x


def check_parts(fail, prims):
    for prim in prims:
        positions = prim["positions"]
        ids = {}
        corners = [ids.setdefault(tuple(round(value, 5) for value in point), len(ids)) for point in positions]
        parent = list(range(len(ids)))
        for a, b, c in triangles(prim):
            parent[find(parent, corners[a])] = find(parent, corners[b])
            parent[find(parent, corners[b])] = find(parent, corners[c])
        volume = {}
        for i, j, k in triangles(prim):
            root = find(parent, corners[i])
            volume[root] = volume.get(root, 0.0) + dot(positions[i], cross(positions[j], positions[k])) / 6
        inward = sum(value <= 0 for value in volume.values())
        if inward:
            fail(f"材质 {prim['material']} 的图元有 {inward} 个连通部件的面朝里")


def check_nodes(fail, doc):
    nodes = doc.get("nodes", [])
    lights = [node for node in nodes if node.get("name") == "LightPoint"]
    if len(lights) != 1:
        fail(f"叫 LightPoint 的节点有 {len(lights)} 个，应该是 1 个")
    for node in lights:
        point = node.get("translation", [0, 0, 0])
        if any(field in node for field in ("mesh", "matrix", "rotation", "scale")):
            fail("LightPoint 应该是只带 translation 的空节点")
        for axis, (low, high) in enumerate(BOUNDS):
            if not low - EPSILON <= point[axis] <= high + EPSILON:
                fail(f"LightPoint 的 {AXES[axis]} 是 {point[axis]}，超出了槽位范围 {low}…{high}")
    for node in (node for node in nodes if node.get("name") != "LightPoint"):
        if any(field in node for field in ("matrix", "translation", "rotation", "scale")):
            fail(f"节点 {node.get('name')!r} 带了变换，应该烘进顶点数据里")


def png_has_chunk(data, target):
    offset = 8
    while offset + 12 <= len(data):
        length = struct.unpack_from(">I", data, offset)[0]
        kind = data[offset + 4:offset + 8]
        if offset + 12 + length > len(data):
            return False
        if kind == target:
            return True
        if kind == b"IEND":
            return False
        offset += 12 + length
    return False


def check_icon(fail):
    if not ICON.is_file():
        fail("slot_machine.png 不存在")
        return
    data = ICON.read_bytes()
    if not data.startswith(PNG_SIGNATURE):
        fail("slot_machine.png 没有 PNG 签名")
    if len(data) < 33 or data[12:16] != b"IHDR":
        fail("slot_machine.png 开头不是 IHDR 块")
        return
    width, height, _, colors = struct.unpack_from(">IIBB", data, 16)
    if max(width, height) != ICON_EDGE:
        fail(f"图标是 {width}×{height}，边长应该是 {ICON_EDGE}")
    has_alpha = colors == 6 or (colors == 3 and png_has_chunk(data, b"tRNS"))
    if not has_alpha:
        fail(f"图标的颜色类型是 {colors}，且不带透明通道（需要 RGBA 或带 tRNS 的索引色 PNG）")
    if len(data) > ICON_BYTES:
        fail(f"图标有 {len(data)} 字节，超过 512 KB")


def main():
    problems = []
    model = load(MODEL, problems.append)
    check_icon(problems.append)
    if model is not None:
        check_document(problems.append, model)
        found = primitives(problems.append, model[0])
        check_data(problems.append, model, found)
        check_nodes(problems.append, model[0])
        if check_structure(problems.append, model, found):
            prims = [read_primitive(model, item) for item in found]
            check_bounds(problems.append, prims)
            check_winding(problems.append, prims)
            check_parts(problems.append, prims)
    if problems:
        print("\n".join(problems))
        print(f"MODEL_FAIL {len(problems)}")
        return 1
    print("MODEL_OK")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
