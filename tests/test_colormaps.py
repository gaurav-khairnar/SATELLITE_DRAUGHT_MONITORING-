#!/usr/bin/env python3
"""
tests/test_colormaps.py
=======================
Automated test suite verifying the color mapping and drought classification logic.
"""

import unittest


def evaluate_vci_kogan(vci):
    """
    Evaluates VCI value against Kogan (1995) reference vegetation stress categories.
    Returns (class_name, usdm_code, hex_color).
    """
    if vci is None:
        return ("No data", "NODATA", "#ffffff")
    if vci <= 10.0:
        return ("Exceptional Canopy Stress", "D4", "#730000")
    elif vci <= 20.0:
        return ("Extreme Canopy Stress", "D3", "#e60000")
    elif vci <= 30.0:
        return ("Severe Canopy Stress", "D2", "#ffaa00")
    elif vci <= 40.0:
        return ("Moderate Canopy Stress", "D1", "#ffff00")
    elif vci <= 50.0:
        return ("Abnormally Low Vigour", "D0", "#aaffaa")
    else:
        return ("Normal / Favorable Vigour", "NONE", "#38a800")


def hex_to_luma_grey(hex_code):
    """Computes perceptual luminance matching the IDM map engine formula."""
    hex_code = hex_code.lstrip("#")
    r = int(hex_code[0:2], 16)
    g = int(hex_code[2:4], 16)
    b = int(hex_code[4:6], 16)
    y = round(0.299 * r + 0.587 * g + 0.114 * b)
    return y


class TestColormapsAndThresholds(unittest.TestCase):
    """Verifies that classification boundaries and colour transforms are robust."""

    def test_vci_boundaries(self):
        # Extreme stress boundary
        cls, code, color = evaluate_vci_kogan(5.0)
        self.assertEqual(code, "D4")
        self.assertEqual(color, "#730000")

        cls, code, color = evaluate_vci_kogan(10.0)
        self.assertEqual(code, "D4")

        cls, code, color = evaluate_vci_kogan(10.1)
        self.assertEqual(code, "D3")

        # Severe stress boundary
        cls, code, color = evaluate_vci_kogan(20.0)
        self.assertEqual(code, "D3")
        cls, code, color = evaluate_vci_kogan(20.1)
        self.assertEqual(code, "D2")

        # Moderate stress boundary
        cls, code, color = evaluate_vci_kogan(30.0)
        self.assertEqual(code, "D2")
        cls, code, color = evaluate_vci_kogan(30.1)
        self.assertEqual(code, "D1")

        # Abnormally low boundary
        cls, code, color = evaluate_vci_kogan(40.0)
        self.assertEqual(code, "D1")
        cls, code, color = evaluate_vci_kogan(40.1)
        self.assertEqual(code, "D0")

        cls, code, color = evaluate_vci_kogan(50.0)
        self.assertEqual(code, "D0")

        # Favorable / Normal
        cls, code, color = evaluate_vci_kogan(50.1)
        self.assertEqual(code, "NONE")
        self.assertEqual(color, "#38a800")

        # No Data
        cls, code, color = evaluate_vci_kogan(None)
        self.assertEqual(code, "NODATA")

    def test_perceptual_luminance_calculation(self):
        # White
        self.assertEqual(hex_to_luma_grey("#ffffff"), 255)
        # Black
        self.assertEqual(hex_to_luma_grey("#000000"), 0)
        # Red (#ff0000) -> 0.299 * 255 = 76
        self.assertEqual(hex_to_luma_grey("#ff0000"), 76)
        # Green (#00ff00) -> 0.587 * 255 = 150
        self.assertEqual(hex_to_luma_grey("#00ff00"), 150)


if __name__ == "__main__":
    unittest.main()
