"""Neutral render profile for court-appropriate visualization."""

from abc import ABC, abstractmethod
from typing import Dict, Any


class RenderProfile(ABC):
    """Abstract base class for render profiles."""
    
    @abstractmethod
    def get_blender_setup_code(self) -> str:
        """Get Blender Python code for profile setup."""
        pass
    
    @abstractmethod
    def get_render_settings_code(self) -> str:
        """Get Blender Python code for render settings."""
        pass
    
    @abstractmethod
    def get_allowed_modes(self) -> list:
        """Get list of allowed operation modes."""
        pass


class NeutralProfile(RenderProfile):
    """Neutral render profile for court-appropriate visualization."""
    
    def __init__(self):
        """Initialize neutral profile settings."""
        self.name = "neutral"
        self.description = "Court-appropriate render settings with flat lighting and neutral colors"
        self.allowed_modes = ["DEMONSTRATIVE", "SANDBOX"]
    
    def get_blender_setup_code(self) -> str:
        """Get Blender Python code for neutral profile setup."""
        return '''
# Neutral Profile Setup - Court Appropriate
import bpy

# Clear existing materials and lighting
bpy.ops.object.select_all(action='SELECT')
for obj in bpy.context.selected_objects:
    if obj.type == 'LIGHT':
        bpy.data.objects.remove(obj, do_unlink=True)

# Create neutral lighting setup
bpy.ops.object.light_add(type='SUN', location=(5, 5, 10))
sun_light = bpy.context.active_object
sun_light.data.energy = 3.0
sun_light.data.color = (1.0, 1.0, 1.0)  # Pure white light

# Add ambient lighting
bpy.ops.object.light_add(type='AREA', location=(0, 0, 5))
area_light = bpy.context.active_object
area_light.data.energy = 2.0
area_light.data.size = 10.0
area_light.data.color = (1.0, 1.0, 1.0)

# Set neutral camera position
if 'Camera' in bpy.data.objects:
    camera = bpy.data.objects['Camera']
    camera.location = (0, -10, 5)
    camera.rotation_euler = (1.1, 0, 0)  # Slight downward angle
else:
    bpy.ops.object.camera_add(location=(0, -10, 5))
    camera = bpy.context.active_object
    camera.rotation_euler = (1.1, 0, 0)

# Set camera to orthographic for neutral perspective
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 10.0

print("Neutral profile setup completed")
'''
    
    def get_render_settings_code(self) -> str:
        """Get Blender Python code for neutral render settings."""
        return '''
# Neutral Profile Render Settings
scene = bpy.context.scene

# Use Cycles render engine for quality
scene.render.engine = 'CYCLES'

# Neutral color management
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0

# Disable dramatic effects
scene.render.use_motion_blur = False
scene.render.use_simplify = False
scene.render.use_antialiasing = True
scene.render.filter_size = 1.5

# Neutral material settings
scene.cycles.samples = 128  # Moderate quality
scene.cycles.use_adaptive_sampling = False
scene.cycles.adaptive_threshold = 0.01

# Disable atmospheric effects
scene.world.use_nodes = True
world_nodes = scene.world.node_tree.nodes
world_nodes.clear()

# Create neutral world shader
world_output = world_nodes.new('ShaderNodeOutputWorld')
background = world_nodes.new('ShaderNodeBackground')
background.inputs['Color'].default_value = (0.8, 0.8, 0.8, 1.0)  # Light gray
background.inputs['Strength'].default_value = 0.5

# Connect nodes
scene.world.node_tree.links.new(background.outputs['Background'], world_output.inputs['Surface'])

# Set neutral film settings
scene.render.film_transparent = False
scene.render.use_compositing = False

print("Neutral render settings applied")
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
                "type": "neutral",
                "energy": 3.0,
                "color": (1.0, 1.0, 1.0),
                "shadows": "soft"
            },
            "camera": {
                "type": "orthographic",
                "scale": 10.0,
                "position": (0, -10, 5),
                "rotation": (1.1, 0, 0)
            },
            "materials": {
                "neutral_colors": True,
                "no_dramatic_effects": True,
                "flat_lighting": True
            },
            "render_settings": {
                "engine": "cycles",
                "samples": 128,
                "motion_blur": False,
                "depth_of_field": False,
                "atmospheric_effects": False
            }
        }
