#!/usr/bin/env python3
"""Regression checks for Direct3D feature-level negotiation on legacy GPUs."""
from pathlib import Path
import re
import unittest


def extract_braced_block(source: str, marker: str) -> str:
    """Return a C++ brace block following marker, respecting nested braces."""
    marker_pos = source.index(marker)
    open_pos = source.index("{", marker_pos)
    depth = 0
    for pos in range(open_pos, len(source)):
        if source[pos] == "{":
            depth += 1
        elif source[pos] == "}":
            depth -= 1
            if depth == 0:
                return source[open_pos + 1:pos]
    raise AssertionError(f"Unclosed C++ block after {marker!r}")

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

    def test_dxgi_interfaces_are_initialized_and_guarded(self):
        self.assertRegex(self.source, r"IDXGIDevice\\*\\s+dxgiDevice\\s*=\\s*nullptr")
        self.assertRegex(self.source, r"IDXGIAdapter\\*\\s+dxgiAdapter\\s*=\\s*nullptr")
        self.assertIn("DXGI_ADAPTER_DESC adapterDesc = {};", self.source)
        self.assertIn("if (!dxgiDevice)", self.source)
        self.assertIn("if (!dxgiAdapter)", self.source)
        self.assertIn("if (!dxgiFactory)", self.source)

    def test_failed_hresult_paths_release_partial_com_interfaces_before_throwing(self):
        cases = (
            ("if (FAILED(dxgiDeviceResult))", "releaseAndReset(dxgiDevice)", "D3DCheckError(dxgiDeviceResult)"),
            ("if (FAILED(dxgiAdapterResult))", "releaseAndReset(dxgiAdapter)", "D3DCheckError(dxgiAdapterResult)"),
            ("if (FAILED(adapterDescResult))", "releaseAndReset(dxgiAdapter)", "D3DCheckError(adapterDescResult)"),
            ("if (FAILED(factoryResult))", "releaseAndReset(dxgiFactory)", "D3DCheckError(factoryResult)"),
        )
        for marker, cleanup, error_report in cases:
            with self.subTest(marker=marker):
                block = extract_braced_block(self.source, marker)
                self.assertLess(block.index(cleanup), block.index(error_report))

    def test_intermediate_interfaces_are_released_before_next_error_check(self):
        adapter_call = self.source.index("HRESULT dxgiAdapterResult = dxgiDevice->GetAdapter(&dxgiAdapter);")
        adapter_cleanup = self.source.index("releaseAndReset(dxgiDevice);", adapter_call)
        adapter_error = self.source.index("if (FAILED(dxgiAdapterResult))", adapter_call)
        self.assertLess(adapter_cleanup, adapter_error)

        factory_call = self.source.index("HRESULT factoryResult = dxgiAdapter->GetParent(")
        adapter_cleanup = self.source.index("releaseAndReset(dxgiAdapter);", factory_call)
        factory_error = self.source.index("if (FAILED(factoryResult))", factory_call)
        self.assertLess(adapter_cleanup, factory_error)

    def test_failed_device_creation_releases_device_and_context_before_fatal(self):
        block = extract_braced_block(
            self.source,
            "if (FAILED(hr) || !d3dDevice || !d3dContext)",
        )
        self.assertLess(block.index("clearDevice();"), block.index("FATAL("))
        self.assertIn("releaseAndReset(d3dContext);", self.source)
        self.assertIn("releaseAndReset(d3dDevice);", self.source)

    def test_hardware_debug_and_warp_fallbacks_are_preserved(self):
        self.assertIn("D3D_DRIVER_TYPE_HARDWARE", self.source)
        self.assertIn("D3D_DRIVER_TYPE_WARP", self.source)
        self.assertIn("D3D11_CREATE_DEVICE_DEBUG", self.source)
        self.assertIn("d3dSoftwareFallback = true", self.source)
        self.assertIn("actualFeatureLevel", self.source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
