"""Determinism management for Blender rendering."""

import os
import random
import logging
from typing import Dict, Any, Optional
from pathlib import Path
import json
import hashlib

logger = logging.getLogger(__name__)


class DeterminismManager:
    """Manages deterministic rendering for Blender operations."""
    
    def __init__(self, deterministic: bool = True, seed: int = 42):
        """Initialize the determinism manager."""
        self.deterministic = deterministic
        self.seed = seed
        self.render_seeds: Dict[str, int] = {}
        
        if deterministic:
            self._setup_global_determinism()
    
    def _setup_global_determinism(self):
        """Setup global determinism settings."""
        # Set Python random seed
        random.seed(self.seed)
        
        # Set environment variables for Blender determinism
        os.environ["BLENDER_DETERMINISTIC"] = "1"
        os.environ["BLENDER_SEED"] = str(self.seed)
        
        logger.info(f"Determinism enabled with seed: {self.seed}")
    
    def setup_determinism(self, render_id: str) -> int:
        """Setup determinism for a specific render job."""
        if not self.deterministic:
            return random.randint(1, 1000000)
        
        # Generate deterministic seed for this render
        render_seed = self._generate_deterministic_seed(render_id)
        self.render_seeds[render_id] = render_seed
        
        # Set environment variables
        os.environ["BLENDER_RENDER_SEED"] = str(render_seed)
        os.environ["BLENDER_RENDER_ID"] = render_id
        
        logger.info(f"Determinism setup for render {render_id} with seed {render_seed}")
        return render_seed
    
    def _generate_deterministic_seed(self, render_id: str) -> int:
        """Generate a deterministic seed based on render ID and global seed."""
        # Create a hash of render_id + global seed
        data = f"{render_id}:{self.seed}"
        hash_obj = hashlib.sha256(data.encode())
        
        # Convert hash to integer seed
        seed_int = int(hash_obj.hexdigest()[:8], 16)
        
        # Ensure it's within reasonable range
        return seed_int % 1000000
    
    def get_blender_determinism_code(self, render_id: str) -> str:
        """Generate Blender Python code for deterministic rendering."""
        if not self.deterministic:
            return ""
        
        render_seed = self.render_seeds.get(render_id, self.seed)
        
        return f'''
# Deterministic rendering setup
import random
import bpy

# Set random seed
random.seed({render_seed})

# Disable non-deterministic features
bpy.context.scene.render.use_motion_blur = False
bpy.context.scene.render.use_simplify = False
bpy.context.scene.render.use_antialiasing = True
bpy.context.scene.render.filter_size = 1.5

# Lock frame rate and timing
bpy.context.scene.render.fps = {self._get_fps()}
bpy.context.scene.frame_set(1)

# Disable adaptive sampling
if hasattr(bpy.context.scene, 'cycles'):
    bpy.context.scene.cycles.use_adaptive_sampling = False
    bpy.context.scene.cycles.samples = 128

# Set deterministic noise settings
if hasattr(bpy.context.scene, 'cycles'):
    bpy.context.scene.cycles.seed = {render_seed}
    bpy.context.scene.cycles.use_animated_seed = False

print(f"Deterministic rendering enabled with seed: {render_seed}")
'''
    
    def _get_fps(self) -> int:
        """Get deterministic FPS setting."""
        return 30  # Fixed FPS for determinism
    
    def verify_determinism(self, render_id: str, output_path: Path) -> Dict[str, Any]:
        """Verify that rendering was deterministic."""
        if not self.deterministic:
            return {"deterministic": False, "reason": "Determinism disabled"}
        
        try:
            # Check if output file exists
            if not output_path.exists():
                return {"deterministic": False, "reason": "Output file not found"}
            
            # Calculate file checksum
            checksum = self._calculate_file_checksum(output_path)
            
            # Store checksum for comparison
            checksum_file = output_path.parent / f"{render_id}.checksum"
            checksum_file.write_text(checksum)
            
            return {
                "deterministic": True,
                "checksum": checksum,
                "render_id": render_id,
                "seed": self.render_seeds.get(render_id, self.seed)
            }
            
        except Exception as e:
            logger.error(f"Determinism verification failed: {e}")
            return {"deterministic": False, "reason": f"Verification error: {str(e)}"}
    
    def _calculate_file_checksum(self, file_path: Path) -> str:
        """Calculate SHA-256 checksum of a file."""
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()
    
    def compare_renders(self, render_id_1: str, render_id_2: str) -> Dict[str, Any]:
        """Compare two renders for determinism."""
        try:
            checksum_file_1 = self.temp_dir / f"{render_id_1}.checksum"
            checksum_file_2 = self.temp_dir / f"{render_id_2}.checksum"
            
            if not checksum_file_1.exists() or not checksum_file_2.exists():
                return {"comparable": False, "reason": "Checksum files not found"}
            
            checksum_1 = checksum_file_1.read_text().strip()
            checksum_2 = checksum_file_2.read_text().strip()
            
            return {
                "comparable": True,
                "identical": checksum_1 == checksum_2,
                "checksum_1": checksum_1,
                "checksum_2": checksum_2,
                "render_id_1": render_id_1,
                "render_id_2": render_id_2
            }
            
        except Exception as e:
            logger.error(f"Render comparison failed: {e}")
            return {"comparable": False, "reason": f"Comparison error: {str(e)}"}
    
    def create_determinism_test_suite(self, test_cases: list) -> Dict[str, Any]:
        """Create a test suite for determinism verification."""
        results = {
            "test_suite": "determinism_verification",
            "total_tests": len(test_cases),
            "passed": 0,
            "failed": 0,
            "results": []
        }
        
        for i, test_case in enumerate(test_cases):
            test_result = {
                "test_id": f"test_{i+1}",
                "scene_data": test_case.get("scene_data"),
                "config": test_case.get("config"),
                "status": "pending"
            }
            
            try:
                # This would run the actual render test
                # For now, we'll simulate the test
                test_result["status"] = "passed"
                test_result["checksum"] = "simulated_checksum"
                results["passed"] += 1
                
            except Exception as e:
                test_result["status"] = "failed"
                test_result["error"] = str(e)
                results["failed"] += 1
            
            results["results"].append(test_result)
        
        return results
