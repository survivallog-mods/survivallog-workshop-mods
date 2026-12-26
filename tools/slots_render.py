"""用便携版 Blender 无头渲染家具 GLB：sheet 出四个朝向的对照图，icon 出家具图标，hero 出带灯光的主图。

blender -b --python-exit-code 1 --python tools/slots_render.py -- <glb> <输出.png> <sheet|icon|hero> [边长，icon 默认 256、hero 默认 1800]
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

SHEET_VIEWS = (("+Z", 0), ("+X", -90), ("-Z", 180), ("-X", 90))
SHEET_SIZE, SHEET_GAP, SHEET_MARGIN, SHEET_LABEL = (480, 720), 1.35, 1.06, 0.16
ICON_SIZE, ICON_YAW, ICON_TILT, ICON_MARGIN = 256, 32, 16, 1.04


def bounds(objects):
    points = [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]
    return Vector(map(min, zip(*points))), Vector(map(max, zip(*points)))


def add_camera(scene, location, rotation, ortho):
    data = bpy.data.cameras.new("camera")
    data.type = "ORTHO"
    data.ortho_scale = ortho
    obj = bpy.data.objects.new("camera", data)
    scene.collection.objects.link(obj)
    obj.location, obj.rotation_euler = location, rotation
    scene.camera = obj


def add_label(scene, text, location, size):
    curve = bpy.data.curves.new(text, type="FONT")
    curve.body, curve.align_x, curve.size = text, "CENTER", size
    obj = bpy.data.objects.new(text, curve)
    scene.collection.objects.link(obj)
    obj.location, obj.rotation_euler = location, (math.radians(90), 0, 0)
    material = bpy.data.materials.new(text)
    material.diffuse_color = (0.05, 0.05, 0.05, 1)
    curve.materials.append(material)


def load_model(path, scene):
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    model = bpy.context.view_layer.objects.active
    low, high = bounds([model])
    model.data.transform(Matrix.Translation((-(low.x + high.x) / 2, -(low.y + high.y) / 2, -low.z)))
    for obj in [obj for obj in scene.objects if obj is not model]:
        bpy.data.objects.remove(obj, do_unlink=True)
    print("MATERIALS", [(slot.material.name, [tuple(node.image.size) for node in slot.material.node_tree.nodes if node.type == "TEX_IMAGE" and node.image]) for slot in model.material_slots if slot.material])
    return model


def light(scene, location, target, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.new("light", "AREA")
    data.energy, data.size, data.color = energy, size, color
    obj = bpy.data.objects.new("light", data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()


def hero(scene, model, out):
    setup(scene, (1800, 1800), True)
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.5, 0.55, 1)
    scene.world = world
    light(scene, (2.6, -3.2, 3.2), (0, 0, 0.9), 330, 3)
    light(scene, (-3.2, -2.2, 1.4), (0, 0, 0.9), 120, 4, (1, 0.93, 0.85))
    light(scene, (0.6, 3, 3), (0, 0, 1.2), 200, 2, (1, 0.9, 0.75))
    scene.view_settings.exposure = -0.1
    icon(scene, model, out)


def setup(scene, size, transparent):
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = transparent
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.82, 0.82, 0.82)
    scene.display.render_aa = "32"
    scene.view_settings.view_transform = "Standard"


def sheet(scene, model, out):
    low, high = bounds([model])
    size = high - low
    center = Vector((0, 0, size.z / 2))
    wide = max(size.x, size.y)
    step = wide * SHEET_GAP
    for (text, degrees), column in zip(SHEET_VIEWS, range(len(SHEET_VIEWS))):
        copy = model if column == 0 else model.copy()
        if column:
            scene.collection.objects.link(copy)
        spin = Euler((0, 0, math.radians(degrees))).to_matrix()
        target = Vector(((column - (len(SHEET_VIEWS) - 1) / 2) * step, 0, center.z))
        copy.rotation_mode = "XYZ"
        copy.rotation_euler = (0, 0, math.radians(degrees))
        copy.location = target - spin @ center
        add_label(scene, text, (target.x, -wide / 2 - 0.02, -size.z * SHEET_LABEL * 0.55), size.z * 0.06)
    width, height = SHEET_SIZE
    scene.render.resolution_x = width * len(SHEET_VIEWS)
    ortho = max((step * (len(SHEET_VIEWS) - 1) + wide) * SHEET_MARGIN, size.z * (1 + SHEET_LABEL) * SHEET_MARGIN * width / height)
    add_camera(scene, (0, -wide, (size.z * (1 - SHEET_LABEL)) / 2), (math.radians(90), 0, 0), ortho)
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)


def icon(scene, model, out):
    low, high = bounds([model])
    center = (low + high) / 2
    rotation = Euler((math.radians(90 - ICON_TILT), 0, math.radians(ICON_YAW)))
    matrix = rotation.to_matrix()
    corners = [matrix.transposed() @ (Vector((x, y, z)) - center) for x in (low.x, high.x) for y in (low.y, high.y) for z in (low.z, high.z)]
    mid_x = (max(c.x for c in corners) + min(c.x for c in corners)) / 2
    mid_y = (max(c.y for c in corners) + min(c.y for c in corners)) / 2
    target = center + matrix @ Vector((mid_x, mid_y, 0))
    ortho = max(max(c.x for c in corners) - min(c.x for c in corners), max(c.y for c in corners) - min(c.y for c in corners)) * ICON_MARGIN
    add_camera(scene, target + matrix @ Vector((0, 0, 10)), rotation, ortho)
    scene.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    if len(arguments) not in (3, 4) or arguments[2] not in ("sheet", "icon", "hero"):
        raise SystemExit("用法：<glb> <输出.png> <sheet|icon> [图标边长]")
    source, out, mode = arguments[:3]
    bpy.ops.wm.read_factory_settings()
    scene = bpy.context.scene
    for obj in list(scene.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    model = load_model(Path(source).resolve().as_posix(), scene)
    target = Path(out).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if mode == "sheet":
        setup(scene, SHEET_SIZE, False)
        sheet(scene, model, target.as_posix())
    elif arguments[2] == "hero":
        hero(scene, model, target.as_posix())
    else:
        edge = int(arguments[3]) if len(arguments) == 4 else ICON_SIZE
        setup(scene, (edge, edge), True)
        icon(scene, model, target.as_posix())
    print(f"RENDER_OK {target.as_posix()}")


main()
