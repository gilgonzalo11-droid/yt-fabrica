"""Pytest automatic isolation fixture for Factory 13 persistent state (F13-AUD-019)."""
from __future__ import annotations

import pathlib
import sys

TESTS_DIR = str(pathlib.Path(__file__).resolve().parent)
REPO_ROOT = str(pathlib.Path(__file__).resolve().parents[1])
for _p in (REPO_ROOT, TESTS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import pytest
    from f13_test_isolation import isolated_f13_environment

    @pytest.fixture(autouse=True)
    def _f13_auto_isolate_state(tmp_path):
        with isolated_f13_environment(tmp_path / "_f13_iso") as paths:
            yield paths
except ImportError:
    pass
