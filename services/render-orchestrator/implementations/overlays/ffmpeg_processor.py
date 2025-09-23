"""FFmpeg-based video post-processing for legal visualization."""

import os
import asyncio
import subprocess
import tempfile
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
import json

logger = logging.getLogger(__name__)


class FFmpegProcessor:
    """FFmpeg-based video processor for adding overlays and effects."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the FFmpeg processor."""
        self.config = config
        self.ffmpeg_path = config.get("ffmpeg_path", "ffmpeg")
        self.ffprobe_path = config.get("ffprobe_path", "ffprobe")
        self.temp_dir = Path(config.get("temp_dir", "/tmp/ffmpeg-processing"))
        self.gpu_acceleration = config.get("gpu_acceleration", False)
        self.gpu_device = config.get("gpu_device", "0")
        
        # Ensure temp directory exists
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Verify FFmpeg installation
        self._verify_ffmpeg_installation()
    
    def _verify_ffmpeg_installation(self):
        """Verify that FFmpeg is installed and accessible."""
        try:
            result = subprocess.run(
                [self.ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode != 0:
                raise RuntimeError(f"FFmpeg installation verification failed: {result.stderr}")
            logger.info(f"FFmpeg verified: {result.stdout.split()[2]}")
        except subprocess.TimeoutExpired:
            raise RuntimeError("FFmpeg installation verification timed out")
        except FileNotFoundError:
            raise RuntimeError(f"FFmpeg not found at path: {self.ffmpeg_path}")
    
    async def add_text_overlay(
        self,
        input_path: Path,
        output_path: Path,
        text: str,
        position: Tuple[int, int] = (50, 50),
        font_size: int = 24,
        font_color: str = "white",
        background_color: str = "black@0.5",
        duration: Optional[float] = None,
        start_time: float = 0.0
    ) -> Path:
        """Add text overlay to video using FFmpeg drawtext filter."""
        try:
            # Build FFmpeg command
            cmd = [
                self.ffmpeg_path,
                "-i", str(input_path),
                "-vf", self._build_drawtext_filter(
                    text=text,
                    position=position,
                    font_size=font_size,
                    font_color=font_color,
                    background_color=background_color,
                    start_time=start_time,
                    duration=duration
                ),
                "-c:a", "copy",  # Copy audio without re-encoding
                "-y",  # Overwrite output file
                str(output_path)
            ]
            
            # Add GPU acceleration if available
            if self.gpu_acceleration:
                cmd.insert(1, "-hwaccel")
                cmd.insert(2, "cuda")
                cmd.insert(3, "-hwaccel_device")
                cmd.insert(4, self.gpu_device)
            
            logger.info(f"Adding text overlay: {text}")
            await self._execute_ffmpeg(cmd)
            
            return output_path
            
        except Exception as e:
            logger.error(f"Text overlay failed: {e}")
            raise RuntimeError(f"Text overlay failed: {str(e)}")
    
    async def add_watermark(
        self,
        input_path: Path,
        output_path: Path,
        watermark_path: Path,
        position: str = "bottom-right",
        opacity: float = 0.7,
        scale: float = 0.1
    ) -> Path:
        """Add watermark to video."""
        try:
            # Build watermark filter
            watermark_filter = self._build_watermark_filter(
                watermark_path=watermark_path,
                position=position,
                opacity=opacity,
                scale=scale
            )
            
            cmd = [
                self.ffmpeg_path,
                "-i", str(input_path),
                "-i", str(watermark_path),
                "-filter_complex", watermark_filter,
                "-c:a", "copy",
                "-y",
                str(output_path)
            ]
            
            logger.info(f"Adding watermark: {watermark_path}")
            await self._execute_ffmpeg(cmd)
            
            return output_path
            
        except Exception as e:
            logger.error(f"Watermark addition failed: {e}")
            raise RuntimeError(f"Watermark addition failed: {str(e)}")
    
    async def add_picture_in_picture(
        self,
        input_path: Path,
        output_path: Path,
        pip_path: Path,
        pip_position: Tuple[int, int] = (50, 50),
        pip_size: Tuple[int, int] = (320, 240),
        start_time: float = 0.0,
        duration: Optional[float] = None
    ) -> Path:
        """Add picture-in-picture overlay."""
        try:
            # Build PIP filter
            pip_filter = self._build_pip_filter(
                pip_position=pip_position,
                pip_size=pip_size,
                start_time=start_time,
                duration=duration
            )
            
            cmd = [
                self.ffmpeg_path,
                "-i", str(input_path),
                "-i", str(pip_path),
                "-filter_complex", pip_filter,
                "-c:a", "copy",
                "-y",
                str(output_path)
            ]
            
            logger.info(f"Adding picture-in-picture: {pip_path}")
            await self._execute_ffmpeg(cmd)
            
            return output_path
            
        except Exception as e:
            logger.error(f"Picture-in-picture addition failed: {e}")
            raise RuntimeError(f"Picture-in-picture addition failed: {str(e)}")
    
    async def process_multiple_overlays(
        self,
        input_path: Path,
        output_path: Path,
        overlays: List[Dict[str, Any]]
    ) -> Path:
        """Process multiple overlays in a single FFmpeg command."""
        try:
            # Build complex filter for multiple overlays
            filter_complex = self._build_multiple_overlays_filter(overlays)
            
            cmd = [
                self.ffmpeg_path,
                "-i", str(input_path)
            ]
            
            # Add input files for overlays
            for overlay in overlays:
                if overlay.get("type") == "image" and "path" in overlay:
                    cmd.extend(["-i", str(overlay["path"])])
            
            cmd.extend([
                "-filter_complex", filter_complex,
                "-c:a", "copy",
                "-y",
                str(output_path)
            ])
            
            logger.info(f"Processing {len(overlays)} overlays")
            await self._execute_ffmpeg(cmd)
            
            return output_path
            
        except Exception as e:
            logger.error(f"Multiple overlays processing failed: {e}")
            raise RuntimeError(f"Multiple overlays processing failed: {str(e)}")
    
    def _build_drawtext_filter(
        self,
        text: str,
        position: Tuple[int, int],
        font_size: int,
        font_color: str,
        background_color: str,
        start_time: float,
        duration: Optional[float]
    ) -> str:
        """Build FFmpeg drawtext filter string."""
        x, y = position
        
        # Escape text for FFmpeg
        escaped_text = text.replace("'", "\\'").replace(":", "\\:")
        
        filter_parts = [
            f"drawtext=text='{escaped_text}'",
            f"x={x}:y={y}",
            f"fontsize={font_size}",
            f"fontcolor={font_color}",
            f"box=1:boxcolor={background_color}",
            f"enable='between(t,{start_time},{start_time + (duration or 999)})'"
        ]
        
        return ":".join(filter_parts)
    
    def _build_watermark_filter(
        self,
        watermark_path: Path,
        position: str,
        opacity: float,
        scale: float
    ) -> str:
        """Build watermark filter string."""
        position_map = {
            "top-left": "10:10",
            "top-right": "W-w-10:10",
            "bottom-left": "10:H-h-10",
            "bottom-right": "W-w-10:H-h-10",
            "center": "W/2-w/2:H/2-h/2"
        }
        
        pos = position_map.get(position, "W-w-10:H-h-10")
        
        return f"[1:v]scale=iw*{scale}:ih*{scale}[wm];[0:v][wm]overlay={pos}:format=auto:alpha={opacity}"
    
    def _build_pip_filter(
        self,
        pip_position: Tuple[int, int],
        pip_size: Tuple[int, int],
        start_time: float,
        duration: Optional[float]
    ) -> str:
        """Build picture-in-picture filter string."""
        x, y = pip_position
        w, h = pip_size
        
        enable_expr = f"between(t,{start_time},{start_time + (duration or 999)})"
        
        return f"[1:v]scale={w}:{h}[pip];[0:v][pip]overlay={x}:{y}:enable='{enable_expr}'"
    
    def _build_multiple_overlays_filter(self, overlays: List[Dict[str, Any]]) -> str:
        """Build filter for multiple overlays."""
        filters = []
        input_count = 1  # Start from second input (first is main video)
        
        for i, overlay in enumerate(overlays):
            overlay_type = overlay.get("type")
            
            if overlay_type == "text":
                filters.append(self._build_drawtext_filter(
                    text=overlay["text"],
                    position=overlay.get("position", (50, 50)),
                    font_size=overlay.get("font_size", 24),
                    font_color=overlay.get("font_color", "white"),
                    background_color=overlay.get("background_color", "black@0.5"),
                    start_time=overlay.get("start_time", 0.0),
                    duration=overlay.get("duration")
                ))
            
            elif overlay_type == "image":
                filters.append(f"[{input_count}:v]overlay={overlay.get('position', '50:50')}")
                input_count += 1
        
        return ";".join(filters)
    
    async def _execute_ffmpeg(self, cmd: List[str]) -> None:
        """Execute FFmpeg command with proper error handling."""
        try:
            logger.debug(f"Executing FFmpeg: {' '.join(cmd)}")
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=3600  # 1 hour timeout
            )
            
            if process.returncode != 0:
                error_msg = stderr.decode() if stderr else "Unknown error"
                raise RuntimeError(f"FFmpeg execution failed: {error_msg}")
            
            logger.info("FFmpeg execution completed successfully")
            
        except asyncio.TimeoutError:
            raise RuntimeError("FFmpeg execution timed out")
        except Exception as e:
            raise RuntimeError(f"FFmpeg execution failed: {str(e)}")
    
    async def get_video_info(self, video_path: Path) -> Dict[str, Any]:
        """Get video information using ffprobe."""
        try:
            cmd = [
                self.ffprobe_path,
                "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                "-show_streams",
                str(video_path)
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise RuntimeError(f"ffprobe failed: {stderr.decode()}")
            
            return json.loads(stdout.decode())
            
        except Exception as e:
            logger.error(f"Failed to get video info: {e}")
            raise RuntimeError(f"Failed to get video info: {str(e)}")
    
    async def validate_output(self, output_path: Path) -> bool:
        """Validate that the output video was created successfully."""
        try:
            if not output_path.exists():
                return False
            
            # Check file size
            if output_path.stat().st_size == 0:
                return False
            
            # Try to get video info
            info = await self.get_video_info(output_path)
            
            # Check if video stream exists
            video_streams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
            return len(video_streams) > 0
            
        except Exception as e:
            logger.error(f"Output validation failed: {e}")
            return False
