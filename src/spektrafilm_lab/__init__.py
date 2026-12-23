"""Spektrafilm Characteristic Curve Laboratory (Kennlinienlabor).

Utilities for extracting characteristic curves from PDF datasheets,
calibrating film/paper profiles, and managing the profile catalog.
"""

from .pdf_parser import extract_curves_from_pdf, CurveMetadata
from .calibrator import calibrate_profile

__all__ = [
    "extract_curves_from_pdf",
    "CurveMetadata",
    "calibrate_profile",
]
