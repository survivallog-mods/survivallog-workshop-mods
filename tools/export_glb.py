import sys

import bpy
from mathutils import Matrix


def parse():
    args = sys.argv[sys.argv.index("--") + 1:]
    return {args[i][2:]: args[i + 1] for i in range(0, len(args), 2)}


def import_model(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if path.lower().endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=path)
    else:
        bpy.ops.import_scene.fbx(filepath=path)
    return list(bpy.context.scene.objects)


def describe(objects):
    for ob in objects:
        extra = ""
        if ob.type == "MESH":
            extra = f"verts={len(ob.data.vertices)} uv={len(ob.data.uv_layers)} materials={[m.name if m else None for m in ob.data.materials]} parent={ob.parent.name if ob.parent else None}"
        elif ob.type == "ARMATURE":
            extra = f"bones={len(ob.data.bones)} posed={any(pb.matrix_basis != Matrix() for pb in ob.pose.bones)}"
        print(f"{ob.type:9} {ob.name:28} {extra}")
    for im in bpy.data.images:
        print(f"IMAGE     {im.name:28} {im.size[0]}x{im.size[1]} {im.file_format}")


def clean(objects, max_tex):
    kept = []
    for ob in objects:
        ob.animation_data_clear()
        if ob.type == "MESH":
            if ob.data.shape_keys:
                ob.data.shape_key_clear()
            if ob.parent is None or ob.parent.type != "ARMATURE":
                if ob.data.users > 1:
                    ob.data = ob.data.copy()
                ob.data.transform(ob.matrix_world)
                ob.parent = None
                ob.matrix_world = Matrix()
            kept.append(ob)
        elif ob.type == "ARMATURE":
            for bone in ob.pose.bones:
                bone.matrix_basis = Matrix()
            kept.append(ob)
    for ob in objects:
        if ob not in kept:
            bpy.data.objects.remove(ob, do_unlink=True)
    for im in bpy.data.images:
        if im.size[0] > max_tex or im.size[1] > max_tex:
            im.scale(max_tex * im.size[0] // max(im.size), max_tex * im.size[1] // max(im.size))
    return kept


def export(objects, path):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = next((o for o in objects if o.type == "ARMATURE"), None) or objects[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_animations=False, export_morph=False, export_skins=True,
                              export_all_influences=False, export_image_format="AUTO", export_texcoords=True,
                              export_normals=True, export_tangents=False, export_cameras=False, export_lights=False,
                              export_extras=False, export_draco_mesh_compression_enable=False)


def main():
    opts = parse()
    objects = import_model(opts["in"])
    describe(objects)
    export(clean(objects, int(opts.get("max-tex", 1024))), opts["out"])


if __name__ == "__main__":
    main()
