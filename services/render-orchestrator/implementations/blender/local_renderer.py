"""Blender local renderer implementation for deterministic 3D scene rendering."""

import os
import asyncio
import subprocess
import tempfile
import json
import logging
import sys
from pathlib import Path
from typing import Dict, Any, Optional, List
from datetime import datetime
import hashlib

# Add the shared path to sys.path
shared_path = Path(__file__).parent.parent.parent.parent / "shared"
sys.path.insert(0, str(shared_path))

try:
    from interfaces.renderer import RendererInterface, RenderError, RenderProfile
except ImportError:
    # Fallback for standalone testing
    class RendererInterface:
        pass
    class RenderError(Exception):
        pass
    class RenderProfile:
        NEUTRAL = "neutral"
        CINEMATIC = "cinematic"

from .determinism import DeterminismManager
from .profiles.neutral import NeutralProfile
from .profiles.cinematic import CinematicProfile


logger = logging.getLogger(__name__)


class BlenderLocalRenderer(RendererInterface):
    """Blender local renderer with deterministic rendering capabilities."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the Blender local renderer."""
        self.config = config
        self.blender_path = config.get("blender_path", "blender")
        self.temp_dir = Path(config.get("temp_dir", "/tmp/blender-renders"))
        self.memory_limit = config.get("memory_limit", 8192)
        self.timeout = config.get("timeout", 3600)
        self.deterministic = config.get("deterministic", True)
        self.seed = config.get("seed", 42)
        
        # Initialize determinism manager
        self.determinism_manager = DeterminismManager(
            deterministic=self.deterministic,
            seed=self.seed
        )
        
        # Initialize render profiles
        self.profiles = {
            RenderProfile.NEUTRAL: NeutralProfile(),
            RenderProfile.CINEMATIC: CinematicProfile()
        }
        
        # Ensure temp directory exists
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Verify Blender installation
        self._verify_blender_installation()
    
    def _verify_blender_installation(self):
        """Verify that Blender is installed and accessible."""
        try:
            result = subprocess.run(
                [self.blender_path, "--version"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode != 0:
                raise RenderError(f"Blender installation verification failed: {result.stderr}")
            logger.info(f"Blender verified: {result.stdout.split()[1]}")
        except subprocess.TimeoutExpired:
            raise RenderError("Blender installation verification timed out")
        except FileNotFoundError:
            raise RenderError(f"Blender not found at path: {self.blender_path}")
    
    async def render_scene(self, scene_data: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Render a 3D scene using Blender."""
        try:
            # Extract render parameters
            profile_name = config.get("profile", "neutral")
            output_format = config.get("output_format", "mp4")
            resolution = config.get("resolution", "1920x1080")
            fps = config.get("fps", 30)
            frame_range = config.get("frame_range", (1, 30))
            
            # Get render profile
            try:
                profile = RenderProfile(profile_name.lower())
                render_profile = self.profiles[profile]
            except (ValueError, KeyError):
                raise RenderError(f"Invalid render profile: {profile_name}")
            
            # Generate unique render ID
            render_id = self._generate_render_id(scene_data, config)
            
            # Create temporary workspace
            workspace = self.temp_dir / render_id
            workspace.mkdir(parents=True, exist_ok=True)
            
            # Setup determinism
            if self.deterministic:
                self.determinism_manager.setup_determinism(render_id)
            
            # Generate Blender script
            script_path = workspace / "render_script.py"
            await self._generate_blender_script(
                script_path=script_path,
                scene_data=scene_data,
                render_profile=render_profile,
                config=config,
                workspace=workspace
            )
            
            # Execute Blender rendering
            output_path = await self._execute_blender_render(
                script_path=script_path,
                workspace=workspace,
                output_format=output_format,
                resolution=resolution,
                fps=fps,
                frame_range=frame_range
            )
            
            # Generate checksum for determinism verification
            checksum = None
            if self.deterministic and output_path.exists():
                checksum = self._calculate_checksum(output_path)
            
            # Cleanup temporary files (except output)
            self._cleanup_workspace(workspace, keep_output=True)
            
            return {
                "render_id": render_id,
                "status": "completed",
                "output_path": str(output_path),
                "checksum": checksum,
                "profile": profile_name,
                "resolution": resolution,
                "fps": fps,
                "frame_count": frame_range[1] - frame_range[0] + 1,
                "render_time": datetime.utcnow().isoformat() + "Z"
            }
            
        except Exception as e:
            logger.error(f"Render scene failed: {e}")
            raise RenderError(f"Render scene failed: {str(e)}")
    
    async def render_frame(self, scene_data: Dict[str, Any], frame_number: int, config: Dict[str, Any]) -> Dict[str, Any]:
        """Render a single frame of a 3D scene."""
        try:
            # Modify config for single frame rendering
            frame_config = config.copy()
            frame_config["frame_range"] = (frame_number, frame_number)
            frame_config["output_format"] = "png"
            
            # Use the main render_scene method with single frame config
            result = await self.render_scene(scene_data, frame_config)
            
            # Update result for single frame
            result["frame_number"] = frame_number
            result["frame_count"] = 1
            
            return result
            
        except Exception as e:
            logger.error(f"Render frame failed: {e}")
            raise RenderError(f"Render frame failed: {str(e)}")
    
    async def validate_scene(self, scene_data: Dict[str, Any]) -> bool:
        """Validate scene data for rendering."""
        try:
            # Check required fields
            required_fields = ["type", "data"]
            for field in required_fields:
                if field not in scene_data:
                    logger.warning(f"Missing required field: {field}")
                    return False
            
            # Check scene type
            scene_type = scene_data.get("type")
            if scene_type not in ["usd", "blend", "obj", "fbx"]:
                logger.warning(f"Unsupported scene type: {scene_type}")
                return False
            
            # Check scene data structure
            data = scene_data.get("data", {})
            if not isinstance(data, dict):
                logger.warning("Scene data must be a dictionary")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Scene validation failed: {e}")
            return False
    
    async def get_render_status(self, render_id: str) -> str:
        """Get the status of a render job."""
        # For local rendering, we don't maintain persistent job status
        # This would be implemented differently in a distributed system
        return "completed"
    
    def _generate_render_id(self, scene_data: Dict[str, Any], config: Dict[str, Any]) -> str:
        """Generate a unique render ID based on scene data and config."""
        # Create a hash of the scene data and config for deterministic IDs
        data_str = json.dumps({
            "scene_data": scene_data,
            "config": config,
            "seed": self.seed
        }, sort_keys=True)
        
        return hashlib.sha256(data_str.encode()).hexdigest()[:16]
    
    async def _generate_blender_script(
        self,
        script_path: Path,
        scene_data: Dict[str, Any],
        render_profile: Any,
        config: Dict[str, Any],
        workspace: Path
    ) -> None:
        """Generate a Blender Python script for rendering."""
        
        script_content = f'''
import bpy
import bmesh
import json
import os
import sys
from mathutils import Vector

# Clear existing scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Setup determinism
import random
random.seed({self.seed})
bpy.context.scene.frame_set(1)

# Load scene data
scene_data = {json.dumps(scene_data)}
config = {json.dumps(config)}

# Apply render profile settings
{render_profile.get_blender_setup_code()}

# Load USD scene if provided
if scene_data.get("type") == "usd":
    usd_path = scene_data["data"].get("usd_path")
    if usd_path and os.path.exists(usd_path):
        bpy.ops.wm.usd_import(filepath=usd_path)

# Setup render settings
scene = bpy.context.scene
scene.render.resolution_x = {config.get("resolution", "1920x1080").split("x")[0]}
scene.render.resolution_y = {config.get("resolution", "1920x1080").split("x")[1]}
scene.render.fps = {config.get("fps", 30)}
scene.render.frame_start = {config.get("frame_range", (1, 30))[0]}
scene.render.frame_end = {config.get("frame_range", (1, 30))[1]}

# Set output path
output_path = "{workspace}/output"
scene.render.filepath = output_path

# Apply profile-specific render settings
{render_profile.get_render_settings_code()}

# Setup deterministic rendering
if {self.deterministic}:
    # Lock random number generators
    random.seed({self.seed})
    bpy.context.scene.frame_set(1)
    
    # Disable any non-deterministic features
    scene.render.use_motion_blur = False
    scene.render.use_simplify = False

# Render
bpy.ops.render.render(animation=True)

print("Render completed successfully")
'''
        
        script_path.write_text(script_content)
        logger.info(f"Generated Blender script: {script_path}")
    
    async def _execute_blender_render(
        self,
        script_path: Path,
        workspace: Path,
        output_format: str,
        resolution: str,
        fps: int,
        frame_range: tuple
    ) -> Path:
        """Execute Blender rendering with the generated script."""
        
        # Determine output file extension
        ext_map = {
            "mp4": ".mp4",
            "avi": ".avi",
            "mov": ".mov",
            "png": ".png",
            "jpg": ".jpg"
        }
        output_ext = ext_map.get(output_format, ".mp4")
        
        # Build Blender command
        cmd = [
            self.blender_path,
            "--background",  # Run in headless mode
            "--python", str(script_path),
            "--",  # Pass arguments to the script
            "--output-format", output_format,
            "--resolution", resolution,
            "--fps", str(fps),
            "--frame-start", str(frame_range[0]),
            "--frame-end", str(frame_range[1])
        ]
        
        # Set memory limit
        env = os.environ.copy()
        env["BLENDER_MEMORY_LIMIT"] = str(self.memory_limit)
        
        logger.info(f"Executing Blender render: {' '.join(cmd)}")
        
        try:
            # Execute Blender
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                cwd=str(workspace)
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout
            )
            
            if process.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                raise RenderError(f"Blender render failed: {error_msg}")
            
            # Find output file
            output_files = list(workspace.glob(f"output*{output_ext}"))
            if not output_files:
                raise RenderError("No output file generated")
            
            # Rename output file to include render ID
            output_file = output_files[0]
            final_output = workspace / f"render_output{output_ext}"
            output_file.rename(final_output)
            
            logger.info(f"Render completed: {final_output}")
            return final_output
            
        except asyncio.TimeoutError:
            raise RenderError(f"Blender render timed out after {self.timeout} seconds")
        except Exception as e:
            raise RenderError(f"Blender execution failed: {str(e)}")
    
    def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA-256 checksum of the output file."""
        try:
            hash_sha256 = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception as e:
            logger.error(f"Failed to calculate checksum: {e}")
            return ""
    
    def _cleanup_workspace(self, workspace: Path, keep_output: bool = True):
        """Clean up temporary files in the workspace."""
        try:
            for item in workspace.iterdir():
                if item.is_file():
                    if keep_output and item.name.startswith("render_output"):
                        continue
                    item.unlink()
                elif item.is_dir():
                    # Remove empty directories
                    try:
                        item.rmdir()
                    except OSError:
                        pass
        except Exception as e:
            logger.warning(f"Failed to cleanup workspace: {e}")
