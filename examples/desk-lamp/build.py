"""Generate the small, editable-part GLB used in the project quickstart.
Run in Blender background mode with --factory-startup and --python.
"""
from pathlib import Path
import bpy
from mathutils import Vector

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()

def finish(name, color, metallic):
    obj = bpy.context.object
    obj.name = name
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.35
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj

def cylinder(name, start, end, radius, color, metallic=0.4):
    start, end = Vector(start), Vector(end)
    axis = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=axis.length,
                                        location=(start + end) / 2)
    obj = finish(name, color, metallic)
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()

green = (0.065, 0.24, 0.18)
brass = (0.57, 0.35, 0.12)
cylinder("Base", (0, 0, 0), (0, 0, 0.08), 0.42, green)
cylinder("LowerArm", (0, 0, 0.07), (-0.22, 0, 0.95), 0.045, brass)
cylinder("UpperArm", (-0.22, 0, 0.95), (0.43, 0, 1.28), 0.035, brass)
cylinder("Hinge", (-0.22, -0.075, 0.95), (-0.22, 0.075, 0.95), 0.09, green)
bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.30, radius2=0.075,
                                depth=0.30, location=(0.43, 0, 1.14), end_fill_type="NOTHING")
finish("Shade", green, 0.25)
cylinder("Diffuser", (0.43, 0, 0.99), (0.43, 0, 1.0), 0.293, (0.9, 0.77, 0.52), 0.0)
bpy.ops.export_scene.gltf(filepath=str(Path(__file__).with_name("desk-lamp.glb")),
                          export_format="GLB", export_cameras=False, export_lights=False)
