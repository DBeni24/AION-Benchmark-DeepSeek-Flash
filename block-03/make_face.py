"""Build the block-03 stylized face and render face.png.

Run with:
    blender -b --factory-startup -P make_face.py

Outputs (next to this script):
    face.blend
    face.png

Reference: face_reference.png (stylized human face: oval head, two eyes with
dark pupils, dark oval mouth). Geometry is generated procedurally.

Animation (24 fps, frames 1-48):
    * blink  - both eyes squash on their local Z scale twice;
    * speech - the mouth opens and closes on its local Z scale.
Every channel has several distinct keyframe values, so the motion is visible
when playing the timeline.
"""

import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(HERE, "face.blend")
PNG_PATH = os.path.join(HERE, "face.png")

FPS = 24
FRAME_START = 1
FRAME_END = 48


def srgb_to_linear(value):
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(
        srgb_to_linear(int(hex_color[i:i + 2], 16) / 255.0) for i in (0, 2, 4)
    )


def make_material(name, hex_color, roughness=0.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:  # pragma: no cover - defensive
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*rgb(hex_color), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                  bpy.data.lights):
        for datablock in list(block):
            if datablock.users == 0:
                block.remove(datablock)


def add_uv_sphere(name, location, scale, material, segments=64, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1.0, location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name
    obj.scale = scale
    # Bake the ellipsoid into the mesh, so object scale stays 1.0 and the
    # animation channels below do not destroy the shape.
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(material)
    return obj


def join_objects(primary, others, name):
    bpy.ops.object.select_all(action="DESELECT")
    primary.select_set(True)
    for other in others:
        other.select_set(True)
    bpy.context.view_layer.objects.active = primary
    bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name
    return obj


def add_camera(location, target, lens=85.0):
    bpy.ops.object.camera_add(location=location)
    cam = bpy.context.active_object
    cam.name = "camera"
    cam.data.lens = lens
    direction = Vector(target) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def add_area_light(name, location, target, energy, size):
    bpy.ops.object.light_add(type="AREA", location=location)
    light = bpy.context.active_object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    direction = Vector(target) - light.location
    light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return light


def key_scale(obj, frame, scale):
    obj.scale = scale
    obj.keyframe_insert(data_path="scale", frame=frame)


def build():
    clear_scene()
    scene = bpy.context.scene

    skin_mat = make_material("skin", "#D89B7A", roughness=0.72)
    eye_white_mat = make_material("eye_white", "#F7F5F2", roughness=0.35)
    pupil_mat = make_material("pupil", "#1E2F3C", roughness=0.3)
    mouth_mat = make_material("mouth_dark", "#5A2A2E", roughness=0.55)

    add_uv_sphere("head", (0.0, 0.0, 0.0), (0.78, 0.62, 1.0), skin_mat)

    eyes = {}
    for side, x in (("eye_L", 0.235), ("eye_R", -0.235)):
        white = add_uv_sphere(side + "_white", (x, -0.55, 0.13),
                              (0.165, 0.10, 0.115), eye_white_mat, 48, 24)
        pupil = add_uv_sphere(side + "_pupil", (x, -0.625, 0.13),
                             (0.072, 0.055, 0.075), pupil_mat, 32, 16)
        eyes[side] = join_objects(white, [pupil], side)

    add_uv_sphere("mouth", (0.0, -0.585, -0.29), (0.27, 0.075, 0.08),
                  mouth_mat, 48, 24)

    # ---- animation -----------------------------------------------------
    blink_frames = [1, 9, 11, 13, 33, 35, 37, 48]
    for eye in eyes.values():
        for frame in blink_frames:
            closed = frame in (11, 35)
            value = 0.06 if closed else 1.0
            key_scale(eye, frame, (1.0, 1.0, value))

    mouth = bpy.data.objects["mouth"]
    mouth_frames = [
        (1, 1.0), (5, 2.1), (10, 1.15), (16, 1.9), (22, 0.75),
        (28, 2.2), (34, 1.05), (40, 1.75), (44, 0.85), (48, 1.0),
    ]
    for frame, openness in mouth_frames:
        key_scale(mouth, frame, (1.0, 1.0, openness))

    # ---- camera, lights, world ----------------------------------------
    add_camera((0.0, -7.2, 0.10), (0.0, 0.0, 0.02), lens=85.0)
    add_area_light("key_light", (2.4, -3.4, 3.2), (0.0, 0.0, 0.1), 300.0, 3.5)
    add_area_light("fill_light", (-2.8, -2.6, 1.0), (0.0, 0.0, 0.0), 140.0, 4.0)
    add_area_light("rim_light", (0.0, 3.0, 2.6), (0.0, 0.0, 0.3), 260.0, 3.0)

    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background is not None:
        background.inputs["Color"].default_value = (0.82, 0.82, 0.82, 1.0)
        background.inputs["Strength"].default_value = 1.0

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 128
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"

    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END
    scene.frame_set(5)  # speaking pose for the still render
    scene.render.filepath = PNG_PATH


def main():
    build()
    # Do not leave .blend1 backup files next to the generated scene.
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    bpy.ops.render.render(write_still=True)
    print("saved:", BLEND_PATH)
    print("rendered:", PNG_PATH)


if __name__ == "__main__":
    main()
