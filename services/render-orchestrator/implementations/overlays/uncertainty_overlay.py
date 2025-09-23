"""Uncertainty overlay for visualizing confidence levels and disputed facts."""

import logging
import sys
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from enum import Enum
import json

# Add the current directory to sys.path for local imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

try:
    from ffmpeg_processor import FFmpegProcessor
except ImportError:
    # Fallback for standalone testing
    class FFmpegProcessor:
        def __init__(self, config):
            self.config = config

logger = logging.getLogger(__name__)


class UncertaintyLevel(Enum):
    """Uncertainty levels for visualization."""
    HIGH_CONFIDENCE = "high"
    MEDIUM_CONFIDENCE = "medium"
    LOW_CONFIDENCE = "low"
    DISPUTED = "disputed"
    UNKNOWN = "unknown"


class UncertaintyOverlay:
    """Adds uncertainty indicators and confidence visualizations to video content."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the uncertainty overlay processor."""
        self.config = config
        self.ffmpeg_processor = FFmpegProcessor(config)
        
        # Uncertainty visualization styles
        self.visualization_styles = {
            UncertaintyLevel.HIGH_CONFIDENCE: {
                "color": "green",
                "opacity": 0.3,
                "border": "solid",
                "border_color": "green",
                "border_width": 2
            },
            UncertaintyLevel.MEDIUM_CONFIDENCE: {
                "color": "yellow",
                "opacity": 0.4,
                "border": "dashed",
                "border_color": "yellow",
                "border_width": 2
            },
            UncertaintyLevel.LOW_CONFIDENCE: {
                "color": "orange",
                "opacity": 0.5,
                "border": "dotted",
                "border_color": "orange",
                "border_width": 2
            },
            UncertaintyLevel.DISPUTED: {
                "color": "red",
                "opacity": 0.6,
                "border": "dashed",
                "border_color": "red",
                "border_width": 3
            },
            UncertaintyLevel.UNKNOWN: {
                "color": "gray",
                "opacity": 0.7,
                "border": "dotted",
                "border_color": "gray",
                "border_width": 1
            }
        }
    
    async def add_uncertainty_indicators(
        self,
        input_path: Path,
        output_path: Path,
        uncertainty_data: List[Dict[str, Any]],
        visualization_mode: str = "overlay"
    ) -> Path:
        """Add uncertainty indicators to video content."""
        try:
            # Validate uncertainty data
            validated_data = self._validate_uncertainty_data(uncertainty_data)
            
            # Create overlays based on visualization mode
            if visualization_mode == "overlay":
                overlays = self._create_overlay_indicators(validated_data)
            elif visualization_mode == "transparency":
                overlays = self._create_transparency_indicators(validated_data)
            elif visualization_mode == "labels":
                overlays = self._create_label_indicators(validated_data)
            else:
                raise ValueError(f"Unknown visualization mode: {visualization_mode}")
            
            # Process video with uncertainty indicators
            result_path = await self.ffmpeg_processor.process_multiple_overlays(
                input_path=input_path,
                output_path=output_path,
                overlays=overlays
            )
            
            logger.info(f"Added uncertainty indicators for {len(validated_data)} elements")
            return result_path
            
        except Exception as e:
            logger.error(f"Uncertainty overlay failed: {e}")
            raise RuntimeError(f"Uncertainty overlay failed: {str(e)}")
    
    def _validate_uncertainty_data(self, uncertainty_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate uncertainty data structure."""
        validated = []
        
        for item in uncertainty_data:
            # Check required fields
            required_fields = ["confidence_level", "timestamp", "duration"]
            if not all(field in item for field in required_fields):
                logger.warning(f"Uncertainty item missing required fields: {item}")
                continue
            
            # Validate confidence level
            confidence_level = item["confidence_level"]
            try:
                UncertaintyLevel(confidence_level)
            except ValueError:
                logger.warning(f"Invalid confidence level: {confidence_level}")
                continue
            
            # Validate timestamp and duration
            if not self._is_valid_timestamp(item["timestamp"]):
                logger.warning(f"Invalid timestamp: {item['timestamp']}")
                continue
            
            if not isinstance(item["duration"], (int, float)) or item["duration"] <= 0:
                logger.warning(f"Invalid duration: {item['duration']}")
                continue
            
            validated.append(item)
        
        return validated
    
    def _create_overlay_indicators(self, uncertainty_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create overlay indicators for uncertainty visualization."""
        overlays = []
        
        for item in uncertainty_data:
            confidence_level = UncertaintyLevel(item["confidence_level"])
            style = self.visualization_styles[confidence_level]
            
            # Create uncertainty indicator overlay
            overlay = {
                "type": "uncertainty_indicator",
                "confidence_level": confidence_level.value,
                "position": item.get("position", (50, 50)),
                "size": item.get("size", (100, 50)),
                "color": style["color"],
                "opacity": style["opacity"],
                "border": style["border"],
                "border_color": style["border_color"],
                "border_width": style["border_width"],
                "start_time": self._parse_timestamp(item["timestamp"]),
                "duration": item["duration"],
                "text": self._generate_uncertainty_text(item),
                "fade_in": item.get("fade_in", 0.5),
                "fade_out": item.get("fade_out", 0.5)
            }
            
            overlays.append(overlay)
        
        return overlays
    
    def _create_transparency_indicators(self, uncertainty_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create transparency-based uncertainty indicators."""
        overlays = []
        
        for item in uncertainty_data:
            confidence_level = UncertaintyLevel(item["confidence_level"])
            style = self.visualization_styles[confidence_level]
            
            # Calculate transparency based on confidence
            transparency = self._calculate_transparency(confidence_level)
            
            overlay = {
                "type": "transparency_overlay",
                "confidence_level": confidence_level.value,
                "position": item.get("position", (0, 0)),
                "size": item.get("size", (1920, 1080)),  # Full screen
                "opacity": transparency,
                "color": style["color"],
                "start_time": self._parse_timestamp(item["timestamp"]),
                "duration": item["duration"],
                "blend_mode": "multiply"
            }
            
            overlays.append(overlay)
        
        return overlays
    
    def _create_label_indicators(self, uncertainty_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create text label indicators for uncertainty."""
        overlays = []
        
        for item in uncertainty_data:
            confidence_level = UncertaintyLevel(item["confidence_level"])
            style = self.visualization_styles[confidence_level]
            
            # Generate uncertainty label text
            label_text = self._generate_uncertainty_label(item)
            
            overlay = {
                "type": "text",
                "text": label_text,
                "position": item.get("position", (50, 50)),
                "font_size": item.get("font_size", 18),
                "font_color": style["border_color"],
                "background_color": f"{style['color']}@{style['opacity']}",
                "start_time": self._parse_timestamp(item["timestamp"]),
                "duration": item["duration"],
                "border": True,
                "border_color": style["border_color"],
                "border_width": style["border_width"]
            }
            
            overlays.append(overlay)
        
        return overlays
    
    def _generate_uncertainty_text(self, item: Dict[str, Any]) -> str:
        """Generate text for uncertainty indicator."""
        confidence_level = item["confidence_level"]
        confidence_percentage = item.get("confidence_percentage")
        
        if confidence_percentage is not None:
            return f"{confidence_level.upper()}: {confidence_percentage}%"
        else:
            return f"{confidence_level.upper()}"
    
    def _generate_uncertainty_label(self, item: Dict[str, Any]) -> str:
        """Generate label text for uncertainty indicator."""
        confidence_level = item["confidence_level"]
        element_type = item.get("element_type", "fact")
        
        # Generate appropriate label based on confidence level
        if confidence_level == UncertaintyLevel.DISPUTED.value:
            return f"ALLEGED {element_type.upper()}"
        elif confidence_level == UncertaintyLevel.UNKNOWN.value:
            return f"UNKNOWN {element_type.upper()}"
        else:
            confidence_percentage = item.get("confidence_percentage")
            if confidence_percentage:
                return f"{confidence_level.upper()} CONFIDENCE: {confidence_percentage}%"
            else:
                return f"{confidence_level.upper()} CONFIDENCE"
    
    def _calculate_transparency(self, confidence_level: UncertaintyLevel) -> float:
        """Calculate transparency value based on confidence level."""
        transparency_map = {
            UncertaintyLevel.HIGH_CONFIDENCE: 0.1,
            UncertaintyLevel.MEDIUM_CONFIDENCE: 0.3,
            UncertaintyLevel.LOW_CONFIDENCE: 0.5,
            UncertaintyLevel.DISPUTED: 0.7,
            UncertaintyLevel.UNKNOWN: 0.9
        }
        
        return transparency_map.get(confidence_level, 0.5)
    
    def _parse_timestamp(self, timestamp: Any) -> float:
        """Parse timestamp to seconds."""
        if isinstance(timestamp, (int, float)):
            return float(timestamp)
        
        if isinstance(timestamp, str):
            try:
                parts = timestamp.split(":")
                if len(parts) == 2:
                    minutes, seconds = map(int, parts)
                    return minutes * 60 + seconds
                elif len(parts) == 3:
                    hours, minutes, seconds = map(int, parts)
                    return hours * 3600 + minutes * 60 + seconds
            except ValueError:
                pass
        
        return 0.0
    
    def _is_valid_timestamp(self, timestamp: Any) -> bool:
        """Check if timestamp is valid."""
        try:
            self._parse_timestamp(timestamp)
            return True
        except (ValueError, TypeError):
            return False
    
    async def create_confidence_heatmap(
        self,
        input_path: Path,
        output_path: Path,
        confidence_data: List[Dict[str, Any]]
    ) -> Path:
        """Create a confidence heatmap overlay."""
        try:
            # Generate heatmap data
            heatmap_overlays = self._generate_heatmap_overlays(confidence_data)
            
            # Process video with heatmap
            result_path = await self.ffmpeg_processor.process_multiple_overlays(
                input_path=input_path,
                output_path=output_path,
                overlays=heatmap_overlays
            )
            
            logger.info("Created confidence heatmap overlay")
            return result_path
            
        except Exception as e:
            logger.error(f"Heatmap creation failed: {e}")
            raise RuntimeError(f"Heatmap creation failed: {str(e)}")
    
    def _generate_heatmap_overlays(self, confidence_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate heatmap overlay data."""
        overlays = []
        
        # Group data by time intervals
        time_intervals = self._group_by_time_intervals(confidence_data)
        
        for interval, data_points in time_intervals.items():
            # Calculate average confidence for this interval
            avg_confidence = sum(point["confidence_percentage"] for point in data_points) / len(data_points)
            
            # Create heatmap overlay for this interval
            overlay = {
                "type": "heatmap",
                "confidence_level": self._confidence_to_level(avg_confidence),
                "confidence_percentage": avg_confidence,
                "position": (0, 0),  # Full screen
                "size": (1920, 1080),
                "opacity": self._confidence_to_opacity(avg_confidence),
                "start_time": interval[0],
                "duration": interval[1] - interval[0],
                "gradient": True,
                "color_map": "confidence"
            }
            
            overlays.append(overlay)
        
        return overlays
    
    def _group_by_time_intervals(self, confidence_data: List[Dict[str, Any]]) -> Dict[Tuple[float, float], List[Dict[str, Any]]]:
        """Group confidence data by time intervals."""
        intervals = {}
        
        for point in confidence_data:
            start_time = self._parse_timestamp(point["timestamp"])
            duration = point["duration"]
            end_time = start_time + duration
            
            interval_key = (start_time, end_time)
            if interval_key not in intervals:
                intervals[interval_key] = []
            
            intervals[interval_key].append(point)
        
        return intervals
    
    def _confidence_to_level(self, confidence_percentage: float) -> str:
        """Convert confidence percentage to uncertainty level."""
        if confidence_percentage >= 80:
            return UncertaintyLevel.HIGH_CONFIDENCE.value
        elif confidence_percentage >= 60:
            return UncertaintyLevel.MEDIUM_CONFIDENCE.value
        elif confidence_percentage >= 40:
            return UncertaintyLevel.LOW_CONFIDENCE.value
        elif confidence_percentage >= 20:
            return UncertaintyLevel.DISPUTED.value
        else:
            return UncertaintyLevel.UNKNOWN.value
    
    def _confidence_to_opacity(self, confidence_percentage: float) -> float:
        """Convert confidence percentage to opacity value."""
        # Higher confidence = lower opacity (less visual interference)
        return max(0.1, 1.0 - (confidence_percentage / 100.0))
    
    async def generate_uncertainty_report(
        self,
        uncertainty_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate a report on uncertainty levels in the content."""
        report = {
            "total_elements": len(uncertainty_data),
            "confidence_distribution": {},
            "disputed_facts": [],
            "unknown_elements": [],
            "recommendations": []
        }
        
        # Count confidence levels
        for level in UncertaintyLevel:
            report["confidence_distribution"][level.value] = 0
        
        for item in uncertainty_data:
            confidence_level = item["confidence_level"]
            report["confidence_distribution"][confidence_level] += 1
            
            # Collect disputed facts
            if confidence_level == UncertaintyLevel.DISPUTED.value:
                report["disputed_facts"].append({
                    "element": item.get("element", "unknown"),
                    "timestamp": item["timestamp"],
                    "description": item.get("description", "")
                })
            
            # Collect unknown elements
            elif confidence_level == UncertaintyLevel.UNKNOWN.value:
                report["unknown_elements"].append({
                    "element": item.get("element", "unknown"),
                    "timestamp": item["timestamp"],
                    "description": item.get("description", "")
                })
        
        # Generate recommendations
        report["recommendations"] = self._generate_uncertainty_recommendations(report)
        
        return report
    
    def _generate_uncertainty_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on uncertainty analysis."""
        recommendations = []
        
        disputed_count = report["confidence_distribution"].get(UncertaintyLevel.DISPUTED.value, 0)
        unknown_count = report["confidence_distribution"].get(UncertaintyLevel.UNKNOWN.value, 0)
        total_count = report["total_elements"]
        
        if disputed_count > total_count * 0.3:
            recommendations.append("High number of disputed facts - consider additional evidence")
        
        if unknown_count > total_count * 0.2:
            recommendations.append("Significant unknown elements - review evidence completeness")
        
        if disputed_count + unknown_count > total_count * 0.5:
            recommendations.append("Major uncertainty in content - consider case strength")
        
        return recommendations
