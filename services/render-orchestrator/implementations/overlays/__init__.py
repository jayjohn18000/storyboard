"""Video post-processing overlays for legal visualization."""

from .ffmpeg_processor import FFmpegProcessor
from .citation_burner import CitationBurner
from .uncertainty_overlay import UncertaintyOverlay
from .evidence_overlay import EvidenceOverlay

__all__ = ["FFmpegProcessor", "CitationBurner", "UncertaintyOverlay", "EvidenceOverlay"]
