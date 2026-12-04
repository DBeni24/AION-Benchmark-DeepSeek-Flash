"""Build the block-03 robot vehicle and render object.png.

Run with:
    blender -b --factory-startup -P make_object.py

Outputs (next to this script):
    object.blend
    object.png

Reference: object_reference.png (blue two-axle four-wheeled robot vehicle).
All geometry is generated procedurally; no external assets are used.
"""

import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BLEND_PATH = os.path.join(HERE, "object.blend")
PNG_PATH = os.path.join(HERE, "object.png")


def srgb_to_linear(value):
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    return tuple(
        srgb_to_linear(int(hex_color[i:i + 2], 16) / 255.0) for i in (0, 2, 4)
    )


def make_material(name, hex_color, roughness=0.5, metallic=0.0, emission=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:  # pragma: no cover - defensive
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    base = rgb(hex_color)
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None:
        strength = 2.5
        emission_color = emission[0] if isinstance(emission, tuple) else emission
        if isinstance(emission, tuple) and len(emission) == 2:
            strength = emission[1]
        socket = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if socket is not None:
            socket.default_value = (*rgb(emission_color), 1.0)
        strength_socket = bsdf.inputs.get("Emission Strength")
        if strength_socket is not None:
            strength_socket.default_value = strength
    return mat


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                  bpy.data.lights):
        for datablock in list(block):
            if datablock.users == 0:
                block.remove(datablock)


def add_box(name, location, dims, material, bevel=0.0, segments=3):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.name = name
    # ``size=1`` makes a unit cube, so ``dims`` are the full dimensions.
    obj.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel > 0.0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
    return obj


def add_wheel(name, location, tire_mat, hub_mat):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=48, radius=0.34, depth=0.26, location=location,
        rotation=(math.pi / 2.0, 0.0, 0.0),
    )
    tire = bpy.context.active_object
    tire.data.materials.append(tire_mat)
    bpy.ops.object.shade_smooth()

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=32, radius=0.16, depth=0.30, location=location,
        rotation=(math.pi / 2.0, 0.0, 0.0),
    )
    hub = bpy.context.active_object
    hub.data.materials.append(hub_mat)
    bpy.ops.object.shade_smooth()

    bpy.ops.object.select_all(action="DESELECT")
    tire.select_set(True)
    hub.select_set(True)
    bpy.context.view_layer.objects.active = tire
    bpy.ops.object.join()

    wheel = bpy.context.active_object
    wheel.name = name
    wheel.data.name = name
    bevel = wheel.modifiers.new("Bevel", "BEVEL")
    bevel.width = 0.012
    bevel.segments = 2
    return wheel


def add_camera(location, target, lens=55.0):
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


def build():
    clear_scene()
    scene = bpy.context.scene

    tire_mat = make_material("tire", "#1A1A1A", roughness=0.85)
    hub_mat = make_material("hub", "#A7ADB4", roughness=0.35, metallic=0.6)
    body_mat = make_material("body_blue", "#1F4E9C", roughness=0.38)
    cabin_mat = make_material("cabin_dark", "#1E2A38", roughness=0.45)
    sensor_mat = make_material("sensor_cyan", "#35C4CE", roughness=0.2,
                               emission=("#35C4CE", 3.0))

    add_box("body", (0.0, 0.0, 0.78), (2.30, 1.30, 0.72), body_mat, bevel=0.07)
    add_box("cabin", (-0.62, 0.0, 1.47), (0.92, 0.88, 0.66), cabin_mat,
            bevel=0.05, segments=3)
    add_box("sensor", (-0.62, -0.47, 1.55), (0.62, 0.10, 0.16), sensor_mat,
            bevel=0.02, segments=2)

    positions = {
        "wheel_FL": (0.78, 0.65, 0.34),
        "wheel_FR": (0.78, -0.65, 0.34),
        "wheel_RL": (-0.78, 0.65, 0.34),
        "wheel_RR": (-0.78, -0.65, 0.34),
    }
    for name, loc in positions.items():
        add_wheel(name, loc, tire_mat, hub_mat)

    add_camera((4.60, -4.60, 2.45), (0.0, 0.0, 0.95), lens=60.0)
    add_area_light("key_light", (3.2, -4.0, 5.0), (0.0, 0.0, 1.0), 900.0, 4.0)
    add_area_light("fill_light", (-4.2, -2.4, 2.6), (0.0, 0.0, 1.0), 260.0, 5.0)
    add_area_light("rim_light", (0.0, 4.5, 3.4), (0.0, 0.0, 1.2), 420.0, 3.5)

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
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 960
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 48
    scene.frame_set(1)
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
