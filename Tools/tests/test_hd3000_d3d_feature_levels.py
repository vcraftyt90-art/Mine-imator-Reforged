#!/usr/bin/env python3
"""Regression guard for the Direct3D feature-level negotiation used by HD 3000.

Run from any directory with:
    python3 -B Tools/tests/test_hd3000_d3d_feature_levels.py
"""

from pathlib import Path
import re
import unittest


REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_FILE = REPO_ROOT / "CppProject" / "Render" / "GraphicsApiHandler.cpp"


class D3DFeatureLevelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE_FILE.read_text(encoding="utf-8")

    def test_device_requests_highest_supported_legacy_level_before_10_0(self):
        match = re.search(
            r"D3D_FEATURE_LEVEL\s+featureLevels\s*\[\s*\]\s*=\s*\{([^}]*)\}",
            self.source,
            re.MULTILINE | re.DOTALL,
        )
        self.assertIsNotNone(match, "D3D feature-level request array was not found")

        levels = re.findall(r"D3D_FEATURE_LEVEL_(\d+_\d+)", match.group(1))
        self.assertIn("11_0", levels, "D3D11-class hardware must remain preferred")
        self.assertIn(
            "10_1",
            levels,
            "HD Graphics 3000 reports feature level 10_1; the engine must request it",
        )
        self.assertIn("10_0", levels, "Keep the existing feature-level 10_0 fallback")

        rank = lambda value: tuple(int(part) for part in value.split("_"))
        self.assertEqual(
            levels,
            sorted(levels, key=rank, reverse=True),
            "Feature levels must be attempted from highest to lowest",
        )

    def test_legacy_d3d10_shader_profiles_and_warp_fallback_remain_available(self):
        shader_file = REPO_ROOT / "CppProject" / "Asset" / "ShaderLoadD3D11.cpp"
        shader_source = shader_file.read_text(encoding="utf-8")
        self.assertIn('"vs_4_0"', shader_source)
        self.assertIn('"ps_4_0"', shader_source)
        self.assertIn("D3D_DRIVER_TYPE_WARP", self.source)
        self.assertIn("D3D11_CREATE_DEVICE_DEBUG", self.source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
