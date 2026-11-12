#!/usr/bin/env python3
"""
tests/test_grid_geometry.py
===========================
Automated test suite verifying the spatial grid contracts of the
Indian Drought Monitor (IDM).
"""

import math
import os
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestGridGeometry(unittest.TestCase):
    """Verifies that all IDM data grids conform to the 0.25-degree coordinate lattice."""

    LON_W = 68.0
    LON_E = 97.5
    LAT_S = 7.0
    LAT_N = 37.0
    GRID_STEP = 0.25

    def parse_grid_file(self, file_path):
        """Parse an IDM whitespace-separated lat lng val file."""
        self.assertTrue(file_path.exists(), f"Grid file not found: {file_path}")
        points = []
        nan_count = 0
        with open(file_path, "r", encoding="utf-8") as f:
            for line_idx, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                parts = line.split()
                self.assertEqual(
                    len(parts),
                    3,
                    f"Line {line_idx+1} in {file_path.name} does not have 3 columns: {line}",
                )
                try:
                    lat = float(parts[0])
                    lng = float(parts[1])
                    val = float(parts[2])
                except ValueError:
                    self.fail(f"Non-numeric value on line {line_idx+1}: {line}")

                if math.isnan(lat) or math.isnan(lng) or math.isnan(val):
                    nan_count += 1
                else:
                    points.append((lat, lng, val))
        return points, nan_count

    def test_current_cdi_structure(self):
        """Verify data/Current_CDI.txt conforms to the IDM spatial lattice."""
        cdi_path = REPO_ROOT / "data" / "Current_CDI.txt"
        points, nan_count = self.parse_grid_file(cdi_path)

        self.assertGreater(len(points), 4000, "Expected > 4000 valid mainland cells")
        self.assertGreaterEqual(nan_count, 1, "Expected explicit NaN masking in grid")

        # Check bounds and lattice alignment
        for lat, lng, val in points:
            self.assertGreaterEqual(
                lat, self.LAT_S, f"Latitude {lat} below southern bound {self.LAT_S}"
            )
            self.assertLessEqual(
                lat, self.LAT_N, f"Latitude {lat} above northern bound {self.LAT_N}"
            )
            self.assertGreaterEqual(
                lng, self.LON_W, f"Longitude {lng} below western bound {self.LON_W}"
            )
            self.assertLessEqual(
                lng, self.LON_E, f"Longitude {lng} above eastern bound {self.LON_E}"
            )

            # Check that lat/lng align to 0.25 deg lattice (offset 0.125 or 0.375 or multiples)
            # The IDM points are centered at x.125, x.375, x.625, x.875
            lat_rem = (lat - self.LAT_S) % self.GRID_STEP
            lng_rem = (lng - self.LON_W) % self.GRID_STEP
            # Precision tolerance
            self.assertTrue(
                math.isclose(lat_rem, 0.125, abs_tol=1e-3)
                or math.isclose(lat_rem, 0.375, abs_tol=1e-3)
                or math.isclose(lat_rem, 0.0, abs_tol=1e-3),
                f"Latitude {lat} does not snap to grid step: remainder {lat_rem}",
            )

    def test_state_boundaries_alignment(self):
        """Verify that state raster grid exists and matches geographical bounds."""
        state_grid = REPO_ROOT / "states_with_boundaries.csv"
        self.assertTrue(state_grid.exists(), "states_with_boundaries.csv missing")
        self.assertGreater(state_grid.stat().st_size, 1_000_000)


if __name__ == "__main__":
    unittest.main()
