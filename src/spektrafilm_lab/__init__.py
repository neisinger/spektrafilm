"""Spektrafilm Characteristic Curve Laboratory (Kennlinienlabor).

Utilities for extracting characteristic curves from PDF datasheets,
calibrating film/paper profiles, and managing the profile catalog.
"""

from .pdf_parser import (
    extract_curves_from_pdf,
    CurveMetadata,
    CharacteristicCurve,
    CurvePoint,
)
from .calibrator import calibrate_profile, CalibratedProfile, CalibrationReport

__all__ = [
    "extract_curves_from_pdf",
    "CurveMetadata",
    "CharacteristicCurve",
    "CurvePoint",
    "calibrate_profile",
    "CalibratedProfile",
    "CalibrationReport",
]
