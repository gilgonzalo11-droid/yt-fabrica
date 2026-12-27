"""Block A reproducible verification suite — Chrome Single Download Authority."""
from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
EXT_ROOT = pathlib.Path(r"C:\Users\Usuario\OneDrive\Desktop\veo-automation-extension")
HARNESS = REPO_ROOT / "tests" / "f13_block_a_download_authority_harness.mjs"

for _p in (str(REPO_ROOT), str(REPO_ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from f13_test_isolation import assert_production_state_untouched, snapshot_production_state


class TestF13BlockAChromeDownloadAuthority(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._before = snapshot_production_state([REPO_ROOT / "fabrica.py"])

    @classmethod
    def tearDownClass(cls) -> None:
        assert_production_state_untouched(cls._before)

    def test_01_node_download_authority_full_lifecycle_harness(self) -> None:
        proc = subprocess.run(
            ["node", str(HARNESS)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(
            proc.returncode,
            0,
            f"Node Block A harness failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}",
        )
        self.assertIn("ALL_BLOCK_A_HARNESS_TESTS_PASSED=true", proc.stdout)

    def test_02_extension_js_syntax_valid(self) -> None:
        esm_files = {"service-worker-loader.js", "assets/f13-download-authority.js"}
        for rel in (
            "service-worker-loader.js",
            "assets/f13-download-authority.js",
            "assets/background.js",
            "assets/ai-bridge.js",
        ):
            p = EXT_ROOT / rel
            self.assertTrue(p.is_file(), f"Missing extension file: {rel}")
            if rel in esm_files:
                src = p.read_text(encoding="utf-8-sig")
                proc = subprocess.run(
                    ["node", "--input-type=module", "--check"],
                    input=src,
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
            else:
                proc = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True, timeout=15)
            self.assertEqual(proc.returncode, 0, f"Syntax error in {rel}: {proc.stderr}")

    def test_03_single_authority_no_duplicate_resume_listeners(self) -> None:
        bg = (EXT_ROOT / "assets/background.js").read_text(encoding="utf-8")
        bridge = (EXT_ROOT / "assets/ai-bridge.js").read_text(encoding="utf-8")
        auth = (EXT_ROOT / "assets/f13-download-authority.js").read_text(encoding="utf-8")

        self.assertNotIn("chrome.downloads.resume", bg)
        self.assertNotIn("chrome.downloads.resume", bridge)
        self.assertNotIn("chrome.downloads.onChanged.addListener", bridge)
        self.assertIn("downloads.resume", auth)
        self.assertIn("downloads?.onChanged?.addListener", auth)
        self.assertIn("__F13_DOWNLOAD_AUTHORITY", bg)
        self.assertIn("__F13_DOWNLOAD_AUTHORITY", bridge)


if __name__ == "__main__":
    unittest.main(verbosity=2)
