"""Quick test of Kennlinienlabor calibration API."""

from spektrafilm_lab import (
    CurveMetadata,
    CharacteristicCurve,
    CurvePoint,
    calibrate_profile,
)

# Example: Ilford HP5 Plus
# Typical curve from datasheet (simulated)
example_curve_points = [
    (0.5, 0.05),    # Base + fog
    (1.0, 0.10),
    (1.5, 0.25),
    (2.0, 0.42),
    (2.5, 0.65),
    (3.0, 0.90),
    (3.5, 1.15),
    (4.0, 1.35),
    (4.5, 1.50),    # Shoulder
]

profile, report = calibrate_profile(
    curve_points=example_curve_points,
    film_name="Ilford HP5 Plus",
    iso=400,
    film_type="bw",
    development_time_min=10.0,
)

print(f"✓ Profile: {profile.name} (ISO {profile.iso})")
print(f"✓ Calibration success: {report.success}")
print(f"✓ RMSE: {report.rmse_density:.4f} D")
print(f"✓ Max deviation: {report.max_deviation_density:.4f} D")
print(f"✓ Points tested: {report.points_tested}")
print(f"✓ Unsertainty: {report.unsertainty_estimate}")
print(f"\nProfile JSON sample:\n{profile.to_json()}")
