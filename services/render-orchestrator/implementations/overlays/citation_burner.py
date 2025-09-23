"""Citation burner for adding legal citations to video content."""

import logging
import sys
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime, timedelta
import re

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


class CitationBurner:
    """Burns legal citations into video content at specific timestamps."""
    
    def __init__(self, config: Dict[str, Any]):
        """Initialize the citation burner."""
        self.config = config
        self.ffmpeg_processor = FFmpegProcessor(config)
        
        # Citation formatting rules by jurisdiction
        self.jurisdiction_rules = {
            "federal": self._format_federal_citation,
            "state": self._format_state_citation,
            "local": self._format_local_citation
        }
        
        # Default citation styles
        self.citation_styles = {
            "bluebook": self._format_bluebook_citation,
            "alwd": self._format_alwd_citation,
            "custom": self._format_custom_citation
        }
    
    async def burn_citations(
        self,
        input_path: Path,
        output_path: Path,
        citations: List[Dict[str, Any]],
        jurisdiction: str = "federal",
        style: str = "bluebook"
    ) -> Path:
        """Burn citations into video at specified timestamps."""
        try:
            # Validate citations
            validated_citations = self._validate_citations(citations)
            
            # Format citations according to jurisdiction and style
            formatted_citations = self._format_citations(
                validated_citations, jurisdiction, style
            )
            
            # Create overlay data for FFmpeg
            overlays = self._create_citation_overlays(formatted_citations)
            
            # Process video with citations
            result_path = await self.ffmpeg_processor.process_multiple_overlays(
                input_path=input_path,
                output_path=output_path,
                overlays=overlays
            )
            
            logger.info(f"Burned {len(citations)} citations into video")
            return result_path
            
        except Exception as e:
            logger.error(f"Citation burning failed: {e}")
            raise RuntimeError(f"Citation burning failed: {str(e)}")
    
    def _validate_citations(self, citations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate citation data structure."""
        validated = []
        
        for citation in citations:
            # Check required fields
            required_fields = ["text", "timestamp", "duration"]
            if not all(field in citation for field in required_fields):
                logger.warning(f"Citation missing required fields: {citation}")
                continue
            
            # Validate timestamp format
            timestamp = citation["timestamp"]
            if isinstance(timestamp, str):
                try:
                    # Parse timestamp (format: "MM:SS" or "HH:MM:SS")
                    parts = timestamp.split(":")
                    if len(parts) == 2:
                        minutes, seconds = map(int, parts)
                        citation["timestamp_seconds"] = minutes * 60 + seconds
                    elif len(parts) == 3:
                        hours, minutes, seconds = map(int, parts)
                        citation["timestamp_seconds"] = hours * 3600 + minutes * 60 + seconds
                    else:
                        logger.warning(f"Invalid timestamp format: {timestamp}")
                        continue
                except ValueError:
                    logger.warning(f"Invalid timestamp: {timestamp}")
                    continue
            elif isinstance(timestamp, (int, float)):
                citation["timestamp_seconds"] = float(timestamp)
            else:
                logger.warning(f"Invalid timestamp type: {type(timestamp)}")
                continue
            
            # Validate duration
            duration = citation["duration"]
            if isinstance(duration, str):
                try:
                    citation["duration_seconds"] = float(duration)
                except ValueError:
                    logger.warning(f"Invalid duration: {duration}")
                    continue
            elif isinstance(duration, (int, float)):
                citation["duration_seconds"] = float(duration)
            else:
                logger.warning(f"Invalid duration type: {type(duration)}")
                continue
            
            validated.append(citation)
        
        return validated
    
    def _format_citations(
        self,
        citations: List[Dict[str, Any]],
        jurisdiction: str,
        style: str
    ) -> List[Dict[str, Any]]:
        """Format citations according to jurisdiction and style rules."""
        formatted = []
        
        for citation in citations:
            # Get formatter functions
            jurisdiction_formatter = self.jurisdiction_rules.get(jurisdiction)
            style_formatter = self.citation_styles.get(style)
            
            if not jurisdiction_formatter or not style_formatter:
                logger.warning(f"Unknown jurisdiction '{jurisdiction}' or style '{style}'")
                formatted.append(citation)
                continue
            
            # Format citation text
            formatted_text = jurisdiction_formatter(citation)
            formatted_text = style_formatter(formatted_text, citation)
            
            # Create formatted citation
            formatted_citation = citation.copy()
            formatted_citation["formatted_text"] = formatted_text
            formatted_citation["jurisdiction"] = jurisdiction
            formatted_citation["style"] = style
            
            formatted.append(formatted_citation)
        
        return formatted
    
    def _format_federal_citation(self, citation: Dict[str, Any]) -> str:
        """Format citation for federal jurisdiction."""
        text = citation["text"]
        
        # Extract case name, volume, reporter, page
        # This is a simplified parser - in production, use a proper legal citation parser
        case_pattern = r"([A-Z][^,]+),\s*(\d+)\s+([A-Z][^,]+),\s*(\d+)"
        match = re.search(case_pattern, text)
        
        if match:
            case_name, volume, reporter, page = match.groups()
            return f"{case_name}, {volume} {reporter} {page}"
        
        return text
    
    def _format_state_citation(self, citation: Dict[str, Any]) -> str:
        """Format citation for state jurisdiction."""
        text = citation["text"]
        
        # Add state-specific formatting
        state = citation.get("state", "")
        if state:
            return f"{text} ({state})"
        
        return text
    
    def _format_local_citation(self, citation: Dict[str, Any]) -> str:
        """Format citation for local jurisdiction."""
        text = citation["text"]
        
        # Add local court information
        court = citation.get("court", "")
        if court:
            return f"{text} ({court})"
        
        return text
    
    def _format_bluebook_citation(self, text: str, citation: Dict[str, Any]) -> str:
        """Format citation according to Bluebook style."""
        # Bluebook formatting rules
        # This is simplified - full Bluebook implementation would be much more complex
        
        # Italicize case names
        case_name = citation.get("case_name", "")
        if case_name:
            text = text.replace(case_name, f"*{case_name}*")
        
        # Format volume and page numbers
        text = re.sub(r"(\d+)\s+([A-Z][^,]+),\s*(\d+)", r"\1 \2 \3", text)
        
        return text
    
    def _format_alwd_citation(self, text: str, citation: Dict[str, Any]) -> str:
        """Format citation according to ALWD style."""
        # ALWD formatting rules
        # Simplified implementation
        
        # Different formatting for case names
        case_name = citation.get("case_name", "")
        if case_name:
            text = text.replace(case_name, f"**{case_name}**")
        
        return text
    
    def _format_custom_citation(self, text: str, citation: Dict[str, Any]) -> str:
        """Format citation according to custom style."""
        # Custom formatting based on citation data
        custom_format = citation.get("custom_format", "")
        if custom_format:
            return custom_format.format(text=text, **citation)
        
        return text
    
    def _create_citation_overlays(self, citations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Create overlay data for FFmpeg processing."""
        overlays = []
        
        for citation in citations:
            # Determine position to avoid occlusion
            position = self._calculate_optimal_position(citation, overlays)
            
            # Create text overlay
            overlay = {
                "type": "text",
                "text": citation["formatted_text"],
                "position": position,
                "font_size": citation.get("font_size", 20),
                "font_color": citation.get("font_color", "white"),
                "background_color": citation.get("background_color", "black@0.7"),
                "start_time": citation["timestamp_seconds"],
                "duration": citation["duration_seconds"],
                "fade_in": citation.get("fade_in", 0.5),
                "fade_out": citation.get("fade_out", 0.5)
            }
            
            overlays.append(overlay)
        
        return overlays
    
    def _calculate_optimal_position(
        self,
        citation: Dict[str, Any],
        existing_overlays: List[Dict[str, Any]]
    ) -> Tuple[int, int]:
        """Calculate optimal position for citation to avoid occlusion."""
        # Default position
        default_position = citation.get("position", (50, 50))
        
        # Check for conflicts with existing overlays
        citation_start = citation["timestamp_seconds"]
        citation_end = citation_start + citation["duration_seconds"]
        
        conflicting_positions = []
        for overlay in existing_overlays:
            overlay_start = overlay.get("start_time", 0)
            overlay_end = overlay_start + overlay.get("duration", 0)
            
            # Check for time overlap
            if not (citation_end <= overlay_start or citation_start >= overlay_end):
                conflicting_positions.append(overlay.get("position", (0, 0)))
        
        # If no conflicts, use default position
        if not conflicting_positions:
            return default_position
        
        # Find non-conflicting position
        positions = [
            (50, 50),    # Top-left
            (50, 200),   # Middle-left
            (50, 350),   # Bottom-left
            (500, 50),   # Top-right
            (500, 200),  # Middle-right
            (500, 350),  # Bottom-right
        ]
        
        for pos in positions:
            if pos not in conflicting_positions:
                return pos
        
        # If all positions conflict, use default
        return default_position
    
    async def create_citation_timeline(
        self,
        citations: List[Dict[str, Any]],
        video_duration: float
    ) -> Dict[str, Any]:
        """Create a timeline of citations for the video."""
        timeline = {
            "total_duration": video_duration,
            "citations": [],
            "coverage": 0.0
        }
        
        # Sort citations by timestamp
        sorted_citations = sorted(citations, key=lambda x: x["timestamp_seconds"])
        
        # Calculate coverage
        covered_time = 0.0
        for citation in sorted_citations:
            start_time = citation["timestamp_seconds"]
            end_time = start_time + citation["duration_seconds"]
            
            # Add citation to timeline
            timeline["citations"].append({
                "start_time": start_time,
                "end_time": end_time,
                "duration": citation["duration_seconds"],
                "text": citation["formatted_text"],
                "jurisdiction": citation.get("jurisdiction", "unknown"),
                "style": citation.get("style", "unknown")
            })
            
            covered_time += citation["duration_seconds"]
        
        # Calculate coverage percentage
        if video_duration > 0:
            timeline["coverage"] = min(covered_time / video_duration, 1.0)
        
        return timeline
    
    def validate_citation_compliance(
        self,
        citations: List[Dict[str, Any]],
        jurisdiction: str
    ) -> Dict[str, Any]:
        """Validate citations for compliance with jurisdiction rules."""
        compliance_report = {
            "jurisdiction": jurisdiction,
            "total_citations": len(citations),
            "compliant": 0,
            "violations": [],
            "recommendations": []
        }
        
        for i, citation in enumerate(citations):
            violations = []
            
            # Check required fields
            required_fields = ["text", "timestamp", "duration"]
            for field in required_fields:
                if field not in citation:
                    violations.append(f"Missing required field: {field}")
            
            # Check timestamp format
            timestamp = citation.get("timestamp")
            if timestamp and not self._is_valid_timestamp(timestamp):
                violations.append("Invalid timestamp format")
            
            # Check duration
            duration = citation.get("duration")
            if duration and (not isinstance(duration, (int, float)) or duration <= 0):
                violations.append("Invalid duration")
            
            # Jurisdiction-specific checks
            if jurisdiction == "federal":
                violations.extend(self._check_federal_compliance(citation))
            elif jurisdiction == "state":
                violations.extend(self._check_state_compliance(citation))
            
            if violations:
                compliance_report["violations"].append({
                    "citation_index": i,
                    "violations": violations
                })
            else:
                compliance_report["compliant"] += 1
        
        # Generate recommendations
        compliance_report["recommendations"] = self._generate_recommendations(
            compliance_report["violations"]
        )
        
        return compliance_report
    
    def _is_valid_timestamp(self, timestamp: Any) -> bool:
        """Check if timestamp is in valid format."""
        if isinstance(timestamp, (int, float)):
            return timestamp >= 0
        
        if isinstance(timestamp, str):
            try:
                parts = timestamp.split(":")
                if len(parts) == 2:
                    minutes, seconds = map(int, parts)
                    return 0 <= minutes < 60 and 0 <= seconds < 60
                elif len(parts) == 3:
                    hours, minutes, seconds = map(int, parts)
                    return (0 <= hours < 24 and 
                           0 <= minutes < 60 and 
                           0 <= seconds < 60)
            except ValueError:
                pass
        
        return False
    
    def _check_federal_compliance(self, citation: Dict[str, Any]) -> List[str]:
        """Check federal jurisdiction compliance."""
        violations = []
        
        # Check for required federal elements
        text = citation.get("text", "")
        if not re.search(r"\d+\s+[A-Z][^,]+,\s*\d+", text):
            violations.append("Missing federal citation format")
        
        return violations
    
    def _check_state_compliance(self, citation: Dict[str, Any]) -> List[str]:
        """Check state jurisdiction compliance."""
        violations = []
        
        # Check for state-specific requirements
        state = citation.get("state")
        if not state:
            violations.append("Missing state designation")
        
        return violations
    
    def _generate_recommendations(self, violations: List[Dict[str, Any]]) -> List[str]:
        """Generate recommendations based on violations."""
        recommendations = []
        
        if violations:
            recommendations.append("Review citation formatting for compliance")
            recommendations.append("Ensure all required fields are present")
            recommendations.append("Verify timestamp and duration formats")
        
        return recommendations
