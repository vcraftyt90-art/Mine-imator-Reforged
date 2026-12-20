#!/usr/bin/env python3
"""Regression checks for Direct3D feature-level negotiation on legacy GPUs."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "CppProject" / "Render" / "GraphicsApiHandler.cpp"


def read_feature_levels(source: str, variable: str) -> list[str]:
    match = re.search(
        r"D3D_FEATURE_LEVEL\s+" + re.escape(variable) + r"\s*\[\]\s*=\s*\{([^}]*)\}",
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
        self.assertRegex(self.source, r"if\s*\(result\s*==\s*E_INVALIDARG\)")
        self.assertIn("createDeviceWithRuntimeFallback", self.source)

    def test_dxgi_interfaces_are_initialized_checked_and_released_on_failure(self):
        start = self.source.index("// Get DXGI factory")
        end = self.source.index("// Create sampler states", start)
        block = self.source[start:end]
        self.assertRegex(block, r"IDXGIDevice\*\s+dxgiDevice\s*=\s*nullptr")
        self.assertRegex(block, r"IDXGIAdapter\*\s+dxgiAdapter\s*=\s*nullptr")
        self.assertIn("HRESULT dxgiDeviceResult =", block)
        self.assertIn("HRESULT dxgiAdapterResult =", block)
        self.assertIn("HRESULT adapterDescResult = dxgiAdapter->GetDesc(&adapterDesc);", block)
        self.assertIn("HRESULT factoryResult =", block)
        self.assertIn("D3DCheckError(dxgiDeviceResult)", block)
        self.assertIn("D3DCheckError(dxgiAdapterResult)", block)
        self.assertIn("D3DCheckError(adapterDescResult)", block)
        self.assertIn("D3DCheckError(factoryResult)", block)
        self.assertIn("dxgiDevice->Release();", block)
        self.assertIn("dxgiAdapter->Release();", block)
        self.assertIn("if (!dxgiDevice)", block)
        self.assertIn("if (!dxgiAdapter)", block)
        self.assertIn("if (!dxgiFactory)", block)
        self.assertIn("if (dxgiDevice) dxgiDevice->Release();", block)
        self.assertIn("if (dxgiAdapter) dxgiAdapter->Release();", block)
        self.assertIn("dxgiFactory->Release();", block)

    def test_hardware_debug_and_warp_fallbacks_are_preserved(self):
        self.assertIn("D3D_DRIVER_TYPE_HARDWARE", self.source)
        self.assertIn("D3D_DRIVER_TYPE_WARP", self.source)
        self.assertIn("D3D11_CREATE_DEVICE_DEBUG", self.source)
        self.assertIn("d3dSoftwareFallback = true", self.source)
        self.assertIn("actualFeatureLevel", self.source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
