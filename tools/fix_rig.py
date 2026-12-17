import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_glb

ARMS = {1: ("LeftArm", "LeftForeArm", "LeftHand"), -1: ("RightArm", "RightForeArm", "RightHand")}
LEGS = (("LeftUpLeg", "LeftLeg", "LeftFoot"), ("RightUpLeg", "RightLeg", "RightFoot"))


def activate(arm, mode):
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    if bpy.context.object.mode != mode:
        bpy.ops.object.mode_set(mode=mode)


def normalize(objects):
    arm = next(o for o in objects if o.type == "ARMATURE")
    activate(arm, "POSE")
    bake(objects)
    for ob in objects:
        if ob.type == "MESH":
            ob.select_set(True)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.context.view_layer.update()


def vertices(mesh):
    co = np.empty(len(mesh.data.vertices) * 3)
    mesh.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def axis_distance(points, a, b):
    ab = b - a
    t = np.clip(((points - a) @ ab) / (ab @ ab), 0.0, 1.0)
    near = a + t[:, None] * ab
    return np.linalg.norm((points - near)[:, :2], axis=1)


def weld(objects):
    for ob in objects:
        if ob.type != "MESH":
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        before = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(ob.data)
        bm.free()
        print(f"welded {ob.name}: {before} -> {len(ob.data.vertices)} vertices")


def smooth(objects):
    for ob in objects:
        if ob.type != "MESH":
            continue
        activate(ob, "OBJECT")
        if ob.data.has_custom_normals:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        for edge in bm.edges:
            edge.smooth = len(edge.link_faces) == 2 and edge.calc_face_angle(0.0) < math.radians(60)
        bm.to_mesh(ob.data)
        bm.free()


def soften_skirt(objects, leg_factor=0.3):
    arm = next(o for o in objects if o.type == "ARMATURE")
    mesh = next(o for o in objects if o.type == "MESH")
    bones = arm.data.bones
    groups = mesh.vertex_groups
    legs = {groups[name].index for name in ("LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase")}
    hips = groups["Hips"]
    v = vertices(mesh)
    near = np.minimum(*[axis_distance(v, np.array(bones[name].head_local), np.array(bones[name].tail_local)) for name in ("LeftUpLeg", "RightUpLeg")])
    hip_z = bones["Hips"].head_local.z
    radius = np.percentile(near[(v[:, 2] > hip_z - 0.5) & (v[:, 2] < hip_z - 0.22)], 70) * 1.25
    skirt = (v[:, 2] > hip_z - 0.12) & (v[:, 2] < bones["Spine1"].head_local.z) & (near > radius + 0.01)
    changed = 0
    for vert in mesh.data.vertices:
        if not skirt[vert.index] or not any(g.group in legs for g in vert.groups):
            continue
        leg_mass = sum(g.weight for g in vert.groups if g.group in legs)
        for g in vert.groups:
            if g.group in legs:
                groups[g.group].add([vert.index], g.weight * leg_factor, "REPLACE")
        hips.add([vert.index], leg_mass * (1 - leg_factor) + next((g.weight for g in vert.groups if g.group == hips.index), 0.0), "REPLACE")
        changed += 1
    print(f"soften_skirt: leg radius {radius:.3f} m, {changed} skirt vertices")


def turn(arm, name, pivot, axis, angle):
    bone = arm.pose.bones[name]
    bone.matrix = (Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-pivot)) @ bone.matrix
    bpy.context.view_layer.update()


def straighten(arm):
    activate(arm, "POSE")
    bones = arm.pose.bones
    hips = bones["Hips"].head.copy()
    d = bones["Head"].head - hips
    turn(arm, "Spine", hips, "X", math.atan2(d.y, d.z))
    for upper, lower, foot in LEGS:
        total = 0.0
        for parent, child in ((upper, lower), (lower, foot)):
            d = bones[child].head - bones[parent].head
            total += math.atan2(-d.y, -d.z)
            turn(arm, parent, bones[parent].head.copy(), "X", math.atan2(-d.y, -d.z))
        turn(arm, foot, bones[foot].head.copy(), "X", -total)
    activate(arm, "OBJECT")


def bake(objects):
    arm = next(o for o in objects if o.type == "ARMATURE")
    mesh = next(o for o in objects if o.type == "MESH")
    bpy.context.view_layer.update()
    co = np.empty(len(mesh.data.vertices) * 3)
    mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices.foreach_get("co", co)
    mesh.data.vertices.foreach_set("co", co)
    mesh.data.update()
    activate(arm, "POSE")
    bpy.ops.pose.armature_apply(selected=False)
    activate(arm, "OBJECT")


def raise_arms(arm, objects):
    activate(arm, "POSE")
    for side, names in ARMS.items():
        for name in names:
            bone = arm.pose.bones[name]
            d = bone.tail - bone.head
            turn(arm, name, bone.head.copy(), "Y", math.atan2(d.z * side, abs(d.x)))
            d = bone.tail - bone.head
            turn(arm, name, bone.head.copy(), "Z", math.copysign(math.atan2(-d.y, abs(d.x)), d.x))
    bake(objects)


def take_material(mesh, path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    added = [ob for ob in bpy.data.objects if ob not in before]
    source = next(ob for ob in added if ob.type == "MESH")
    mesh.data.materials.clear()
    for mat in source.data.materials:
        mesh.data.materials.append(mat)
    for ob in added:
        bpy.data.objects.remove(ob, do_unlink=True)


def render(objects, folder):
    scene = bpy.context.scene
    v = vertices(next(ob for ob in objects if ob.type == "MESH"))
    low, high = v.min(0), v.max(0)
    center = Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, (low[2] + high[2]) / 2))
    camera = bpy.data.objects.new("PreviewCamera", bpy.data.cameras.new("PreviewCamera"))
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = (high[2] - low[2]) * 1.25
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "TEXTURE"
    scene.render.resolution_x, scene.render.resolution_y = 900, 1100
    views = {"front": (Vector((0, -6, 0)), 0), "side": (Vector((6, 0, 0)), math.pi / 2), "back": (Vector((0, 6, 0)), math.pi)}
    for name, (offset, yaw) in views.items():
        camera.location = center + offset
        camera.rotation_euler = (math.pi / 2, 0, yaw)
        scene.render.filepath = os.path.join(folder, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(camera, do_unlink=True)


def main():
    opts = export_glb.parse()
    objects = export_glb.import_model(opts["in"])
    export_glb.describe(objects)
    weld(objects)
    normalize(objects)
    smooth(objects)
    soften_skirt(objects)
    arm = next(o for o in objects if o.type == "ARMATURE")
    mesh = next(o for o in objects if o.type == "MESH")
    straighten(arm)
    raise_arms(arm, objects)
    if "material-from" in opts:
        take_material(mesh, opts["material-from"])
    kept = export_glb.clean(objects, int(opts.get("max-tex", 1024)))
    if "preview" in opts:
        render(kept, opts["preview"])
    export_glb.export(kept, opts["out"])


if __name__ == "__main__":
    main()
