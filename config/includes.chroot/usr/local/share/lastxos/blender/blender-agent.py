#!/usr/bin/env python3
"""LASTxOS Blender Automation — Agent controls Blender on command.

Capabilities:
- Open Blender
- Create 3D objects
- Render images/animations
- Edit meshes
- Run Python scripts in Blender
- Batch rendering
- Scene management
"""

import os, sys, subprocess, time, json
from pathlib import Path

BLENDER = "/usr/bin/blender"

def blender_available():
    return os.path.exists(BLENDER) or bool(subprocess.run(["which","blender"],capture_output=True).returncode==0)

def blender_background(script):
    """Run Blender in background mode with a Python script."""
    if not blender_available():
        print("Blender not installed. Run: sudo apt install -y blender")
        return
    cmd = f'{BLENDER} --background --python-expr "{script}"'
    return os.system(cmd)

def blender_gui():
    """Open Blender GUI."""
    if not blender_available():
        print("Blender not installed. Run: sudo apt install -y blender")
        return
    subprocess.Popen([BLENDER], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def blender_render(input_file, output_file, frames=None):
    """Render a Blender file."""
    if not blender_available():
        print("Blender not installed.")
        return
    cmd = f'{BLENDER} --background "{input_file}" --render-output "{output_file}"'
    if frames:
        cmd += f' --render-frame {frames}'
    return os.system(cmd)

def create_object(obj_type="cube"):
    """Create a 3D object in Blender."""
    scripts = {
        "cube": "import bpy; bpy.ops.mesh.primitive_cube_add(size=2, location=(0,0,0))",
        "sphere": "import bpy; bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0,0,0))",
        "cylinder": "import bpy; bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=2, location=(0,0,0))",
        "cone": "import bpy; bpy.ops.mesh.primitive_cone_add(radius1=1, depth=2, location=(0,0,0))",
        "plane": "import bpy; bpy.ops.mesh.primitive_plane_add(size=4, location=(0,0,0))",
        "torus": "import bpy; bpy.ops.mesh.primitive_torus_add(major_radius=1, minor_radius=0.3, location=(0,0,0))",
        "suzanne": "import bpy; bpy.ops.mesh.primitive_monkey_add(size=1, location=(0,0,0))",
    }
    if obj_type in scripts:
        return blender_background(scripts[obj_type])
    else:
        print(f"Unknown object: {obj_type}")
        return

def apply_material(color="#FF0000", metallic=0.0, roughness=0.5):
    """Apply material to selected object."""
    r = int(color[1:3], 16) / 255
    g = int(color[3:5], 16) / 255
    b = int(color[5:7], 16) / 255
    script = f"""
import bpy
mat = bpy.data.materials.new(name="AgentMaterial")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs[0].default_value = ({r}, {g}, {b}, 1.0)
    bsdf.inputs["Metallic"].default_value = {metallic}
    bsdf.inputs["Roughness"].default_value = {roughness}
for obj in bpy.context.selected_objects:
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
"""
    return blender_background(script)

def add_light(light_type="sun"):
    """Add a light to the scene."""
    lights = {
        "sun": "bpy.ops.object.light_add(type='SUN', location=(5,5,5))",
        "point": "bpy.ops.object.light_add(type='POINT', location=(3,3,3))",
        "spot": "bpy.ops.object.light_add(type='SPOT', location=(3,3,3))",
        "area": "bpy.ops.object.light_add(type='AREA', location=(0,0,5))",
    }
    if light_type in lights:
        return blender_background(f"import bpy; {lights[light_type]}")
    return

def add_camera(location=(7,-7,5), rotation=(1.1, 0, 0.78)):
    """Add a camera to the scene."""
    script = f"""
import bpy
bpy.ops.object.camera_add(location={location}, rotation={rotation})
bpy.context.scene.camera = bpy.context.selected_objects[0]
"""
    return blender_background(script)

def render_image(output="render.png", resolution="1920x1080"):
    """Render a single image."""
    w, h = resolution.split("x")
    script = f"""
import bpy
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = {w}
scene.render.resolution_y = {h}
scene.render.filepath = '{output}'
bpy.ops.render.render(write_still=True)
"""
    return blender_background(script)

def render_animation(output="animation", start=1, end=30, fps=24):
    """Render an animation."""
    script = f"""
import bpy
scene = bpy.context.scene
scene.frame_start = {start}
scene.frame_end = {end}
scene.render.fps = {fps}
scene.render.filepath = '{output}/frame_'
bpy.ops.render.render(animation=True)
"""
    return blender_background(script)

def save_file(path="scene.blend"):
    """Save the Blender file."""
    script = f"import bpy; bpy.ops.wm.save_as_mainfile(filepath='{path}')"
    return blender_background(script)

def run_script(script):
    """Run arbitrary Blender Python script."""
    return blender_background(script)

def blender_help():
    print("""
  LASTxOS Blender Automation
  ═══════════════════════════
  open              Open Blender GUI
  render            Render current scene
  cube/sphere/...   Create 3D object
  material COLOR    Apply material (hex color)
  light TYPE        Add light (sun/point/spot/area)
  camera            Add camera
  animation         Render animation
  save FILE         Save .blend file
  script CODE       Run Blender Python
  help              This help
    """)

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="LASTxOS Blender Automation")
    ap.add_argument("action", nargs="?", default="help")
    ap.add_argument("--type", default="cube")
    ap.add_argument("--color", default="#FF0000")
    ap.add_argument("--output", default="render.png")
    ap.add_argument("--script", default="")
    args = ap.parse_args()
    
    if args.action == "open":
        blender_gui()
    elif args.action == "render":
        render_image(args.output)
    elif args.action in ("cube","sphere","cylinder","cone","plane","torus","suzanne"):
        create_object(args.action)
    elif args.action == "material":
        apply_material(args.color)
    elif args.action == "light":
        add_light(args.type)
    elif args.action == "camera":
        add_camera()
    elif args.action == "animation":
        render_animation()
    elif args.action == "save":
        save_file(args.output)
    elif args.action == "script":
        run_script(args.script)
    elif args.action == "help":
        blender_help()
    else:
        print(f"Unknown action: {args.action}")
        blender_help()
