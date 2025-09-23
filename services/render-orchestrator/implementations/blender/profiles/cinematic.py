"""Cinematic render profile for enhanced visualization (Sandbox mode only)."""

from .neutral import RenderProfile
from typing import Dict, Any


class CinematicProfile(RenderProfile):
    """Cinematic render profile for enhanced visualization (Sandbox mode only)."""
    
    def __init__(self):
        """Initialize cinematic profile settings."""
        self.name = "cinematic"
        self.description = "Enhanced render settings with dynamic lighting and camera movements"
        self.allowed_modes = ["SANDBOX"]  # Only allowed in Sandbox mode
    
    def get_blender_setup_code(self) -> str:
        """Get Blender Python code for cinematic profile setup."""
        return '''
# Cinematic Profile Setup - Enhanced Visualization
import bpy
import bmesh
from mathutils import Vector

# Clear existing lighting
bpy.ops.object.select_all(action='SELECT')
for obj in bpy.context.selected_objects:
    if obj.type == 'LIGHT':
        bpy.data.objects.remove(obj, do_unlink=True)

# Create dramatic lighting setup
# Key light
bpy.ops.object.light_add(type='SUN', location=(8, 8, 12))
key_light = bpy.context.active_object
key_light.data.energy = 5.0
key_light.data.color = (1.0, 0.95, 0.8)  # Warm light
key_light.data.angle = 0.1

# Fill light
bpy.ops.object.light_add(type='AREA', location=(-5, 5, 8))
fill_light = bpy.context.active_object
fill_light.data.energy = 2.0
fill_light.data.size = 8.0
fill_light.data.color = (0.8, 0.9, 1.0)  # Cool fill

# Rim light
bpy.ops.object.light_add(type='SPOT', location=(0, -8, 6))
rim_light = bpy.context.active_object
rim_light.data.energy = 3.0
rim_light.data.spot_size = 1.0
rim_light.data.spot_blend = 0.3
rim_light.data.color = (1.0, 1.0, 0.9)

# Set cinematic camera
if 'Camera' in bpy.data.objects:
    camera = bpy.data.objects['Camera']
    camera.location = (0, -12, 8)
    camera.rotation_euler = (1.0, 0, 0)
else:
    bpy.ops.object.camera_add(location=(0, -12, 8))
    camera = bpy.context.active_object
    camera.rotation_euler = (1.0, 0, 0)

# Set camera to perspective for cinematic look
camera.data.type = 'PERSP'
camera.data.lens = 50.0  # Standard lens
camera.data.dof.use_dof = True
camera.data.dof.focus_distance = 10.0
camera.data.dof.aperture_fstop = 2.8

print("Cinematic profile setup completed")
'''
    
    def get_render_settings_code(self) -> str:
        """Get Blender Python code for cinematic render settings."""
        return '''
# Cinematic Profile Render Settings
scene = bpy.context.scene

# Use Cycles render engine for high quality
scene.render.engine = 'CYCLES'

# Enhanced color management
scene.view_settings.view_transform = 'Filmic'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0.2
scene.view_settings.gamma = 1.0

# Enable cinematic effects
scene.render.use_motion_blur = True
scene.render.motion_blur_shutter = 0.5
scene.render.use_simplify = False
scene.render.use_antialiasing = True
scene.render.filter_size = 1.5

# High quality material settings
scene.cycles.samples = 256  # High quality
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.01
scene.cycles.adaptive_min_samples = 64

# Enable atmospheric effects
scene.world.use_nodes = True
world_nodes = scene.world.node_tree.nodes
world_nodes.clear()

# Create cinematic world shader
world_output = world_nodes.new('ShaderNodeOutputWorld')
background = world_nodes.new('ShaderNodeBackground')
sky_texture = world_nodes.new('ShaderNodeTexSky')
sky_texture.sky_type = 'NISHITA'
sky_texture.sun_elevation = 0.5
sky_texture.sun_rotation = 0.0
sky_texture.sun_size = 0.02

# Mix sky with background
mix_shader = world_nodes.new('ShaderNodeMixShader')
mix_shader.inputs['Fac'].default_value = 0.8

# Connect nodes
scene.world.node_tree.links.new(sky_texture.outputs['Color'], mix_shader.inputs['Color1'])
scene.world.node_tree.links.new(background.outputs['Background'], mix_shader.inputs['Shader'])
scene.world.node_tree.links.new(mix_shader.outputs['Shader'], world_output.inputs['Surface'])

# Enable film effects
scene.render.film_transparent = False
scene.render.use_compositing = True

# Add film grain
scene.render.use_compositing = True
scene.use_nodes = True
compositor_nodes = scene.node_tree.nodes
compositor_links = scene.node_tree.links

# Add film grain node
film_grain = compositor_nodes.new('CompositorNodeTexNoise')
film_grain.inputs['Scale'].default_value = 100.0
film_grain.inputs['Detail'].default_value = 2.0
film_grain.inputs['Distortion'].default_value = 0.0

# Add mix node for grain
grain_mix = compositor_nodes.new('CompositorNodeMixRGB')
grain_mix.blend_type = 'MULTIPLY'
grain_mix.inputs['Fac'].default_value = 0.1

# Connect grain
compositor_links.new(film_grain.outputs['Color'], grain_mix.inputs['Color2'])

print("Cinematic render settings applied")
'''
    
    def get_allowed_modes(self) -> list:
        """Get list of allowed operation modes."""
        return self.allowed_modes
    
    def validate_mode(self, mode: str) -> bool:
        """Validate if the given mode is allowed for this profile."""
        return mode in self.allowed_modes
    
    def get_profile_config(self) -> Dict[str, Any]:
        """Get profile configuration dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "allowed_modes": self.allowed_modes,
            "lighting": {
                "type": "cinematic",
                "key_light": {
                    "energy": 5.0,
                    "color": (1.0, 0.95, 0.8),
                    "type": "sun"
                },
                "fill_light": {
                    "energy": 2.0,
                    "color": (0.8, 0.9, 1.0),
                    "type": "area"
                },
                "rim_light": {
                    "energy": 3.0,
                    "color": (1.0, 1.0, 0.9),
                    "type": "spot"
                }
            },
            "camera": {
                "type": "perspective",
                "lens": 50.0,
                "position": (0, -12, 8),
                "rotation": (1.0, 0, 0),
                "depth_of_field": True,
                "aperture": 2.8
            },
            "materials": {
                "enhanced_textures": True,
                "dynamic_lighting": True,
                "atmospheric_effects": True
            },
            "render_settings": {
                "engine": "cycles",
                "samples": 256,
                "motion_blur": True,
                "depth_of_field": True,
                "atmospheric_effects": True,
                "film_grain": True,
                "color_grading": "filmic"
            }
        }
