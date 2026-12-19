#!/usr/bin/env python3
"""Regression checks for Direct3D feature-level negotiation on legacy GPUs."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "CppProject" / "Render" / "GraphicsApiHandler.cpp"


def read_feature_levels(source: str, variable: str) -> list[str]:
    match = re.search(
        r"D3D_FEATURE_LEVEL\\s+" + re.escape(variable) + r"\\s*\\[\\]\\s*=\\s*\\{([^}]*)\\}",
        source,
        re.S,
    )
    if not match:
        raise AssertionError(f"Feature-level array {variable!r} not found")
    return re.findall(r"D3D_FEATURE_LEVEL_(11_1|11_0|10_1|10_0|9_3|9_2|9_1)", match.group(1))


class D3D11FeatureLevelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding="utf-8")

    def test_hardware_request_includes_hd3000_best_level(self):
        self.assertEqual(
            read_feature_levels(self.source, "featureLevels"),
            ["11_1", "11_0", "10_1", "10_0"],
        )

    def test_legacy_runtime_retry_removes_only_11_1(self):
        self.assertEqual(
            read_feature_levels(self.source, "featureLevelsWithout11_1"),
            ["11_0", "10_1", "10_0"],
        )
        self.assertRegex(self.source, r"if\\s*\\(result\\s*==\\s*E_INVALIDARG\\)")
        self.assertIn("createDeviceWithRuntimeFallback", self.source)

    def test_hardware_debug_and_warp_fallbacks_are_preserved(self):
        self.assertIn("D3D_DRIVER_TYPE_HARDWARE", self.source)
        self.assertIn("D3D_DRIVER_TYPE_WARP", self.source)
        self.assertIn("D3D11_CREATE_DEVICE_DEBUG", self.source)
        self.assertIn("d3dSoftwareFallback = true", self.source)
        self.assertIn("actualFeatureLevel", self.source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
