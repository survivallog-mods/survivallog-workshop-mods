import json
import math
import re
import struct
import sys

import numpy as np

COMP = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
TYPE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}
REQUIRED = ["Hips", "Spine", "Head", "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm",
            "RightLowerArm", "RightHand", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
            "RightUpperLeg", "RightLowerLeg", "RightFoot"]
PRESET_NAMES = {
    "Unity": "Hips Spine Head LeftUpperArm LeftLowerArm LeftHand RightUpperArm RightLowerArm RightHand LeftUpperLeg LeftLowerLeg LeftFoot RightUpperLeg RightLowerLeg RightFoot",
    "Mixamo": "Hips Spine Head LeftArm LeftForeArm LeftHand RightArm RightForeArm RightHand LeftUpLeg LeftLeg LeftFoot RightUpLeg RightLeg RightFoot",
    "VRoid": "J_Bip_C_Hips J_Bip_C_Spine J_Bip_C_Head J_Bip_L_UpperArm J_Bip_L_LowerArm J_Bip_L_Hand J_Bip_R_UpperArm J_Bip_R_LowerArm J_Bip_R_Hand J_Bip_L_UpperLeg J_Bip_L_LowerLeg J_Bip_L_Foot J_Bip_R_UpperLeg J_Bip_R_LowerLeg J_Bip_R_Foot",
    "UE": "pelvis spine_01 head upperarm_l lowerarm_l hand_l upperarm_r lowerarm_r hand_r thigh_l calf_l foot_l thigh_r calf_r foot_r",
    "Blender": "hips spine head upper_arm.L forearm.L hand.L upper_arm.R forearm.R hand.R thigh.L shin.L foot.L thigh.R shin.R foot.R",
    "Rigify": "DEF-spine DEF-spine.001 DEF-spine.006 DEF-upper_arm.L DEF-forearm.L DEF-hand.L DEF-upper_arm.R DEF-forearm.R DEF-hand.R DEF-thigh.L DEF-shin.L DEF-foot.L DEF-thigh.R DEF-shin.R DEF-foot.R",
}
PRESETS = {k: dict(zip(REQUIRED, v.split())) for k, v in PRESET_NAMES.items()}
ALIASES = dict(zip(
    "upperarm.L lower_arm.L lowerarm.L upper_leg.L upperleg.L lower_leg.L lowerleg.L "
    "upperarm.R lower_arm.R lowerarm.R upper_leg.R upperleg.R lower_leg.R lowerleg.R".split(),
    ["LeftUpperArm", "LeftLowerArm", "LeftLowerArm", "LeftUpperLeg", "LeftUpperLeg", "LeftLowerLeg", "LeftLowerLeg"] * 2))
RATIO = {"workingboy": (1.64, 2.21), "neighborgirl": (1.49, 2.01),
         "warehousemanager": (1.65, 2.22), "veteran": (1.64, 2.20)}


def load(path):
    data = open(path, "rb").read()
    magic, version, length = struct.unpack_from("<4sII", data)
    json_len = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20:20 + json_len])
    start = 20 + json_len
    return data, gltf, data[start + 8:length] if start < length else b""


def accessor(gltf, blob, idx):
    acc = gltf["accessors"][idx]
    dtype = np.dtype("<" + COMP[acc["componentType"]])
    width = TYPE[acc["type"]]
    if "bufferView" not in acc:
        return np.zeros((acc["count"], width))
    view = gltf["bufferViews"][acc["bufferView"]]
    stride = view.get("byteStride") or dtype.itemsize * width
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    flat = np.frombuffer(blob, dtype, stride * acc["count"] // dtype.itemsize, start)
    return flat.reshape(acc["count"], -1)[:, :width]


def image_size(buf):
    if buf[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", buf[16:24])
    pos = 2
    while pos + 9 < len(buf):
        marker = buf[pos + 1]
        if buf[pos] == 0xFF and marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            height, width = struct.unpack(">HH", buf[pos + 5:pos + 9])
            return width, height
        pos += 2 + struct.unpack(">H", buf[pos + 2:pos + 4])[0] if buf[pos] == 0xFF and marker not in (0xD8, 0x01) and not 0xD0 <= marker <= 0xD7 else 1
    return 0, 0


def node_globals(gltf):
    nodes = gltf.get("nodes", [])
    parent = {child: i for i, node in enumerate(nodes) for child in node.get("children", [])}
    cache = {}

    def local(i):
        node = nodes[i]
        if "matrix" in node:
            return np.array(node["matrix"], dtype=float).reshape(4, 4).T
        x, y, z, w = node.get("rotation", [0, 0, 0, 1])
        rot = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        out = np.eye(4)
        out[:3, :3] = rot @ np.diag(node.get("scale", [1, 1, 1]))
        out[:3, 3] = node.get("translation", [0, 0, 0])
        return out

    def glob(i):
        if i not in cache:
            cache[i] = glob(parent[i]) @ local(i) if i in parent else local(i)
        return cache[i]

    return {i: glob(i) for i in range(len(nodes))}


def normalize(name):
    return re.sub(r"^mixamorig\d*[:_]", "", name.lower())


def match_bones(joints):
    names = [normalize(node.get("name", "")) for node in joints]
    best = (None, {})
    for preset, table in PRESETS.items():
        lookup = {normalize(v): k for k, v in table.items()}
        if preset == "Blender":
            lookup.update({normalize(k): v for k, v in ALIASES.items()})
        found = {}
        for key, unity in lookup.items():
            hits = [i for i, name in enumerate(names) if name == key]
            if len(hits) == 1 and unity not in found and hits[0] not in found.values():
                found[unity] = hits[0]
        if len(found) > len(best[1]):
            best = (preset, found)
    return best


def angle(a, b):
    return math.degrees(math.acos(float(np.clip(np.dot(a, b), -1.0, 1.0))))


def pose_checks(p):
    rows = []
    down, up = np.array([0.0, -1.0, 0.0]), np.array([0.0, 1.0, 0.0])
    for side in ("Left", "Right"):
        arm = p[side + "LowerArm"] - p[side + "UpperArm"]
        leg = p[side + "LowerLeg"] - p[side + "UpperLeg"]
        flat = arm * [1, 0, 1]
        out = (p[side + "UpperArm"] - p[("Right" if side == "Left" else "Left") + "UpperArm"]) * [1, 0, 1]
        rows.append((f"{side} 手臂高低", angle(arm / np.linalg.norm(arm), flat / np.linalg.norm(flat)), 15))
        rows.append((f"{side} 手臂前后", angle(flat / np.linalg.norm(flat), out / np.linalg.norm(out)), 30))
        rows.append((f"{side} 腿", angle(leg / np.linalg.norm(leg), down), 15))
    torso = p["Head"] - p["Hips"]
    rows.append(("躯干", angle(torso / np.linalg.norm(torso), up), 20))
    return rows


def report(path, target):
    rows = []

    def add(level, label, detail):
        rows.append((level, label, detail))

    data, gltf, blob = load(path)
    nodes = gltf.get("nodes", [])
    used = [node for node in nodes if "mesh" in node]
    prims = [prim for node in used for prim in gltf["meshes"][node["mesh"]]["primitives"]]
    count = lambda idx: gltf["accessors"][idx]["count"]
    tris = sum(count(p["indices"]) // 3 if "indices" in p else count(p["attributes"]["POSITION"]) // 3 for p in prims)
    verts = sum(count(p["attributes"]["POSITION"]) for p in prims)
    skins = gltf.get("skins", [])
    joints = [j for skin in skins for j in skin["joints"]]
    images = gltf.get("images", [])
    sizes = [image_size(blob[gltf["bufferViews"][im["bufferView"]]["byteOffset"]:]) if "bufferView" in im else (0, 0) for im in images]

    add("FAIL" if len(data) > 16 * 1024 * 1024 else "PASS", "文件大小", f"{len(data) / 1048576:.2f} MB（上限 16 MB）")
    add("FAIL" if tris > 30000 else "PASS", "三角面", f"{tris}（上限 30000）")
    add("FAIL" if verts > 90000 else "PASS", "顶点", f"{verts}（上限 90000）")
    add("FAIL" if len(nodes) > 256 else "PASS", "节点", f"{len(nodes)}（上限 256）")
    add("FAIL" if len(prims) > 16 else "PASS", "网格图元", f"{len(prims)}（上限 16）")
    add("FAIL" if len(gltf.get("materials", [])) > 8 else "PASS", "材质", f"{len(gltf.get('materials', []))}（上限 8）")
    add("FAIL" if len(images) > 16 or max(sizes, default=(0, 0)) > (2048, 2048) else "PASS", "嵌入图片",
        f"{len(images)} 张，最大边 {max(sizes, default=(0, 0))[0]}x{max(sizes, default=(0, 0))[1]}（16 张、边长 2048）")
    big = max(sizes, default=(0, 0))[0] > 1024
    add("WARN" if big else "PASS", "贴图边长", "超过 1024，游戏会自动缩小" if big else "1024 以内")
    add("FAIL" if gltf.get("extensionsRequired") or any("uri" in im for im in images) or gltf.get("cameras") else "PASS", "扩展/外部文件/相机", "无" if not gltf.get("extensionsRequired") and not any("uri" in im for im in images) and not gltf.get("cameras") else "有，会被拒收")
    add("FAIL" if len(gltf.get("accessors", [])) > 4096 or len(gltf.get("bufferViews", [])) > 4096 else "PASS", "accessor/bufferView", f"{len(gltf.get('accessors', []))}/{len(gltf.get('bufferViews', []))}（各 4096）")
    add("FAIL" if not skins else "PASS", "蒙皮", f"{len(skins)} 个 skin（上限 16）")
    add("FAIL" if len(joints) > 128 else "PASS", "骨骼数", f"{len(joints)}（上限 128）")
    if gltf.get("animations") or any(p.get("targets") for p in prims):
        add("WARN", "动画/表情", "会被游戏去掉")

    bad = extra = 0
    for skin in skins:
        for node in used:
            if node.get("skin") != gltf["skins"].index(skin):
                continue
            for prim in gltf["meshes"][node["mesh"]]["primitives"]:
                attrs = prim["attributes"]
                extra += "JOINTS_1" in attrs
                if "JOINTS_0" not in attrs:
                    bad += 1
                    continue
                joints_idx = accessor(gltf, blob, attrs["JOINTS_0"]).astype(int)
                weights = accessor(gltf, blob, attrs["WEIGHTS_0"]).astype(float)
                bad += int(((weights <= 0).all(axis=1) | (weights < 0).any(axis=1) | (joints_idx >= len(skin["joints"])).any(axis=1)).sum())
    add("FAIL" if bad or extra else "PASS", "蒙皮权重", f"{bad} 个顶点有问题，{extra} 处 JOINTS_1" if bad or extra else "全部有效，每顶点最多 4 根骨骼")

    if not skins:
        return rows
    joint_names = [nodes[j].get("name", "") for j in dict.fromkeys(joints)]
    print("骨骼名:", ", ".join(joint_names))
    preset, mapping = match_bones([nodes[j] for j in dict.fromkeys(joints)])
    missing = [b for b in REQUIRED if b not in mapping]
    add("FAIL" if missing else "PASS", "必需骨骼", f"按 {preset} 认出 {len(mapping)} 根" + (f"，缺 {', '.join(missing)}" if missing else ""))
    if missing:
        return rows
    glob = node_globals(gltf)
    index = {j: i for i, j in enumerate(dict.fromkeys(joints))}
    p = {b: glob[list(index)[i]][:3, 3] for b, i in mapping.items()}
    for label, value, limit in pose_checks(p):
        add("FAIL" if value > limit else "PASS", f"T-pose {label}", f"{value:.1f}°（上限 {limit}°）")

    low = high = None
    for node in used:
        if "skin" not in node:
            continue
        acc = gltf["accessors"][gltf["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
        corners = np.array([[x, y, z, 1] for x in acc["min"][0:1] + acc["max"][0:1] for y in acc["min"][1:2] + acc["max"][1:2] for z in acc["min"][2:3] + acc["max"][2:3]])
        world = (glob[nodes.index(node)] @ corners.T).T[:, :3]
        low = world.min(axis=0) if low is None else np.minimum(low, world.min(axis=0))
        high = world.max(axis=0) if high is None else np.maximum(high, world.max(axis=0))
    ratio = (high[1] - low[1]) / (p["Hips"][1] - low[1])
    lo, hi = RATIO[target]
    add("FAIL" if not lo <= ratio <= hi else "PASS", f"全身高÷臀高（{target}）", f"{ratio:.2f}（允许 {lo}–{hi}）")
    return rows


def main():
    args = sys.argv[1:]
    target = args[1] if len(args) > 1 else "neighborgirl"
    rows = report(args[0], target)
    for level, label, detail in rows:
        print(f"{level}  {label}: {detail}")
    sys.exit(1 if any(level == "FAIL" for level, _, _ in rows) else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
