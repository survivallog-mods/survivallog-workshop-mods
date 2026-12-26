import json, struct, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
data = open(sys.argv[1], "rb").read()
magic, version, length = struct.unpack_from("<4sII", data, 0)
jlen, jtype = struct.unpack_from("<II", data, 12)
g = json.loads(data[20:20 + jlen])
bin_off = 20 + jlen + 8
blen, btype = struct.unpack_from("<II", data, 20 + jlen)
print("magic %s ver %d total %d | json %d bytes | bin %d bytes" % (magic, version, length, jlen, blen))
print("asset:", g.get("asset"))
print("extensionsUsed:", g.get("extensionsUsed"), "| extensionsRequired:", g.get("extensionsRequired"))
for k in ("scenes", "nodes", "meshes", "materials", "textures", "images", "samplers", "accessors", "bufferViews", "buffers", "animations", "skins", "cameras"):
    print("  %-12s %d" % (k, len(g.get(k, []))))
print("scene root nodes:", g["scenes"][g.get("scene", 0)]["nodes"])
CT = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def acc(i):
    return g["accessors"][i]


def bbox(ai):
    a = acc(ai)
    return a.get("min"), a.get("max")


print("--- nodes ---")
for i, n in enumerate(g["nodes"]):
    extra = []
    if "mesh" in n: extra.append("mesh=%d" % n["mesh"])
    if "children" in n: extra.append("children=%s" % n["children"])
    for k in ("translation", "rotation", "scale", "matrix"):
        if k in n: extra.append("%s=%s" % (k, [round(x, 4) for x in n[k]]))
    print("  %2d %-34s %s" % (i, n.get("name", "?")[:34], " ".join(extra)))
tri_total = vert_total = prim_total = 0
print("--- meshes / primitives ---")
for mi, m in enumerate(g["meshes"]):
    for pi, p in enumerate(m["primitives"]):
        ia = p["indices"]
        n = acc(ia)["count"] // 3 if ia is not None else acc(p["attributes"]["POSITION"])["count"] // 3
        v = acc(p["attributes"]["POSITION"])["count"]
        tri_total += n; vert_total += v; prim_total += 1
        print("  mesh %d prim %d: mat=%s tris=%d verts=%d attrs=%s mode=%s" % (mi, pi, p.get("material"), n, v, sorted(p["attributes"].keys()), p.get("mode", 4)))
print("TOTAL tris %d verts %d primitives %d" % (tri_total, vert_total, prim_total))
print("--- materials ---")
for i, m in enumerate(g["materials"]):
    pbr = m.get("pbrMetallicRoughness", {})
    parts = []
    for k in ("baseColorTexture", "metallicRoughnessTexture", "normalTexture", "occlusionTexture", "emissiveTexture"):
        if k in pbr or k in m:
            t = (pbr.get(k) or m.get(k))["index"]
            parts.append("%s=tex%d" % (k, t))
    if "baseColorFactor" in pbr: parts.append("baseColorFactor=%s" % [round(x, 3) for x in pbr["baseColorFactor"]])
    if "emissiveFactor" in m: parts.append("emissive=%s" % [round(x, 3) for x in m["emissiveFactor"]])
    print("  %d %-28s alphaMode=%s ds=%s %s" % (i, m.get("name", "?")[:28], m.get("alphaMode", "OPAQUE"), m.get("doubleSided"), " ".join(parts)))
print("--- textures / images ---")
for i, im in enumerate(g["images"]):
    bv = im.get("bufferView")
    size = g["bufferViews"][bv]["byteLength"] if bv is not None else None
    head = data[bin_off + g["bufferViews"][bv].get("byteOffset", 0):][:12] if bv is not None else b""
    print("  img %d name=%s mime=%s bytes=%s uri=%s head=%s" % (i, im.get("name"), im.get("mimeType"), size, im.get("uri"), head.hex()))
print("--- samplers ---", [(s.get("wrapS"), s.get("wrapT"), s.get("magFilter"), s.get("minFilter")) for s in g.get("samplers", [])])
print("--- buffers ---", [(b.get("byteLength"), b.get("uri")) for b in g["buffers"]])
if g.get("animations"):
    for a in g["animations"]:
        print("anim:", a.get("name"), "channels", len(a["channels"]))
mn = [1e9] * 3; mx = [-1e9] * 3
for m in g["meshes"]:
    for p in m["primitives"]:
        a = acc(p["attributes"]["POSITION"])
        for k in range(3):
            mn[k] = min(mn[k], a["min"][k]); mx[k] = max(mx[k], a["max"][k])
print("mesh-space bbox min", [round(x, 4) for x in mn], "max", [round(x, 4) for x in mx], "size", [round(mx[k] - mn[k], 4) for k in range(3)])
