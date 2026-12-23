"""PDF Datasheet Parser for Film Characteristic Curves.

Extracts characteristic (sensitometric) curves from PDF datasheets
using PyMuPDF and image processing. Supports:
- Vector paths in PDFs (extracted via draw commands)
- Rasterized curves (rendered at high DPI, axis calibration, segmentation)

Returns:
- Curve points: (log_H, density) or (log_lux_s, density)
- Metadata: Film name, ISO, type, developer, measurement source
- Verification: Overlay diagnostics, unsertainties, axis types
"""

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import logging

import numpy as np
from pydantic import BaseModel, Field

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

logger = logging.getLogger(__name__)


@dataclass
class CurvePoint:
    """Single point on a characteristic curve."""
    log_h: float
    density: float


class CurveMetadata(BaseModel):
    """Metadata extracted or provided for a characteristic curve."""
    film_name: str = Field(..., description="Film product name, e.g. 'Ilford HP5 Plus'")
    iso: Optional[int] = Field(None, description="Film ISO/ASA speed")
    film_type: Optional[str] = Field(None, description="Film type: 'bw', 'color_negative', 'color_slide', 'motion_picture'")
    format_name: Optional[str] = Field(None, description="Format: '35mm', '120', '4x5' etc.")
    
    # Measurement conditions
    developer: Optional[str] = Field(None, description="Developer name and dilution, e.g. 'ILFOTEC HC 1+31'")
    development_time_min: Optional[float] = Field(None, description="Development time in minutes")
    development_temp_c: Optional[float] = Field(None, description="Development temperature in Celsius")
    
    # Densitometry source
    measurement_standard: Optional[str] = Field(None, description="Measurement standard: 'Status M' (visual), 'ISO', etc.")
    illuminant: Optional[str] = Field(None, description="Light source for measurement, e.g. 'tungsten 2856K'")
    
    # Curve properties
    axis_type: str = Field("log_H_lux_s", description="Axis type: 'log_H_lux_s' (default), 'relative_log_H', 'linear_H'")
    dmin: Optional[float] = Field(None, description="Minimum density (fog)")
    dmax: Optional[float] = Field(None, description="Maximum density")
    
    # Grain reference (if available)
    rms_grain_value: Optional[float] = Field(None, description="RMS grain value")
    rms_grain_aperture_um: Optional[float] = Field(None, description="Measurement aperture for RMS grain (µm)")
    rms_grain_net_density: Optional[float] = Field(None, description="Measurement net density for RMS")
    
    # Provenance
    source_document: str = Field(..., description="Source: filename, URL, page number")
    extraction_method: str = Field(..., description="'manual' or 'auto_pdf'")
    unsertainty_density: Optional[float] = Field(None, description="Estimated unsertainty in density units")
    unsertainty_logh: Optional[float] = Field(None, description="Estimated unsertainty in log(H)")
    notes: Optional[str] = Field(None, description="Extraction notes, caveats, manual adjustments")


class CharacteristicCurve(BaseModel):
    """Complete characteristic curve with metadata."""
    metadata: CurveMetadata
    points: list[CurvePoint] = Field(default_factory=list, description="Sorted (log_h, density) points")
    channel: Optional[str] = Field(None, description="For color film: 'R', 'G', 'B' or None for BW")
    
    class Config:
        arbitrary_types_allowed = True
    
    def to_csv_lines(self) -> list[str]:
        """Export curve as CSV lines (header + data)."""
        lines = ["log_h,density"]
        for pt in self.points:
            lines.append(f"{pt.log_h:.6f},{pt.density:.6f}")
        return lines
    
    def is_valid(self) -> tuple[bool, str]:
        """Validate curve properties."""
        if len(self.points) < 3:
            return False, "Less than 3 points"
        
        # Check monotonic
        densities = [p.density for p in self.points]
        if not all(densities[i] <= densities[i+1] for i in range(len(densities)-1)):
            return False, "Density not monotonically increasing"
        
        # Check reasonable range
        d_range = densities[-1] - densities[0]
        if d_range < 0.5:
            return False, f"Density range too small: {d_range:.2f}"
        
        return True, "OK"


def extract_curves_from_pdf(
    pdf_path: str | Path,
    page_numbers: Optional[list[int]] = None,
    dpi: int = 300,
    auto_detect_axes: bool = True,
) -> list[CharacteristicCurve]:
    """Extract characteristic curves from a PDF datasheet.
    
    Args:
        pdf_path: Path to PDF file
        page_numbers: List of 0-based page indices to process (None = all)
        dpi: DPI for rasterization of PDF (>= 300 recommended)
        auto_detect_axes: Attempt to detect and calibrate axes automatically
    
    Returns:
        List of CharacteristicCurve objects (may be empty if extraction fails)
    
    Raises:
        FileNotFoundError: If PDF not found
        ImportError: If PyMuPDF not installed
    """
    if fitz is None:
        raise ImportError("PyMuPDF required: pip install PyMuPDF")
    
    pdf_path = Path(pdf_path)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    
    logger.info(f"Extracting curves from {pdf_path.name} at {dpi} dpi")
    
    try:
        doc = fitz.open(pdf_path)
    except Exception as e:
        logger.error(f"Failed to open PDF: {e}")
        return []
    
    all_curves = []
    pages_to_process = page_numbers or range(len(doc))
    
    for page_idx in pages_to_process:
        if page_idx < 0 or page_idx >= len(doc):
            logger.warning(f"Page {page_idx} out of range (doc has {len(doc)} pages)")
            continue
        
        page = doc[page_idx]
        logger.debug(f"Processing page {page_idx + 1}")
        
        # Try to extract from vector graphics first
        curves = _extract_vector_curves(page)
        if curves:
            logger.info(f"  → Extracted {len(curves)} vector curves")
            all_curves.extend(curves)
        
        # Then try rasterized extraction
        image_curves = _extract_rasterized_curves(page, dpi)
        if image_curves:
            logger.info(f"  → Extracted {len(image_curves)} rasterized curves")
            all_curves.extend(image_curves)
    
    doc.close()
    
    # Set extraction metadata
    for curve in all_curves:
        curve.metadata.source_document = str(pdf_path.name)
        curve.metadata.extraction_method = "auto_pdf"
    
    logger.info(f"Extraction complete: {len(all_curves)} curves total")
    return all_curves


def _extract_vector_curves(page) -> list[CharacteristicCurve]:
    """Extract curves from vector paths in PDF page.
    
    Looks for drawn paths that likely represent curves (long, continuous paths).
    This is fragile and film-datasheet-specific.
    
    Returns:
        List of extracted curves (usually empty for typical PDFs)
    """
    curves = []
    # TODO: Implement vector path extraction using page.get_drawings()
    # This requires detailed path analysis and is format-dependent.
    return curves


def _extract_rasterized_curves(page, dpi: int = 300) -> list[CharacteristicCurve]:
    """Extract curves from rasterized PDF page image.
    
    1. Render page to image at high DPI
    2. Detect axes and calibrate coordinates
    3. Find dark pixels (curve)
    4. Segment into individual curves
    5. Extract points via edge detection
    
    Returns:
        List of extracted curves
    """
    curves = []
    
    try:
        # Render page to image
        mat = fitz.Matrix(dpi / 72.0, dpi / 72.0)  # Convert from 72dpi to target dpi
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_data = pix.tobytes("ppm")
        
        # Load as numpy array (ppm format: "P6" header + RGB bytes)
        # This is a simplified approach; real code would use PIL or imread
        logger.debug(f"Rendered page {page.number} to {pix.width}x{pix.height} @ {dpi} dpi")
        
        # TODO: Implement axis detection, curve tracing, point extraction
        # This requires:
        # - Axis tick detection (use OCR or manual bounds)
        # - Log/linear scale calibration
        # - Curve pixel-tracing (skeleton → points)
        # - Filtering for actual curves vs. noise
        
    except Exception as e:
        logger.warning(f"Rasterized extraction failed: {e}")
    
    return curves


# Placeholder: real implementation would include full extraction pipeline.
# For MVP, we'll support manual CSV import and manual curve editing in UI.
