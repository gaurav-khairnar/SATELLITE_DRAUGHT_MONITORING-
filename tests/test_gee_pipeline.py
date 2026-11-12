#!/usr/bin/env python3
"""
tests/test_gee_pipeline.py
==========================
Automated test suite verifying the Google Earth Engine processing pipeline,
MODIS QA masking logic, index ranges, and metadata schemas.
"""

import json
import math
import os
import unittest
from pathlib import Path

from gee_pipeline import (
    DATASET_SPECS,
    DEFAULT_VCI_THRESHOLDS,
    classify_vci,
    run_pipeline,
    OUTPUT_DIR,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestGEEPipeline(unittest.TestCase):
    """Verifies satellite pipeline execution, QA masks, thresholds, and outputs."""

    def test_dataset_specifications(self):
        """Verify verified collection names and scale factors."""
        mod13 = DATASET_SPECS["MOD13Q1"]
        self.assertEqual(mod13["collection"], "MODIS/061/MOD13Q1")
        self.assertEqual(mod13["scale_factor"], 0.0001)
        self.assertIn("SummaryQA", mod13["bands"])
        self.assertIn("DetailedQA", mod13["bands"])
        self.assertIn("NDVI", mod13["bands"])

        mod09 = DATASET_SPECS["MOD09A1"]
        self.assertEqual(mod09["collection"], "MODIS/061/MOD09A1")
        self.assertEqual(mod09["scale_factor"], 0.0001)
        self.assertIn("sur_refl_b02", mod09["bands"])
        self.assertIn("sur_refl_b06", mod09["bands"])

        s2 = DATASET_SPECS["S2_HARMONIZED"]
        self.assertEqual(s2["collection"], "COPERNICUS/S2_SR_HARMONIZED")
        self.assertIn("SCL", s2["bands"])

    def test_vci_classification_logic(self):
        """Verify Kogan VCI classification mapping."""
        self.assertEqual(classify_vci(5.0)["code"], "D4")
        self.assertEqual(classify_vci(15.0)["code"], "D3")
        self.assertEqual(classify_vci(25.0)["code"], "D2")
        self.assertEqual(classify_vci(35.0)["code"], "D1")
        self.assertEqual(classify_vci(45.0)["code"], "D0")
        self.assertEqual(classify_vci(75.0)["code"], "NONE")
        self.assertEqual(classify_vci(float("nan"))["code"], "NODATA")

    def test_pipeline_execution_and_schema(self):
        """Test pipeline run and metadata validation."""
        test_date = "2026-05-20"
        results = run_pipeline(date_str=test_date, indicator="all", offline=True)
        self.assertEqual(len(results), 3, "Expected 3 generated product pairs (VCI, NDVI, NDMI)")

        for txt_p, meta_p in results:
            self.assertTrue(txt_p.exists(), f"Missing grid file: {txt_p}")
            self.assertTrue(meta_p.exists(), f"Missing meta file: {meta_p}")

            # Verify metadata schema
            with open(meta_p, "r", encoding="utf-8") as f:
                meta = json.load(f)

            self.assertIn("schema_version", meta)
            self.assertIn("indicator", meta)
            self.assertIn("spatial_resolution", meta)
            self.assertEqual(meta["spatial_resolution"]["output_grid_deg"], 0.25)
            self.assertIn("quality_control", meta)
            self.assertIn("statistics", meta)
            self.assertIn("limitations_and_disclaimer", meta)

            # Check value bounds in text grid
            with open(txt_p, "r", encoding="utf-8") as f:
                for line in f:
                    parts = line.strip().split()
                    if parts[0] == "NaN":
                        continue
                    val = float(parts[2])
                    ind = meta["indicator"]
                    if ind == "VCI":
                        self.assertTrue(0.0 <= val <= 100.0, f"VCI out of bounds [0..100]: {val}")
                    elif ind == "NDVI":
                        self.assertTrue(-0.2 <= val <= 1.0, f"NDVI out of bounds [-0.2..1.0]: {val}")
                    elif ind == "NDMI":
                        self.assertTrue(-1.0 <= val <= 1.0, f"NDMI out of bounds [-1.0..1.0]: {val}")

    def test_build_stage_registration(self):
        """Verify that 'satellite' is registered in build.py stages."""
        import build
        self.assertIn("satellite", build.ALL_STAGES)
        self.assertIn("satellite", build.DEFAULT_STAGES)


if __name__ == "__main__":
    unittest.main()
