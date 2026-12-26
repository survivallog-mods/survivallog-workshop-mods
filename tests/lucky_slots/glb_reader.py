import json
import struct

COMPONENT = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
IDENTITY = [[float(i == j) for j in range(4)] for i in range(4)]


def load(path, fail):
    if not path.is_file():
        fail(f"{path.name} 不存在")
        return None
    data = path.read_bytes()
    if len(data) < 20:
        fail(f"{path.name} 只有 {len(data)} 字节，放不下文件头")
        return None
    magic, version, length = struct.unpack_from("<4sII", data)
    if magic != b"glTF":
        fail(f"魔数是 {magic!r}，不是 glTF")
    if version != 2:
        fail(f"版本是 {version}，不是 2")
    if length != len(data):
        fail(f"文件头记录的长度是 {length}，文件实际是 {len(data)} 字节")
    if magic != b"glTF" or version != 2 or length != len(data):
        return None
    chunks = []
    offset = 12
    while offset + 8 <= len(data):
        size, kind = struct.unpack_from("<I4s", data, offset)
        chunks.append((kind, data[offset + 8:offset + 8 + size]))
        offset += 8 + size
    docs = [body for kind, body in chunks if kind == b"JSON"]
    bins = [body for kind, body in chunks if kind == b"BIN\x00"]
    if len(docs) != 1 or len(bins) > 1 or chunks[0][0] != b"JSON":
        fail(f"JSON 块有 {len(docs)} 个、BIN 块有 {len(bins)} 个，JSON 块应该恰好 1 个且排在最前，BIN 块最多 1 个")
        return None
    try:
        return json.loads(docs[0]), bins[0] if bins else b"", len(docs[0])
    except ValueError:
        fail("JSON 块不是合法 JSON")
        return None


def read(model, index):
    doc, blob, _ = model
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    width = WIDTH[accessor["type"]]
    code = COMPONENT[accessor["componentType"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride") or struct.calcsize(code) * width
    values = [struct.unpack_from(f"<{width}{code}", blob, start + i * stride) for i in range(accessor["count"])]
    return values if width > 1 else [value[0] for value in values]


def multiply(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def local_matrix(node):
    if "matrix" in node:
        flat = node["matrix"]
        return [[flat[column * 4 + row] for column in range(4)] for row in range(4)]
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    matrix = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
        [0, 0, 0, 1],
    ]
    for column, scale in enumerate(node.get("scale", [1, 1, 1])):
        for row in range(3):
            matrix[row][column] *= scale
    for row, value in enumerate(node.get("translation", [0, 0, 0])):
        matrix[row][3] = value
    return matrix


def apply(matrix, point):
    x, y, z = point
    return tuple(row[0] * x + row[1] * y + row[2] * z + row[3] for row in matrix[:3])


def primitives(fail, doc):
    found, seen = [], set()

    def walk(index, parent):
        if index in seen:
            fail("节点层级里有环或者一个节点有两个父节点")
            return
        seen.add(index)
        node = doc["nodes"][index]
        world = multiply(parent, local_matrix(node))
        if "mesh" in node:
            found.extend((world, prim) for prim in doc["meshes"][node["mesh"]]["primitives"])
        for child in node.get("children", []):
            walk(child, world)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(root, IDENTITY)
    return found


def read_primitive(model, found):
    world, prim = found
    attrs = prim["attributes"]
    return {
        "material": prim.get("material"),
        "positions": [apply(world, point) for point in read(model, attrs["POSITION"])],
        "normals": [apply(world, normal) for normal in read(model, attrs["NORMAL"])],
        "indices": read(model, prim["indices"]),
    }


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def triangles(prim):
    return zip(prim["indices"][::3], prim["indices"][1::3], prim["indices"][2::3])


def image_size(kind, data):
    if kind == "image/png":
        return struct.unpack_from(">II", data, 16) if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR" else None
    if not data.startswith(b"\xff\xd8\xff"):
        return None
    offset = 2
    while offset + 9 <= len(data) and data[offset] == 0xFF:
        marker, length = data[offset + 1], struct.unpack_from(">H", data, offset + 2)[0]
        if marker in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
            height, width = struct.unpack_from(">HH", data, offset + 5)
            return width, height
        offset += 2 + length
    return None
