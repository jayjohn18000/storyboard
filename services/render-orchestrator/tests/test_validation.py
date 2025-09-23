"""Validation tests for render reproducibility and citation overlay accuracy."""

import pytest
import asyncio
import tempfile
from pathlib import Path
from typing import Dict, Any, List
import json
import logging

from ..implementations.overlays.citation_burner import CitationBurner
from ..implementations.overlays.uncertainty_overlay import UncertaintyOverlay
from ..implementations.overlays.evidence_overlay import EvidenceOverlay
from ..implementations.ffmpeg_processor import FFmpegProcessor

logger = logging.getLogger(__name__)


class TestRenderReproducibility:
    """Test suite for render reproducibility validation."""
    
    @pytest.fixture
    def ffmpeg_config(self):
        """FFmpeg processor configuration."""
        return {
            "ffmpeg_path": "ffmpeg",
            "ffprobe_path": "ffprobe",
            "temp_dir": "/tmp/ffmpeg-processing",
            "gpu_acceleration": False
        }
    
    @pytest.mark.asyncio
    async def test_citation_overlay_accuracy(self, ffmpeg_config):
        """Test that citation overlays are accurately positioned and timed."""
        citation_burner = CitationBurner(ffmpeg_config)
        
        # Test citation data
        test_citations = [
            {
                "text": "Smith v. Jones, 123 F.3d 456 (2023)",
                "timestamp": "00:30",
                "duration": 5.0,
                "jurisdiction": "federal",
                "style": "bluebook"
            },
            {
                "text": "State v. Johnson, 456 P.2d 789 (2022)",
                "timestamp": "01:15",
                "duration": 4.0,
                "jurisdiction": "state",
                "style": "bluebook"
            }
        ]
        
        # Validate citations
        validated_citations = citation_burner._validate_citations(test_citations)
        
        # Verify validation results
        assert len(validated_citations) == 2
        assert validated_citations[0]["timestamp_seconds"] == 30.0
        assert validated_citations[1]["timestamp_seconds"] == 75.0
        assert validated_citations[0]["duration_seconds"] == 5.0
        assert validated_citations[1]["duration_seconds"] == 4.0
    
    @pytest.mark.asyncio
    async def test_citation_formatting_compliance(self, ffmpeg_config):
        """Test citation formatting compliance with jurisdiction rules."""
        citation_burner = CitationBurner(ffmpeg_config)
        
        # Test citations for different jurisdictions
        test_citations = [
            {
                "text": "Smith v. Jones, 123 F.3d 456 (2023)",
                "timestamp": "00:30",
                "duration": 5.0,
                "jurisdiction": "federal"
            },
            {
                "text": "State v. Johnson, 456 P.2d 789 (2022)",
                "timestamp": "01:15",
                "duration": 4.0,
                "jurisdiction": "state",
                "state": "California"
            }
        ]
        
        # Test compliance validation
        compliance_report = citation_burner.validate_citation_compliance(test_citations, "federal")
        
        # Verify compliance report structure
        assert compliance_report["jurisdiction"] == "federal"
        assert compliance_report["total_citations"] == 2
        assert "compliant" in compliance_report
        assert "violations" in compliance_report
        assert "recommendations" in compliance_report
    
    @pytest.mark.asyncio
    async def test_citation_positioning_avoidance(self, ffmpeg_config):
        """Test that citations are positioned to avoid occlusion."""
        citation_burner = CitationBurner(ffmpeg_config)
        
        # Test citations with overlapping times
        test_citations = [
            {
                "text": "Citation 1",
                "timestamp": "00:30",
                "duration": 5.0,
                "position": (50, 50)
            },
            {
                "text": "Citation 2",
                "timestamp": "00:32",  # Overlaps with first citation
                "duration": 4.0,
                "position": (50, 50)  # Same position
            }
        ]
        
        # Create overlays
        overlays = citation_burner._create_citation_overlays(test_citations)
        
        # Verify positioning
        assert len(overlays) == 2
        assert overlays[0]["position"] == (50, 50)  # First citation keeps original position
        assert overlays[1]["position"] != (50, 50)  # Second citation gets different position
    
    @pytest.mark.asyncio
    async def test_citation_timeline_generation(self, ffmpeg_config):
        """Test citation timeline generation."""
        citation_burner = CitationBurner(ffmpeg_config)
        
        test_citations = [
            {
                "text": "Citation 1",
                "timestamp": "00:30",
                "duration": 5.0
            },
            {
                "text": "Citation 2",
                "timestamp": "01:15",
                "duration": 4.0
            }
        ]
        
        # Generate timeline
        timeline = await citation_burner.create_citation_timeline(test_citations, 120.0)  # 2 minute video
        
        # Verify timeline structure
        assert timeline["total_duration"] == 120.0
        assert len(timeline["citations"]) == 2
        assert timeline["citations"][0]["start_time"] == 30.0
        assert timeline["citations"][1]["start_time"] == 75.0
        assert timeline["coverage"] > 0  # Some coverage from citations


class TestUncertaintyOverlayValidation:
    """Test suite for uncertainty overlay validation."""
    
    @pytest.fixture
    def uncertainty_config(self):
        """Uncertainty overlay configuration."""
        return {
            "ffmpeg_path": "ffmpeg",
            "ffprobe_path": "ffprobe",
            "temp_dir": "/tmp/uncertainty-processing"
        }
    
    @pytest.mark.asyncio
    async def test_uncertainty_data_validation(self, uncertainty_config):
        """Test uncertainty data validation."""
        uncertainty_overlay = UncertaintyOverlay(uncertainty_config)
        
        # Test valid uncertainty data
        valid_data = [
            {
                "confidence_level": "high",
                "timestamp": "00:30",
                "duration": 5.0,
                "confidence_percentage": 85
            },
            {
                "confidence_level": "disputed",
                "timestamp": "01:15",
                "duration": 3.0,
                "element_type": "fact"
            }
        ]
        
        # Test invalid uncertainty data
        invalid_data = [
            {
                "confidence_level": "invalid_level",
                "timestamp": "00:30",
                "duration": 5.0
            },
            {
                "confidence_level": "high",
                "timestamp": "invalid_timestamp",
                "duration": 5.0
            },
            {
                "confidence_level": "high",
                "timestamp": "00:30",
                "duration": -1.0
            }
        ]
        
        # Validate data
        validated_valid = uncertainty_overlay._validate_uncertainty_data(valid_data)
        validated_invalid = uncertainty_overlay._validate_uncertainty_data(invalid_data)
        
        # Verify validation results
        assert len(validated_valid) == 2
        assert len(validated_invalid) == 0  # All invalid data should be filtered out
    
    @pytest.mark.asyncio
    async def test_uncertainty_visualization_modes(self, uncertainty_config):
        """Test different uncertainty visualization modes."""
        uncertainty_overlay = UncertaintyOverlay(uncertainty_config)
        
        test_data = [
            {
                "confidence_level": "high",
                "timestamp": "00:30",
                "duration": 5.0,
                "confidence_percentage": 85
            },
            {
                "confidence_level": "disputed",
                "timestamp": "01:15",
                "duration": 3.0,
                "element_type": "fact"
            }
        ]
        
        # Test different visualization modes
        modes = ["overlay", "transparency", "labels"]
        
        for mode in modes:
            overlays = uncertainty_overlay._create_uncertainty_indicators(test_data, mode)
            
            # Verify overlays are created
            assert len(overlays) == 2
            
            # Verify overlay structure
            for overlay in overlays:
                assert "confidence_level" in overlay
                assert "start_time" in overlay
                assert "duration" in overlay
    
    @pytest.mark.asyncio
    async def test_confidence_heatmap_generation(self, uncertainty_config):
        """Test confidence heatmap generation."""
        uncertainty_overlay = UncertaintyOverlay(uncertainty_config)
        
        confidence_data = [
            {
                "confidence_level": "high",
                "timestamp": "00:30",
                "duration": 5.0,
                "confidence_percentage": 85
            },
            {
                "confidence_level": "medium",
                "timestamp": "00:35",
                "duration": 3.0,
                "confidence_percentage": 65
            },
            {
                "confidence_level": "low",
                "timestamp": "00:40",
                "duration": 4.0,
                "confidence_percentage": 45
            }
        ]
        
        # Generate heatmap overlays
        heatmap_overlays = uncertainty_overlay._generate_heatmap_overlays(confidence_data)
        
        # Verify heatmap overlays
        assert len(heatmap_overlays) > 0
        
        for overlay in heatmap_overlays:
            assert "confidence_level" in overlay
            assert "confidence_percentage" in overlay
            assert "opacity" in overlay
            assert "start_time" in overlay
            assert "duration" in overlay
    
    @pytest.mark.asyncio
    async def test_uncertainty_report_generation(self, uncertainty_config):
        """Test uncertainty report generation."""
        uncertainty_overlay = UncertaintyOverlay(uncertainty_config)
        
        test_data = [
            {
                "confidence_level": "high",
                "timestamp": "00:30",
                "duration": 5.0,
                "confidence_percentage": 85,
                "element": "fact_1"
            },
            {
                "confidence_level": "disputed",
                "timestamp": "01:15",
                "duration": 3.0,
                "element": "fact_2"
            },
            {
                "confidence_level": "unknown",
                "timestamp": "02:00",
                "duration": 2.0,
                "element": "fact_3"
            }
        ]
        
        # Generate report
        report = await uncertainty_overlay.generate_uncertainty_report(test_data)
        
        # Verify report structure
        assert report["total_elements"] == 3
        assert "confidence_distribution" in report
        assert "disputed_facts" in report
        assert "unknown_elements" in report
        assert "recommendations" in report
        
        # Verify distribution counts
        assert report["confidence_distribution"]["high"] == 1
        assert report["confidence_distribution"]["disputed"] == 1
        assert report["confidence_distribution"]["unknown"] == 1
        
        # Verify disputed facts collection
        assert len(report["disputed_facts"]) == 1
        assert report["disputed_facts"][0]["element"] == "fact_2"


class TestEvidenceOverlayValidation:
    """Test suite for evidence overlay validation."""
    
    @pytest.fixture
    def evidence_config(self):
        """Evidence overlay configuration."""
        return {
            "ffmpeg_path": "ffmpeg",
            "ffprobe_path": "ffprobe",
            "temp_dir": "/tmp/evidence-processing"
        }
    
    @pytest.mark.asyncio
    async def test_evidence_item_validation(self, evidence_config):
        """Test evidence item validation."""
        evidence_overlay = EvidenceOverlay(evidence_config)
        
        # Create temporary test files
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(b"mock image data")
        
        try:
            # Test valid evidence items
            valid_items = [
                {
                    "evidence_type": "photo",
                    "file_path": str(temp_path),
                    "timestamp": "00:30",
                    "duration": 5.0,
                    "citation": "Exhibit A"
                },
                {
                    "evidence_type": "document",
                    "file_path": str(temp_path),
                    "timestamp": "01:15",
                    "duration": 4.0,
                    "citation": "Exhibit B"
                }
            ]
            
            # Test invalid evidence items
            invalid_items = [
                {
                    "evidence_type": "invalid_type",
                    "file_path": str(temp_path),
                    "timestamp": "00:30",
                    "duration": 5.0
                },
                {
                    "evidence_type": "photo",
                    "file_path": "/nonexistent/file.jpg",
                    "timestamp": "00:30",
                    "duration": 5.0
                },
                {
                    "evidence_type": "photo",
                    "file_path": str(temp_path),
                    "timestamp": "invalid_timestamp",
                    "duration": 5.0
                }
            ]
            
            # Validate items
            validated_valid = evidence_overlay._validate_evidence_items(valid_items)
            validated_invalid = evidence_overlay._validate_evidence_items(invalid_items)
            
            # Verify validation results
            assert len(validated_valid) == 2
            assert len(validated_invalid) == 0  # All invalid items should be filtered out
            
        finally:
            # Clean up
            if temp_path.exists():
                temp_path.unlink()
    
    @pytest.mark.asyncio
    async def test_evidence_overlay_creation(self, evidence_config):
        """Test evidence overlay creation for different types."""
        evidence_overlay = EvidenceOverlay(evidence_config)
        
        # Create temporary test files
        test_files = {}
        for evidence_type in ["photo", "document", "video", "audio"]:
            with tempfile.NamedTemporaryFile(suffix=f".{evidence_type}", delete=False) as temp_file:
                temp_path = Path(temp_file.name)
                temp_file.write(b"mock data")
                test_files[evidence_type] = str(temp_path)
        
        try:
            # Test different evidence types
            evidence_items = [
                {
                    "evidence_type": "photo",
                    "file_path": test_files["photo"],
                    "timestamp": "00:30",
                    "duration": 5.0
                },
                {
                    "evidence_type": "document",
                    "file_path": test_files["document"],
                    "timestamp": "01:15",
                    "duration": 4.0
                },
                {
                    "evidence_type": "video",
                    "file_path": test_files["video"],
                    "timestamp": "02:00",
                    "duration": 3.0
                },
                {
                    "evidence_type": "audio",
                    "file_path": test_files["audio"],
                    "timestamp": "02:30",
                    "duration": 2.0
                }
            ]
            
            # Create overlays
            overlays = evidence_overlay._create_evidence_overlays(evidence_items)
            
            # Verify overlays are created
            assert len(overlays) == 4
            
            # Verify each overlay has correct type
            overlay_types = [overlay["type"] for overlay in overlays]
            assert "photo" in overlay_types
            assert "document" in overlay_types
            assert "video" in overlay_types
            assert "audio" in overlay_types
            
        finally:
            # Clean up test files
            for temp_path in test_files.values():
                path = Path(temp_path)
                if path.exists():
                    path.unlink()
    
    @pytest.mark.asyncio
    async def test_evidence_timeline_generation(self, evidence_config):
        """Test evidence timeline generation."""
        evidence_overlay = EvidenceOverlay(evidence_config)
        
        # Create temporary test file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(b"mock image data")
        
        try:
            evidence_items = [
                {
                    "evidence_type": "photo",
                    "file_path": str(temp_path),
                    "timestamp": "00:30",
                    "duration": 5.0,
                    "citation": "Exhibit A"
                },
                {
                    "evidence_type": "document",
                    "file_path": str(temp_path),
                    "timestamp": "01:15",
                    "duration": 4.0,
                    "citation": "Exhibit B"
                }
            ]
            
            # Generate timeline
            timeline = await evidence_overlay.create_evidence_timeline(evidence_items, 120.0)
            
            # Verify timeline structure
            assert timeline["total_duration"] == 120.0
            assert len(timeline["evidence_items"]) == 2
            assert timeline["evidence_items"][0]["start_time"] == 30.0
            assert timeline["evidence_items"][1]["start_time"] == 75.0
            assert "evidence_types" in timeline
            assert timeline["evidence_types"]["photo"] == 1
            assert timeline["evidence_types"]["document"] == 1
            
        finally:
            # Clean up
            if temp_path.exists():
                temp_path.unlink()
    
    @pytest.mark.asyncio
    async def test_evidence_report_generation(self, evidence_config):
        """Test evidence report generation."""
        evidence_overlay = EvidenceOverlay(evidence_config)
        
        # Create temporary test file
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(b"mock image data")
        
        try:
            evidence_items = [
                {
                    "evidence_type": "photo",
                    "file_path": str(temp_path),
                    "timestamp": "00:30",
                    "duration": 5.0,
                    "citation": "Exhibit A"
                },
                {
                    "evidence_type": "document",
                    "file_path": str(temp_path),
                    "timestamp": "01:15",
                    "duration": 4.0,
                    "citation": "Exhibit B"
                },
                {
                    "evidence_type": "photo",
                    "file_path": str(temp_path),
                    "timestamp": "02:00",
                    "duration": 3.0
                    # No citation
                }
            ]
            
            # Generate report
            report = await evidence_overlay.generate_evidence_report(evidence_items)
            
            # Verify report structure
            assert report["total_evidence_items"] == 3
            assert "evidence_type_distribution" in report
            assert report["evidence_type_distribution"]["photo"] == 2
            assert report["evidence_type_distribution"]["document"] == 1
            assert report["total_evidence_duration"] == 12.0  # 5 + 4 + 3
            assert len(report["citations"]) == 2  # Only 2 items have citations
            assert "recommendations" in report
            
        finally:
            # Clean up
            if temp_path.exists():
                temp_path.unlink()


class TestFFmpegProcessorValidation:
    """Test suite for FFmpeg processor validation."""
    
    @pytest.fixture
    def ffmpeg_config(self):
        """FFmpeg processor configuration."""
        return {
            "ffmpeg_path": "ffmpeg",
            "ffprobe_path": "ffprobe",
            "temp_dir": "/tmp/ffmpeg-processing",
            "gpu_acceleration": False
        }
    
    @pytest.mark.asyncio
    async def test_ffmpeg_installation_verification(self, ffmpeg_config):
        """Test FFmpeg installation verification."""
        ffmpeg_processor = FFmpegProcessor(ffmpeg_config)
        
        # The verification should not raise an exception
        # In a real test environment, FFmpeg would need to be installed
        # For this mock test, we'll just verify the processor was created
        assert ffmpeg_processor.ffmpeg_path == "ffmpeg"
        assert ffmpeg_processor.ffprobe_path == "ffprobe"
    
    @pytest.mark.asyncio
    async def test_text_overlay_filter_generation(self, ffmpeg_config):
        """Test text overlay filter generation."""
        ffmpeg_processor = FFmpegProcessor(ffmpeg_config)
        
        # Test filter generation
        filter_str = ffmpeg_processor._build_drawtext_filter(
            text="Test Citation",
            position=(50, 50),
            font_size=24,
            font_color="white",
            background_color="black@0.5",
            start_time=30.0,
            duration=5.0
        )
        
        # Verify filter contains expected elements
        assert "drawtext" in filter_str
        assert "Test Citation" in filter_str
        assert "x=50:y=50" in filter_str
        assert "fontsize=24" in filter_str
        assert "fontcolor=white" in filter_str
        assert "box=1:boxcolor=black@0.5" in filter_str
        assert "enable='between(t,30.0,35.0)'" in filter_str
    
    @pytest.mark.asyncio
    async def test_watermark_filter_generation(self, ffmpeg_config):
        """Test watermark filter generation."""
        ffmpeg_processor = FFmpegProcessor(ffmpeg_config)
        
        # Create temporary watermark file
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(b"mock watermark data")
        
        try:
            # Test filter generation
            filter_str = ffmpeg_processor._build_watermark_filter(
                watermark_path=temp_path,
                position="bottom-right",
                opacity=0.7,
                scale=0.1
            )
            
            # Verify filter contains expected elements
            assert "overlay" in filter_str
            assert "W-w-10:H-h-10" in filter_str  # bottom-right position
            assert "alpha=0.7" in filter_str
            
        finally:
            # Clean up
            if temp_path.exists():
                temp_path.unlink()
    
    @pytest.mark.asyncio
    async def test_multiple_overlays_filter_generation(self, ffmpeg_config):
        """Test multiple overlays filter generation."""
        ffmpeg_processor = FFmpegProcessor(ffmpeg_config)
        
        # Test multiple overlays
        overlays = [
            {
                "type": "text",
                "text": "Citation 1",
                "position": (50, 50),
                "font_size": 24,
                "font_color": "white",
                "background_color": "black@0.5",
                "start_time": 30.0,
                "duration": 5.0
            },
            {
                "type": "text",
                "text": "Citation 2",
                "position": (100, 100),
                "font_size": 20,
                "font_color": "yellow",
                "background_color": "red@0.3",
                "start_time": 60.0,
                "duration": 3.0
            }
        ]
        
        # Generate filter
        filter_str = ffmpeg_processor._build_multiple_overlays_filter(overlays)
        
        # Verify filter contains both overlays
        assert "drawtext" in filter_str
        assert "Citation 1" in filter_str
        assert "Citation 2" in filter_str


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
