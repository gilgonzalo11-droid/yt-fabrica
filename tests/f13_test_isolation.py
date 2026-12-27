"""Reusable test isolation utilities for Reinicia Studio / Factory 13 (Phase 0 · F13-AUD-019).

Guarantees that unit and integration tests NEVER mutate real production files:
- work/f13_autonomous_queue.json (+ .bak)
- work/f13_technical_retry_state.json
- memoria_videos.json
- historial.json
- work/f13_editorial_analytics.sqlite3
- videos/ real dossiers
"""
from __future__ import annotations

import contextlib
import hashlib
import os
import pathlib
import tempfile
import unittest
from typing import Iterator

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]

PRODUCTION_STATE_FILES: tuple[pathlib.Path, ...] = (
    REPO_ROOT / "work" / "f13_autonomous_queue.json",
    REPO_ROOT / "work" / "f13_autonomous_queue.json.bak",
    REPO_ROOT / "work" / "f13_technical_retry_state.json",
    REPO_ROOT / "memoria_videos.json",
    REPO_ROOT / "historial.json",
    REPO_ROOT / "work" / "f13_editorial_analytics.sqlite3",
)

_ENV_KEYS: tuple[str, ...] = (
    "F13_QUEUE_PATH",
    "F13_RETRY_STATE_PATH",
    "F13_MEMORY_PATH",
    "F13_HISTORIAL_PATH",
    "F13_VIDEOS_DIR",
    "F13_ANALYTICS_DB_PATH",
    'F13_COPY_REGISTRY_PATH', 'F13_SKIP_GEN_SCENES', 'F13_DISABLE_GEN_AI',
)


def sha256_or_none(path: pathlib.Path | str) -> str | None:
    p = pathlib.Path(path)
    if not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot_production_state(extra_paths: list[pathlib.Path | str] | None = None) -> dict[str, str | None]:
    paths = list(PRODUCTION_STATE_FILES)
    if extra_paths:
        paths.extend(pathlib.Path(p) for p in extra_paths)
    return {str(p): sha256_or_none(p) for p in paths}


def assert_production_state_untouched(before: dict[str, str | None]) -> None:
    diffs: list[str] = []
    for path_str, old_hash in before.items():
        new_hash = sha256_or_none(path_str)
        if new_hash != old_hash:
            diffs.append(f"{path_str}: before={old_hash} after={new_hash}")
    if diffs:
        raise AssertionError("Test mutated real production state files:\n  - " + "\n  - ".join(diffs))


@contextlib.contextmanager
def isolated_f13_environment(base_dir: str | pathlib.Path | None = None) -> Iterator[dict[str, pathlib.Path]]:
    """Redirect all F13 persistent queues, retry state, memory, history, videos dir and analytics DB to temp paths."""
    owns_tmp = base_dir is None
    tmp_ctx = tempfile.TemporaryDirectory(prefix="f13_isolated_") if owns_tmp else contextlib.nullcontext(str(base_dir))
    with tmp_ctx as root_str:
        root = pathlib.Path(root_str).resolve()
        (root / "work").mkdir(parents=True, exist_ok=True)
        (root / "videos").mkdir(parents=True, exist_ok=True)

        paths = {
            "root": root,
            "queue_path": root / "work" / "f13_autonomous_queue.json",
            "retry_state_path": root / "work" / "f13_technical_retry_state.json",
            "memory_path": root / "memoria_videos.json",
            "historial_path": root / "historial.json",
            "videos_dir": root / "videos",
            "analytics_db_path": root / "work" / "f13_editorial_analytics.sqlite3",
        }

        prev_env = {k: os.environ.get(k) for k in _ENV_KEYS}
        os.environ["F13_QUEUE_PATH"] = str(paths["queue_path"])
        os.environ["F13_RETRY_STATE_PATH"] = str(paths["retry_state_path"])
        os.environ["F13_MEMORY_PATH"] = str(paths["memory_path"])
        os.environ["F13_HISTORIAL_PATH"] = str(paths["historial_path"])
        os.environ["F13_VIDEOS_DIR"] = str(paths["videos_dir"])
        os.environ["F13_ANALYTICS_DB_PATH"] = str(paths["analytics_db_path"])
        os.environ['F13_COPY_REGISTRY_PATH'] = str(root / 'copy_registry.json')
        os.environ['F13_SKIP_GEN_SCENES'] = '1'
        os.environ['F13_DISABLE_GEN_AI'] = '1'

        # Also patch module attributes if modules were already imported (preserves callers reading attrs directly)
        import sys
        saved_attrs: list[tuple[object, str, object]] = []

        def _patch_if_loaded(mod_name: str, attr: str, value: object) -> None:
            mod = sys.modules.get(mod_name)
            if mod is not None and hasattr(mod, attr):
                saved_attrs.append((mod, attr, getattr(mod, attr)))
                setattr(mod, attr, value)

        _patch_if_loaded("f13_queue_manager", "QUEUE_PATH", str(paths["queue_path"]))
        _patch_if_loaded("f13_retry_policy", "RETRY_STATE_PATH", str(paths["retry_state_path"]))
        _patch_if_loaded("memoria_studio", "MEMORY_PATH", str(paths["memory_path"]))
        _patch_if_loaded("memoria_studio", "HISTORIAL_PATH", str(paths["historial_path"]))
        _patch_if_loaded("memoria_studio", "VIDEOS_DIR", str(paths["videos_dir"]))
        _patch_if_loaded("f13_editorial_analytics", "DATABASE", paths["analytics_db_path"])
        _patch_if_loaded('project_state', 'INDEX_PATH', str(root / 'index.json'))
        _patch_if_loaded('security_utils', 'TOKEN_FILE', str(root / 'test_token'))
        _patch_if_loaded('model_router', 'USAGE_LOG_PATH', str(root / 'usage.jsonl'))
        _patch_if_loaded('model_router', 'FREE_PROVIDER_COOLDOWN_PATH', str(root / 'cooldowns.json'))
        _patch_if_loaded('f13_free_voice', 'TTS_DIAGNOSTICS_PATH', str(root / 'tts_diagnostics.jsonl'))
        router_module = sys.modules.get('model_router')
        if router_module is not None:
            router = getattr(router_module, 'DEFAULT_ROUTER', None)
            if router is not None:
                saved_attrs.append((router, 'usage_log_path', router.usage_log_path))
                router.usage_log_path = str(root / 'usage.jsonl')

        from f13_execution_guard import execution_guard, _policy
        guard = execution_guard(root) if _policy is None else contextlib.nullcontext()
        guard.__enter__()

        try:
            yield paths
        finally:
            guard.__exit__(None, None, None)
            for mod, attr, old_val in reversed(saved_attrs):
                setattr(mod, attr, old_val)
            for k, old_v in prev_env.items():
                if old_v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = old_v


def attach_unittest_isolation(testcase: unittest.TestCase) -> dict[str, pathlib.Path]:
    """Attach isolated_f13_environment to a unittest.TestCase with automatic addCleanup."""
    cm = isolated_f13_environment()
    paths = cm.__enter__()
    testcase.addCleanup(cm.__exit__, None, None, None)
    return paths
