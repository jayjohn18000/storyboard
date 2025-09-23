"""Evidence overlay for embedding actual evidence into video content."""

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


class EvidenceType(Enum):
    """Types of evidence that can be overlaid."""
    DOCUMENT = "document"
    PHOTO = "photo"
    VIDEO = "video"
    AUDIO = "audio"
    DIAGRAM = "diagram"
    CHART = "chart"


class EvidenceOverlay:
    """Embeds actual evidence (photos, documents, etc.) as overlays in video content."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the evidence overlay processor."""
        self.config = config
        self.ffmpeg_processor = FFmpegProcessor(config)
        
        # Evidence display styles
        self.display_styles = {
            EvidenceType.DOCUMENT: {
                "ken_burns": True,
                "zoom_factor": 1.2,
                "pan_duration": 3.0,
                "border": True,
                "border_color": "white",
                "border_width": 2
            },
            EvidenceType.PHOTO: {
                "ken_burns": True,
                "zoom_factor": 1.5,
                "pan_duration": 4.0,
                "border": True,
                "border_color": "black",
                "border_width": 1
            },
            EvidenceType.VIDEO: {
                "ken_burns": False,
                "picture_in_picture": True,
                "pip_size": (320, 240),
                "border": True,
                "border_color": "white",
                "border_width": 2
            },
            EvidenceType.AUDIO: {
                "waveform": True,
                "spectrogram": False,
                "color": "blue",
                "height": 100
            },
            EvidenceType.DIAGRAM: {
                "ken_burns": True,
                "zoom_factor": 1.3,
                "pan_duration": 2.0,
                "highlight": True,
                "highlight_color": "yellow"
            },
            EvidenceType.CHART: {
                "ken_burns": True,
                "zoom_factor": 1.4,
                "pan_duration": 3.0,
                "data_highlight": True,
                "highlight_color": "red"
            }
        }
    
    async def embed_evidence(
        self,
        input_path: Path,
        output_path: Path,
        evidence_items: List[Dict[str, Any]],
        synchronization_data: Optional[Dict[str, Any]] = None
    ) -> Path:
        """Embed evidence items into video content."""
        try:
            # Validate evidence items
            validated_items = self._validate_evidence_items(evidence_items)
            
            # Create evidence overlays
            overlays = self._create_evidence_overlays(validated_items, synchronization_data)
            
            # Process video with evidence overlays
            result_path = await self.ffmpeg_processor.process_multiple_overlays(
                input_path=input_path,
                output_path=output_path,
                overlays=overlays
            )
            
            logger.info(f"Embedded {len(validated_items)} evidence items into video")
            return result_path
            
        except Exception as e:
            logger.error(f"Evidence embedding failed: {e}")
            raise RuntimeError(f"Evidence embedding failed: {str(e)}")
    
    def _validate_evidence_items(self, evidence_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate evidence item data structure."""
        validated = []
        
        for item in evidence_items:
            # Check required fields
            required_fields = ["evidence_type", "file_path", "timestamp", "duration"]
            if not all(field in item for field in required_fields):
                logger.warning(f"Evidence item missing required fields: {item}")
                continue
            
            # Validate evidence type
            evidence_type = item["evidence_type"]
            try:
                EvidenceType(evidence_type)
            except ValueError:
                logger.warning(f"Invalid evidence type: {evidence_type}")
                continue
            
            # Validate file path
            file_path = Path(item["file_path"])
            if not file_path.exists():
                logger.warning(f"Evidence file not found: {file_path}")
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
    
    def _create_evidence_overlays(
        self,
        evidence_items: List[Dict[str, Any]],
        synchronization_data: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Create overlay data for evidence items."""
        overlays = []
        
        for item in evidence_items:
            evidence_type = EvidenceType(item["evidence_type"])
            style = self.display_styles[evidence_type]
            
            # Create evidence overlay based on type
            if evidence_type == EvidenceType.DOCUMENT:
                overlay = self._create_document_overlay(item, style)
            elif evidence_type == EvidenceType.PHOTO:
                overlay = self._create_photo_overlay(item, style)
            elif evidence_type == EvidenceType.VIDEO:
                overlay = self._create_video_overlay(item, style)
            elif evidence_type == EvidenceType.AUDIO:
                overlay = self._create_audio_overlay(item, style)
            elif evidence_type == EvidenceType.DIAGRAM:
                overlay = self._create_diagram_overlay(item, style)
            elif evidence_type == EvidenceType.CHART:
                overlay = self._create_chart_overlay(item, style)
            else:
                logger.warning(f"Unknown evidence type: {evidence_type}")
                continue
            
            overlays.append(overlay)
        
        return overlays
    
    def _create_document_overlay(self, item: Dict[str, Any], style: Dict[str, Any]) -> Dict[str, Any]:
        """Create overlay for document evidence."""
        return {
            "type": "document",
            "file_path": item["file_path"],
            "position": item.get("position", (50, 50)),
            "size": item.get("size", (400, 600)),
            "start_time": self._parse_timestamp(item["timestamp"]),
            "duration": item["duration"],
            "ken_burns": style["ken_burns"],
            "zoom_factor": style["zoom_factor"],
            "pan_duration": style["pan_duration"],
            "border": style["border"],
            "border_color": style["border_color"],
            "border_width": style["border_width"],
            "fade_in": item.get("fade_in", 0.5),
            "fade_out": item.get("fade_out", 0.5),
            "highlight_regions": item.get("highlight_regions", []),
            "citation": item.get("citation", "")
        }
    
    def _create_photo_overlay(self, item: Dict[str, Any], style: Dict[str, Any]) -> Dict[str, Any]:
        """Create overlay for photo evidence."""
        return {
            "type": "photo",
            "file_path": item["file_path"],
            "position": item.get("position", (50, 50)),
            "size": item.get("size", (500, 400)),
            "start_time": self._parse_timestamp(item["timestamp"]),
            "duration": item["duration"],
            "ken_burns": style["ken_burns"],
            "zoom_factor": style["zoom_factor"],
            "pan_duration": style["pan_duration"],
            "border": style["border"],
            "border_color": style["border_color"],
            "border_width": style["border_width"],
            "fade_in": item.get("fade_in", 0.5),
            "fade_out": item.get("fade_out", 0.5),
            "annotations": item.get("annotations", []),
            "citation": item.get("citation", "")
        }
    
    def _create_video_overlay(self, item: Dict[str, Any], style: Dict[str, Any]) -> Dict[str, Any]:
        """Create overlay for video evidence."""
        return {
            "type": "video",
            "file_path": item["file_path"],
            "position": item.get("position", (50, 50)),
            "size": style["pip_size"],
            "start_time": self._parse_timestamp(item["timestamp"]),
            "duration": item["duration"],
            "picture_in_picture": style["picture_in_picture"],
            "border": style["border"],
            "border_color": style["border_color"],
            "border_width": style["border_width"],
            "fade_in": item.get("fade_in", 0.5),
            "fade_out": item.get("fade_out", 0.5),
            "synchronization": item.get("synchronization", {}),
            "citation": item.get("citation", "")
        }
    
    def _create_audio_overlay(self, item: Dict[str, Any], style: Dict[str, Any]) -> Dict[str, Any]:
        """Create overlay for audio evidence."""
        return {
            "type": "audio",
            "file_path": item["file_path"],
            "position": item.get("position", (50, 50)),
            "size": (400, style["height"]),
            "start_time": self._parse_timestamp(item["timestamp"]),
            "duration": item["duration"],
            "waveform": style["waveform"],
            "spectrogram": style["spectrogram"],
            "color": style["color"],
            "fade_in": item.get("fade_in", 0.5),
            "fade_out": item.get("fade_out", 0.5),
            "transcript": item.get("transcript", ""),
            "citation": item.get("citation", "")
        }
    
    def _create_diagram_overlay(self, item: Dict[str, Any], style: Dict[str, Any]) -> Dict[str, Any]:
        """Create overlay for diagram evidence."""
        return {
            "type": "diagram",
            "file_path": item["file_path"],
            "position": item.get("position", (50, 50)),
            "size": item.get("size", (600, 400)),
            "start_time": self._parse_timestamp(item["timestamp"]),
            "duration": item["duration"],
            "ken_burns": style["ken_burns"],
            "zoom_factor": style["zoom_factor"],
            "pan_duration": style["pan_duration"],
            "highlight": style["highlight"],
            "highlight_color": style["highlight_color"],
            "fade_in": item.get("fade_in", 0.5),
            "fade_out": item.get("fade_out", 0.5),
            "highlight_regions": item.get("highlight_regions", []),
            "citation": item.get("citation", "")
        }
    
    def _create_chart_overlay(self, item: Dict[str, Any], style: Dict[str, Any]) -> Dict[str, Any]:
        """Create overlay for chart evidence."""
        return {
            "type": "chart",
            "file_path": item["file_path"],
            "position": item.get("position", (50, 50)),
            "size": item.get("size", (500, 400)),
            "start_time": self._parse_timestamp(item["timestamp"]),
            "duration": item["duration"],
            "ken_burns": style["ken_burns"],
            "zoom_factor": style["zoom_factor"],
            "pan_duration": style["pan_duration"],
            "data_highlight": style["data_highlight"],
            "highlight_color": style["highlight_color"],
            "fade_in": item.get("fade_in", 0.5),
            "fade_out": item.get("fade_out", 0.5),
            "data_points": item.get("data_points", []),
            "citation": item.get("citation", "")
        }
    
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
    
    async def create_evidence_timeline(
        self,
        evidence_items: List[Dict[str, Any]],
        video_duration: float
    ) -> Dict[str, Any]:
        """Create a timeline of evidence items for the video."""
        timeline = {
            "total_duration": video_duration,
            "evidence_items": [],
            "coverage": 0.0,
            "evidence_types": {}
        }
        
        # Sort evidence items by timestamp
        sorted_items = sorted(evidence_items, key=lambda x: self._parse_timestamp(x["timestamp"]))
        
        # Count evidence types
        for evidence_type in EvidenceType:
            timeline["evidence_types"][evidence_type.value] = 0
        
        # Calculate coverage
        covered_time = 0.0
        for item in sorted_items:
            start_time = self._parse_timestamp(item["timestamp"])
            end_time = start_time + item["duration"]
            
            # Add evidence item to timeline
            timeline["evidence_items"].append({
                "start_time": start_time,
                "end_time": end_time,
                "duration": item["duration"],
                "evidence_type": item["evidence_type"],
                "file_path": item["file_path"],
                "citation": item.get("citation", ""),
                "description": item.get("description", "")
            })
            
            # Count evidence type
            timeline["evidence_types"][item["evidence_type"]] += 1
            
            covered_time += item["duration"]
        
        # Calculate coverage percentage
        if video_duration > 0:
            timeline["coverage"] = min(covered_time / video_duration, 1.0)
        
        return timeline
    
    async def synchronize_evidence_with_timeline(
        self,
        evidence_items: List[Dict[str, Any]],
        timeline_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Synchronize evidence items with timeline events."""
        synchronized_items = []
        
        for item in evidence_items:
            item_start = self._parse_timestamp(item["timestamp"])
            item_end = item_start + item["duration"]
            
            # Find timeline events that overlap with this evidence item
            overlapping_events = []
            for event in timeline_data.get("events", []):
                event_start = event.get("start_time", 0)
                event_end = event.get("end_time", 0)
                
                # Check for overlap
                if not (item_end <= event_start or item_start >= event_end):
                    overlapping_events.append(event)
            
            # Create synchronized evidence item
            synchronized_item = item.copy()
            synchronized_item["overlapping_events"] = overlapping_events
            synchronized_item["synchronization_score"] = len(overlapping_events)
            
            synchronized_items.append(synchronized_item)
        
        return synchronized_items
    
    async def generate_evidence_report(
        self,
        evidence_items: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate a report on evidence usage in the content."""
        report = {
            "total_evidence_items": len(evidence_items),
            "evidence_type_distribution": {},
            "total_evidence_duration": 0.0,
            "evidence_coverage": 0.0,
            "citations": [],
            "recommendations": []
        }
        
        # Count evidence types and calculate total duration
        for evidence_type in EvidenceType:
            report["evidence_type_distribution"][evidence_type.value] = 0
        
        for item in evidence_items:
            evidence_type = item["evidence_type"]
            report["evidence_type_distribution"][evidence_type] += 1
            report["total_evidence_duration"] += item["duration"]
            
            # Collect citations
            citation = item.get("citation")
            if citation:
                report["citations"].append({
                    "evidence_type": evidence_type,
                    "citation": citation,
                    "timestamp": item["timestamp"],
                    "duration": item["duration"]
                })
        
        # Calculate evidence coverage
        if report["total_evidence_duration"] > 0:
            report["evidence_coverage"] = report["total_evidence_duration"] / len(evidence_items)
        
        # Generate recommendations
        report["recommendations"] = self._generate_evidence_recommendations(report)
        
        return report
    
    def _generate_evidence_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on evidence analysis."""
        recommendations = []
        
        total_items = report["total_evidence_items"]
        total_duration = report["total_evidence_duration"]
        
        # Check evidence distribution
        document_count = report["evidence_type_distribution"].get(EvidenceType.DOCUMENT.value, 0)
        photo_count = report["evidence_type_distribution"].get(EvidenceType.PHOTO.value, 0)
        video_count = report["evidence_type_distribution"].get(EvidenceType.VIDEO.value, 0)
        
        if document_count > total_items * 0.7:
            recommendations.append("Heavy reliance on documents - consider visual evidence")
        
        if photo_count == 0:
            recommendations.append("No photographic evidence - consider adding visual elements")
        
        if video_count == 0:
            recommendations.append("No video evidence - consider motion graphics or animations")
        
        # Check citation coverage
        citations = report["citations"]
        if len(citations) < total_items * 0.8:
            recommendations.append("Some evidence items lack proper citations")
        
        # Check evidence duration
        if total_duration < total_items * 2.0:  # Less than 2 seconds per item on average
            recommendations.append("Evidence display duration may be too short for comprehension")
        
        return recommendations
