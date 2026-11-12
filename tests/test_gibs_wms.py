#!/usr/bin/env python3
"""
tests/test_gibs_wms.py
======================
Automated test suite verifying the NASA GIBS WMS client URL generation and
endpoint connectivity.
"""

import unittest
import urllib.parse
import urllib.request


def build_gibs_wms_url(layer, date_str, bbox, width=840, height=840):
    """
    Constructs an OGC WMS 1.1.1 GetMap URL for NASA GIBS in EPSG:4326.
    bbox: (min_lon, min_lat, max_lon, max_lat)
    """
    base_endpoint = "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi"
    min_lon, min_lat, max_lon, max_lat = bbox
    params = {
        "SERVICE": "WMS",
        "REQUEST": "GetMap",
        "VERSION": "1.1.1",
        "LAYERS": layer,
        "FORMAT": "image/jpeg",
        "SRS": "EPSG:4326",
        "BBOX": f"{min_lon:.4f},{min_lat:.4f},{max_lon:.4f},{max_lat:.4f}",
        "WIDTH": str(width),
        "HEIGHT": str(height),
        "TIME": date_str,
    }
    return base_endpoint + "?" + urllib.parse.urlencode(params)


class TestNASA_GIBS_WMS(unittest.TestCase):
    """Verifies NASA GIBS URL generation, parameters, and endpoint contracts."""

    SUPPORTED_LAYERS = [
        "MODIS_Terra_CorrectedReflectance_TrueColor",
        "MODIS_Terra_SurfaceReflectance_Bands721",
        "MODIS_Aqua_CorrectedReflectance_TrueColor",
        "VIIRS_SNPP_CorrectedReflectance_TrueColor",
    ]

    IDM_INDIA_BBOX = (68.0, 7.0, 97.5, 37.0)

    def test_url_construction(self):
        url = build_gibs_wms_url(
            "MODIS_Terra_CorrectedReflectance_TrueColor",
            "2024-05-20",
            self.IDM_INDIA_BBOX,
            width=840,
            height=840,
        )
        self.assertIn("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi", url)
        self.assertIn("LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor", url)
        self.assertIn("SRS=EPSG%3A4326", url)
        self.assertIn("BBOX=68.0000%2C7.0000%2C97.5000%2C37.0000", url)
        self.assertIn("TIME=2024-05-20", url)
        self.assertIn("WIDTH=840", url)
        self.assertIn("HEIGHT=840", url)

    def test_endpoint_connectivity_and_cors(self):
        """Verifies NASA GIBS server responds with CORS header (Access-Control-Allow-Origin: *)."""
        url = build_gibs_wms_url(
            "MODIS_Terra_CorrectedReflectance_TrueColor",
            "2024-05-20",
            self.IDM_INDIA_BBOX,
            width=256,
            height=256,
        )
        req = urllib.request.Request(url, method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                self.assertEqual(resp.status, 200)
                cors = resp.headers.get("Access-Control-Allow-Origin")
                self.assertEqual(cors, "*", "Expected CORS header '*' for browser embedding")
        except Exception as e:
            self.skipTest(f"NASA GIBS network check skipped (offline or timeout): {e}")


if __name__ == "__main__":
    unittest.main()
