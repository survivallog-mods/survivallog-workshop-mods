import json, struct, sys, io
import numpy as np

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
data = open(sys.argv[1], "rb").read()
jlen = struct.unpack_from("<I", data, 12)[0]
g = json.loads(data[20:20 + jlen])
bin_off = 20 + jlen + 8
blob = data[bin_off:]
CT = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def acc_arr(i):
    a = g["accessors"][i]
    bv = g["bufferViews"][a["bufferView"]]
    dt = np.dtype("<" + CT[a["componentType"]])
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    n = a["count"]
    stride = bv.get("byteStride") or dt.itemsize * NC[a["type"]]
    if stride == dt.itemsize * NC[a["type"]]:
        arr = np.frombuffer(blob, dtype=dt, count=n * NC[a["type"]], offset=off)
    else:
        idx = np.arange(n) * stride + np.arange(NC[a["type"]])
        arr = np.frombuffer(blob, dtype=dt, count=bv["byteLength"] // dt.itemsize, offset=bv.get("byteOffset", 0)).reshape(-1)[: idx.max() + 1][idx] if False else None
        raw = np.frombuffer(blob, dtype=np.uint8, count=stride * n, offset=off).reshape(n, stride)
        arr = raw[:, : dt.itemsize * NC[a["type"]]].copy().view(dt).reshape(-1)
    return arr.reshape(n, NC[a["type"]]) if NC[a["type"]] > 1 else arr


def node_matrix(n):
    if "matrix" in n:
        return np.array(n["matrix"], dtype=float).reshape(4, 4).T
    M = np.eye(4)
    t = n.get("translation", [0, 0, 0]); r = n.get("rotation", [0, 0, 0, 1]); s = n.get("scale", [1, 1, 1])
    x, y, z, w = r
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R @ np.diag(s); M[:3, 3] = t
    return M


def world_boxes():
    out = []
    def walk(i, P):
        n = g["nodes"][i]
        W = P @ node_matrix(n)
        if "mesh" in n:
            for p in g["meshes"][n["mesh"]]["primitives"]:
                pos = acc_arr(p["attributes"]["POSITION"]).astype(float)
                hp = np.c_[pos, np.ones(len(pos))] @ W.T
                out.append((i, hp[:, :3].min(0), hp[:, :3].max(0)))
        for c in n.get("children", []):
            walk(c, W)
    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    return out


for i, mn, mx in world_boxes():
    print("node %d world bbox: x %.4f..%.4f  y %.4f..%.4f  z %.4f..%.4f | size %.3f x %.3f x %.3f (W x H x D)" % (i, mn[0], mx[0], mn[1], mx[1], mn[2], mx[2], mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]))
# 贴图尺寸
im = g["images"][0]
bv = g["bufferViews"][im["bufferView"]]
raw = blob[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + 33]
w, h = struct.unpack(">II", raw[16:24])
print("image: %dx%d %s bitdepth=%d colortype=%d bytes=%d" % (w, h, im.get("mimeType"), raw[24], raw[25], bv["byteLength"]))
# 法线和绕向是否一致、按位置焊接后是否封闭
p = g["meshes"][0]["primitives"][0]
pos = acc_arr(p["attributes"]["POSITION"]).astype(float); nrm = acc_arr(p["attributes"]["NORMAL"]).astype(float); idx = acc_arr(p["indices"]).astype(int).reshape(-1, 3)
a, b, c = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
fn = np.cross(b - a, c - a)
ln = np.linalg.norm(fn, axis=1); ok = ln > 1e-12
fn[ok] /= ln[ok][:, None]
dots = np.einsum("ij,ij->i", fn, nrm[idx[:, 0]])
print("faces %d | degenerate %d | face-normal vs vertex-normal dot: min %.3f mean %.3f | dot<0: %d" % (len(idx), (~ok).sum(), dots[ok].min(), dots[ok].mean(), (dots[ok] < 0).sum()))
vol = np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0
print("signed volume (mesh space): %.5f" % vol)
uniq, inv = np.unique(np.round(pos, 5), axis=0, return_inverse=True)
tri = inv[idx]
e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
key = np.sort(e, axis=1)[:, 0] * len(uniq) + np.sort(e, axis=1)[:, 1]
vals, counts = np.unique(key, return_counts=True)
directed = e[:, 0] * len(uniq) + e[:, 1]
bad_dir = sum(1 for k, v in zip(vals, counts) if v == 2 and (np.count_nonzero(directed == k) != 1))
print("welded verts %d | edges %d | edge count histogram %s | edges with 2 uses but same direction %d" % (len(uniq), len(vals), dict(zip(*np.unique(counts, return_counts=True))), bad_dir))
