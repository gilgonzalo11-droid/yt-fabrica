"""Deterministic Artifact Integrity, Versioning, Authority & Pre-Render Gate for Factory 13 (F13).

Zero external API calls. Purely local SHA-256 content-based verification so F13
can NEVER silently combine script, audio, word timestamps, subtitles, timeline,
render, QA, or SEO artifacts from different script/audio versions.

Core invariants:
- Every tracked artifact stores at minimum:
    project_id, script_version, script_hash, artifact_type, artifact_hash,
    source_script_hash, creation_timestamp, generation_status
  plus source_audio_hash and dependency_hashes where applicable.
- Compatibility is ALWAYS verified by deterministic content hashes (never by mtime alone).
- Changing the script invalidates all dependent artifacts in cascade.
- Explicit separation and mutual exclusion between F13 projects and Classic projects.
- Mode-aware pre-render gate: Flow-required projects block render with a structured
  error if required scenes are missing/invalid; Motion-only projects pass when their
  own prerequisites and artifact integrity checks are satisfied.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from datetime import datetime
from typing import Any

from media_tools import atomic_write_json

MANIFEST_FILENAME = "artifact_manifest.json"
LOCK_FILENAME = ".orchestrator_active.lock"

VALID_GENERATION_STATUSES = (
    "vigente",
    "obsoleto",
    "faltante",
    "error",
    "pendiente",
    "preparado",
    "pendiente_generacion_externa",
    "generado",
    "aprobado",
    "fallido",
)

# Artifacts that depend directly or transitively on the script
SCRIPT_DEPENDENT_ARTIFACTS = (
    "storyboard",
    "audio",
    "word_timestamps",
    "subtitles_srt",
    "subtitles_vtt",
    "subtitles_ass",
    "subtitles_timestamps",
    "subtitles_remotion",
    "timeline",
    "render",
    "qa",
    "seo",
    "thumbnail",
)

# Artifacts that also depend on the exact audio file hash
AUDIO_DEPENDENT_ARTIFACTS = (
    "word_timestamps",
    "subtitles_srt",
    "subtitles_vtt",
    "subtitles_ass",
    "subtitles_timestamps",
    "subtitles_remotion",
    "timeline",
    "render",
    "qa",
)

# Derived audiovisual artifacts invalidated selectively when the audiovisual engine changes.
# Strictly preserves script, storyboard, approved audio, word_timestamps, subtitles, and prior MP4s on disk.
AUDIOVISUAL_ENGINE_VERSION = "f13_av_2026_12_02_r4"
AUDIOVISUAL_DERIVED_ARTIFACTS = (
    "timeline",
    "render",
    "qa",
)
AUDIOVISUAL_DERIVED_STAGES = (
    "montaje",
    "control_calidad",
)
AUDIOVISUAL_ENGINE_FINGERPRINT_FILES = (
    "film_director_engine.py",
    "f13_visual_director.py",
    "f13_external_script.py",
    "f13_intelligence.py",
    "f13_semantic_direction.py",
    "f13_visual_contract.py",
    "motion_engine.py",
    os.path.join("remotion", "src", "semantic-fidelity.ts"),
    os.path.join("remotion", "src", "SceneRouter.tsx"),
    os.path.join("remotion", "src", "motion-system", "SceneTemplates.tsx"),
    os.path.join("remotion", "src", "motion-system", "Infographics.tsx"),
    os.path.join("remotion", "src", "motion-system", "KineticTypography.tsx"),
    os.path.join("remotion", "src", "motion-system", "KineticCaptionSystem.tsx"),
    os.path.join("remotion", "src", "components", "motion", "shared.tsx"),
    os.path.join("remotion", "src", "components", "ReiniciaBoxSubtitles.tsx"),
    os.path.join("remotion", "src", "components", "motion", "OutroEndScreen.tsx"),
    os.path.join("remotion", "src", "components", "motion", "NotificationCascadeCard.tsx"),
    os.path.join("remotion", "src", "components", "motion", "OdometerMetricCard.tsx"),
    os.path.join("remotion", "src", "components", "motion", "procedural", "CharacterScenes.tsx"),
    os.path.join("remotion", "src", "components", "motion", "procedural", "NarrativeAndWorldScenes.tsx"),
    os.path.join("remotion", "src", "components", "motion", "YoutubeCommentCard.tsx"),
    os.path.join("remotion", "src", "components", "motion", "ScrambleRevealCard.tsx"),
    os.path.join("remotion", "src", "components", "motion", "LockedCardsDeckCard.tsx"),
    os.path.join("remotion", "src", "components", "motion", "PaperHighlightCard.tsx"),
    os.path.join("remotion", "src", "components", "motion", "TopoJourneyMap.tsx"),
    os.path.join("remotion", "src", "components", "motion", "MementoMoriDotsCard.tsx"),
    os.path.join("remotion", "src", "components", "motion", "BalanceScaleViz.tsx"),
    os.path.join("remotion", "src", "components", "motion", "ChecklistTerminalCard.tsx"),
    os.path.join("remotion", "scripts", "validate-master-plan.ts"),
)
_AV_FP_CACHE: dict[str, Any] = {"sig": None, "fp": ""}

# Map artifact_type -> default relative disk filename(s) inside project_dir
ARTIFACT_DEFAULT_FILES: dict[str, tuple[str, ...]] = {
    "script": ("guion_estructurado.json",),
    "storyboard": ("storyboard_continuidad.json",),
    "audio": ("voz.mp3", "voz_completa.wav"),
    "word_timestamps": ("word_timestamps.json",),
    "subtitles_srt": ("subtitulos.srt",),
    "subtitles_vtt": ("subtitulos.vtt",),
    "subtitles_ass": ("subtitulos_dinamicos.ass", "subtitulos.ass"),
    "subtitles_timestamps": ("subtitulos_timestamps.json",),
    "subtitles_remotion": ("subtitulos_remotion.json",),
    "timeline": ("timeline_central.json",),
    "render": ("video_final_1080p.mp4",),
    "qa": ("qa_report.json",),
    "seo": ("empaque_seo.json",),
    "thumbnail": ("miniatura_final.png",),
}

# Stages invalidated when the script changes
SCRIPT_DEPENDENT_STAGES = (
    "direccion_visual",
    "produccion",
    "audio",
    "sincronizacion",
    "montaje",
    "control_calidad",
    "empaquetado",
    "aprobacion",
    "publicacion",
)

# Stages invalidated when audio changes
AUDIO_DEPENDENT_STAGES = (
    "sincronizacion",
    "montaje",
    "control_calidad",
    "aprobacion",
    "publicacion",
)

_MANIFEST_LOCK = threading.RLock()
_PROJECT_ORCH_LOCK = threading.RLock()
_ACTIVE_PROJECT_OWNERS: dict[str, dict[str, Any]] = {}


class RenderBlockedError(RuntimeError):
    """Structured error raised when pre-render validation blocks rendering."""

    def __init__(self, payload: dict[str, Any]):
        self.payload = dict(payload or {})
        msg = str(self.payload.get("detail") or self.payload.get("reason") or "Render bloqueado por requisitos pendientes.")
        super().__init__(msg)

    def to_dict(self) -> dict[str, Any]:
        return dict(self.payload)


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _read_json(path: str, default: Any = None) -> Any:
    if not path or not os.path.isfile(path) or os.path.getsize(path) <= 0:
        return default
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()


def sha256_file(path: str) -> str:
    if not path or not os.path.isfile(path):
        return ""
    h = hashlib.sha256()
    try:
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return ""


def compute_audiovisual_engine_fingerprint(base_dir: str = "") -> str:
    """Compute a deterministic SHA-256 fingerprint of the active F13 audiovisual engine (Python + Remotion).

    Uses an mtime+size keyed cache so live code edits immediately produce a new fingerprint
    without re-reading files on every call. Zero external APIs.
    """
    root = os.path.abspath(base_dir) if base_dir else os.path.dirname(os.path.abspath(__file__))
    sig_items: list[tuple[str, int, int]] = []
    abs_paths: list[tuple[str, str]] = []
    for rel in AUDIOVISUAL_ENGINE_FINGERPRINT_FILES:
        full = os.path.join(root, rel)
        norm_rel = rel.replace("\\", "/")
        try:
            st = os.stat(full)
            sig_items.append((norm_rel, int(st.st_mtime_ns), int(st.st_size)))
            abs_paths.append((norm_rel, full))
        except OSError:
            sig_items.append((norm_rel, 0, 0))
    sig_key = (root, AUDIOVISUAL_ENGINE_VERSION, tuple(sig_items))
    if _AV_FP_CACHE.get("sig") == sig_key and _AV_FP_CACHE.get("fp"):
        return str(_AV_FP_CACHE["fp"])

    h = hashlib.sha256()
    h.update(f"av_engine:{AUDIOVISUAL_ENGINE_VERSION}\n".encode("utf-8"))
    for norm_rel, full in abs_paths:
        fhash = sha256_file(full)
        h.update(f"{norm_rel}:{fhash}\n".encode("utf-8"))
    fp = h.hexdigest()
    _AV_FP_CACHE["sig"] = sig_key
    _AV_FP_CACHE["fp"] = fp
    return fp


def get_recorded_audiovisual_fingerprint(
    project_dir: str,
    timeline_obj: dict[str, Any] | None = None,
) -> str:
    """Read the audiovisual engine fingerprint recorded on a project's timeline or manifest."""
    abs_dir = os.path.abspath(project_dir)
    doc = timeline_obj if isinstance(timeline_obj, dict) else _read_json(os.path.join(abs_dir, "timeline_central.json"), None)
    if isinstance(doc, dict):
        in_ver = doc.get("input_versions") if isinstance(doc.get("input_versions"), dict) else {}
        ai_blk = doc.get("artifact_integrity") if isinstance(doc.get("artifact_integrity"), dict) else {}
        fp = str(
            in_ver.get("audiovisual_engine_fingerprint")
            or ai_blk.get("audiovisual_engine_fingerprint")
            or doc.get("audiovisual_engine_fingerprint")
            or ""
        ).strip()
        if fp:
            return fp
    manifest = load_manifest(abs_dir)
    tl_entry = (manifest.get("artifacts") or {}).get("timeline")
    if isinstance(tl_entry, dict):
        meta = tl_entry.get("metadata") if isinstance(tl_entry.get("metadata"), dict) else {}
        deps = tl_entry.get("dependency_hashes") if isinstance(tl_entry.get("dependency_hashes"), dict) else {}
        fp = str(meta.get("audiovisual_engine_fingerprint") or deps.get("audiovisual_engine") or "").strip()
        if fp:
            return fp
    return ""


def is_timeline_stale_for_audiovisual_engine(
    project_dir: str,
    timeline_obj: dict[str, Any] | None = None,
    *,
    treat_missing_as_stale: bool = True,
) -> tuple[bool, str]:
    """Return (is_stale, reason) comparing project's timeline against the active audiovisual engine fingerprint."""
    abs_dir = os.path.abspath(project_dir)
    tl_exists = isinstance(timeline_obj, dict) or os.path.isfile(os.path.join(abs_dir, "timeline_central.json"))
    if not tl_exists:
        return False, ""
    current_fp = compute_audiovisual_engine_fingerprint()
    recorded_fp = get_recorded_audiovisual_fingerprint(abs_dir, timeline_obj=timeline_obj)
    if not recorded_fp:
        if treat_missing_as_stale:
            return True, (
                f"timeline_central.json fue generada con una versión anterior del motor audiovisual "
                f"(sin huella; actual={AUDIOVISUAL_ENGINE_VERSION}:{current_fp[:12]})."
            )
        return False, ""
    if recorded_fp != current_fp:
        return True, (
            f"El motor audiovisual cambió ({recorded_fp[:12]} -> {current_fp[:12]}, "
            f"versión={AUDIOVISUAL_ENGINE_VERSION})."
        )
    return False, ""


def invalidate_audiovisual_derived_artifacts(
    project_dir: str,
    *,
    reason: str = "",
    checkpoints_root: str = "",
) -> dict[str, Any]:
    """Selectively invalidate ONLY derived audiovisual artifacts (timeline, render, qa & stale checkpoints)
    when the audiovisual engine fingerprint changes.

    Guarantees:
    - NEVER modifies or invalidates script, storyboard, approved audio, word_timestamps, or subtitles.
    - NEVER deletes previously rendered MP4 files on disk (e.g., video_final_1080p.mp4).
    """
    abs_dir = os.path.abspath(project_dir)
    current_fp = compute_audiovisual_engine_fingerprint()
    recorded_fp = get_recorded_audiovisual_fingerprint(abs_dir)
    stale, auto_reason = is_timeline_stale_for_audiovisual_engine(abs_dir, treat_missing_as_stale=True)
    if not stale:
        return {
            "invalidated": False,
            "current_engine_version": AUDIOVISUAL_ENGINE_VERSION,
            "current_fingerprint": current_fp,
            "recorded_fingerprint": recorded_fp,
            "invalidated_artifacts": [],
            "invalidated_checkpoints": [],
            "preserved_artifacts": ["script", "storyboard", "audio", "word_timestamps", "subtitles", "previous_mp4s"],
            "reason": "Motor audiovisual vigente.",
        }

    eff_reason = str(reason or auto_reason)
    inv_arts = invalidate_artifacts(abs_dir, AUDIOVISUAL_DERIVED_ARTIFACTS, reason=eff_reason)

    # Also invalidate stale render checkpoints for this project under work/_render_checkpoints/<project_id>/
    inv_ckpts: list[str] = []
    root_dir = os.path.abspath(checkpoints_root) if checkpoints_root else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "work", "_render_checkpoints"
    )
    proj_ckpt_dir = os.path.join(root_dir, os.path.basename(abs_dir))
    if os.path.isdir(proj_ckpt_dir):
        import shutil
        try:
            for name in os.listdir(proj_ckpt_dir):
                full_c = os.path.join(proj_ckpt_dir, name)
                if not os.path.isdir(full_c):
                    continue
                cman = _read_json(os.path.join(full_c, "checkpoint_manifest.json"), {}) or {}
                if str(cman.get("audiovisual_engine_fingerprint") or "") != current_fp:
                    shutil.rmtree(full_c, ignore_errors=True)
                    inv_ckpts.append(name)
        except OSError:
            pass

    return {
        "invalidated": True,
        "current_engine_version": AUDIOVISUAL_ENGINE_VERSION,
        "current_fingerprint": current_fp,
        "recorded_fingerprint": recorded_fp,
        "invalidated_artifacts": inv_arts,
        "invalidated_checkpoints": inv_ckpts,
        "invalidated_stages": list(AUDIOVISUAL_DERIVED_STAGES),
        "preserved_artifacts": ["script", "storyboard", "audio", "word_timestamps", "subtitles", "previous_mp4s"],
        "reason": eff_reason,
    }


def _norm_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip())


def compute_script_hash_from_doc(script_doc: dict[str, Any] | None) -> str:
    """Compute a deterministic SHA-256 hash of canonical script content (blocks + narration + order + beats)."""
    if not isinstance(script_doc, dict):
        return ""
    blocks = script_doc.get("blocks")
    if isinstance(blocks, list) and blocks:
        canonical = []
        for idx, b in enumerate(blocks, start=1):
            if not isinstance(b, dict):
                continue
            canonical.append({
                "block_id": str(b.get("block_id") or f"B{idx:02d}"),
                "order": int(b.get("order") or idx),
                "beat_type": str(b.get("beat_type") or b.get("tipo") or "").strip().lower(),
                "personaje": str(b.get("personaje") or "").strip().upper(),
                "narracion_exacta": _norm_spaces(str(b.get("narracion_exacta") or b.get("texto") or "")),
                "texto_pantalla": _norm_spaces(str(b.get("texto_pantalla") or "")),
            })
        payload = {
            "tema": _norm_spaces(str(script_doc.get("tema") or "")),
            "blocks": canonical,
        }
        blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(blob).hexdigest()
    return ""


def compute_project_script_hash(project_dir: str) -> tuple[str, int]:
    """Compute current script SHA-256 and script_version from disk without mutating files."""
    abs_dir = os.path.abspath(project_dir)
    sdoc = _read_json(os.path.join(abs_dir, "guion_estructurado.json"), None)
    manifest = load_manifest(abs_dir)
    if isinstance(sdoc, dict) and isinstance(sdoc.get("blocks"), list) and sdoc["blocks"]:
        shash = compute_script_hash_from_doc(sdoc)
        ver = int(sdoc.get("script_version") or 0)
        if ver <= 0:
            if manifest.get("current_script_hash") == shash and int(manifest.get("current_script_version") or 0) > 0:
                ver = int(manifest["current_script_version"])
            else:
                ver = max(1, int(manifest.get("current_script_version") or 0))
        return shash, ver

    pj = _read_json(os.path.join(abs_dir, "proyecto.json"), None)
    if isinstance(pj, dict) and isinstance(pj.get("partes_guion"), list) and pj["partes_guion"]:
        pseudo = {
            "tema": str((pj.get("idea") or {}).get("tema") or ""),
            "blocks": [
                {
                    "block_id": str(p.get("block_id") or f"B{i:02d}"),
                    "order": int(p.get("id") or i),
                    "beat_type": str(p.get("tipo") or ""),
                    "personaje": str(p.get("personaje") or ""),
                    "narracion_exacta": str(p.get("texto") or ""),
                    "texto_pantalla": "",
                }
                for i, p in enumerate(pj["partes_guion"], start=1)
                if isinstance(p, dict)
            ],
        }
        return compute_script_hash_from_doc(pseudo), max(1, int(manifest.get("current_script_version") or 1))

    md_path = os.path.join(abs_dir, "guion_completo_con_escenas.md")
    if os.path.isfile(md_path) and os.path.getsize(md_path) > 0:
        return sha256_file(md_path), max(1, int(manifest.get("current_script_version") or 1))

    return "", int(manifest.get("current_script_version") or 0)


def compute_project_audio_hash(project_dir: str) -> tuple[str, str]:
    """Return (sha256, relative_filename) for active project audio ('voz.mp3' preferred over 'voz_completa.wav')."""
    abs_dir = os.path.abspath(project_dir)
    for rel in ("voz.mp3", "voz_completa.wav"):
        full = os.path.join(abs_dir, rel)
        if os.path.isfile(full) and os.path.getsize(full) > 512:
            return sha256_file(full), rel
    return "", ""


def manifest_path(project_dir: str) -> str:
    return os.path.join(os.path.abspath(project_dir), MANIFEST_FILENAME)


def _empty_manifest(project_dir: str) -> dict[str, Any]:
    abs_dir = os.path.abspath(project_dir)
    return {
        "schema_version": 1,
        "project_id": os.path.basename(abs_dir),
        "managed_by": "fabrica_13",
        "current_script_version": 0,
        "current_script_hash": "",
        "current_audio_hash": "",
        "updated_at": _now_iso(),
        "artifacts": {},
        "history": [],
    }


def load_manifest(project_dir: str) -> dict[str, Any]:
    """Read-only load of ``artifact_manifest.json`` (never creates files on disk)."""
    abs_dir = os.path.abspath(project_dir)
    data = _read_json(manifest_path(abs_dir), None)
    if isinstance(data, dict) and isinstance(data.get("artifacts"), dict):
        return data
    return _empty_manifest(abs_dir)


def save_manifest(project_dir: str, manifest: dict[str, Any]) -> dict[str, Any]:
    abs_dir = os.path.abspath(project_dir)
    with _MANIFEST_LOCK:
        manifest["schema_version"] = 1
        manifest["project_id"] = os.path.basename(abs_dir)
        manifest["managed_by"] = "fabrica_13"
        manifest["updated_at"] = _now_iso()
        if isinstance(manifest.get("history"), list) and len(manifest["history"]) > 120:
            manifest["history"] = manifest["history"][-120:]
        atomic_write_json(manifest_path(abs_dir), manifest, indent=2)
        return manifest


def _resolve_artifact_file(abs_dir: str, artifact_type: str, explicit_rel: str = "") -> str:
    if explicit_rel:
        cand = explicit_rel if os.path.isabs(explicit_rel) else os.path.join(abs_dir, explicit_rel)
        if os.path.isfile(cand):
            return cand
    for rel in ARTIFACT_DEFAULT_FILES.get(artifact_type, ()):
        cand = os.path.join(abs_dir, rel)
        if os.path.isfile(cand):
            return cand
    return ""


def register_artifact(
    project_dir: str,
    artifact_type: str,
    file_path: str = "",
    *,
    script_version: int | None = None,
    script_hash: str = "",
    source_script_hash: str = "",
    source_audio_hash: str = "",
    generation_status: str = "vigente",
    dependency_hashes: dict[str, str] | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Record a deterministic versioned artifact entry in ``artifact_manifest.json``."""
    abs_dir = os.path.abspath(project_dir)
    with _MANIFEST_LOCK:
        manifest = load_manifest(abs_dir)
        cur_sh, cur_sv = compute_project_script_hash(abs_dir)
        eff_sh = str(script_hash or cur_sh or manifest.get("current_script_hash") or "")
        eff_sv = int(script_version if script_version is not None else (cur_sv or manifest.get("current_script_version") or 1))
        eff_src_sh = str(source_script_hash or eff_sh)

        resolved_abs = _resolve_artifact_file(abs_dir, artifact_type, file_path)
        rel_path = os.path.relpath(resolved_abs, abs_dir).replace("\\", "/") if resolved_abs else str(file_path or "").replace("\\", "/")
        art_hash = sha256_file(resolved_abs) if resolved_abs else ""

        if artifact_type == "audio" and art_hash:
            manifest["current_audio_hash"] = art_hash
        eff_audio_hash = str(source_audio_hash or "")
        if not eff_audio_hash and artifact_type in AUDIO_DEPENDENT_ARTIFACTS:
            eff_audio_hash = compute_project_audio_hash(abs_dir)[0] or str(manifest.get("current_audio_hash") or "")

        status_norm = str(generation_status or "vigente").strip().lower()
        if status_norm not in VALID_GENERATION_STATUSES:
            status_norm = "vigente"
        if not resolved_abs and status_norm == "vigente":
            status_norm = "faltante"

        ts = _now_iso()
        entry: dict[str, Any] = {
            "project_id": os.path.basename(abs_dir),
            "script_version": eff_sv,
            "script_hash": eff_sh,
            "artifact_type": str(artifact_type),
            "artifact_hash": art_hash,
            "source_script_hash": eff_src_sh,
            "source_audio_hash": eff_audio_hash,
            "file_path": rel_path,
            "creation_timestamp": ts,
            "generation_status": status_norm,
            "dependency_hashes": dict(dependency_hashes or {}),
        }
        if metadata:
            entry["metadata"] = dict(metadata)

        if artifact_type == "script" and eff_sh:
            manifest["current_script_hash"] = eff_sh
            manifest["current_script_version"] = eff_sv

        manifest["artifacts"][str(artifact_type)] = entry
        manifest.setdefault("history", []).append({
            "ts": ts,
            "action": "register",
            "artifact_type": str(artifact_type),
            "script_version": eff_sv,
            "script_hash": eff_sh[:16],
            "artifact_hash": art_hash[:16],
            "generation_status": status_norm,
        })
        save_manifest(abs_dir, manifest)
        return entry


def invalidate_artifacts(
    project_dir: str,
    artifact_types: tuple[str, ...] | list[str],
    reason: str,
    *,
    new_script_hash: str = "",
    new_script_version: int | None = None,
) -> list[str]:
    """Mark specified artifacts (both tracked and pre-existing untracked files on disk) as ``obsoleto``."""
    abs_dir = os.path.abspath(project_dir)
    invalidated: list[str] = []
    with _MANIFEST_LOCK:
        manifest = load_manifest(abs_dir)
        ts = _now_iso()
        if new_script_hash:
            manifest["current_script_hash"] = new_script_hash
        if new_script_version is not None and int(new_script_version) > 0:
            manifest["current_script_version"] = int(new_script_version)

        for atype in artifact_types:
            existing = manifest["artifacts"].get(atype)
            disk_file = _resolve_artifact_file(abs_dir, atype, (existing or {}).get("file_path", ""))
            if existing is None and not disk_file:
                continue
            if existing is None:
                # Untracked legacy/prior artifact already sitting on disk: record it explicitly as obsolete
                rel = os.path.relpath(disk_file, abs_dir).replace("\\", "/")
                existing = {
                    "project_id": os.path.basename(abs_dir),
                    "script_version": max(0, int(manifest.get("current_script_version") or 1) - 1),
                    "script_hash": "",
                    "artifact_type": atype,
                    "artifact_hash": sha256_file(disk_file),
                    "source_script_hash": "",
                    "source_audio_hash": "",
                    "file_path": rel,
                    "creation_timestamp": ts,
                    "generation_status": "obsoleto",
                    "dependency_hashes": {},
                }
            # Only invalidate if it does not already match the new script hash
            if new_script_hash and existing.get("source_script_hash") == new_script_hash and existing.get("generation_status") == "vigente":
                continue
            existing["generation_status"] = "obsoleto"
            existing["invalidated_at"] = ts
            existing["invalidation_reason"] = str(reason or "dependencia_modificada")[:240]
            manifest["artifacts"][atype] = existing
            invalidated.append(atype)

        if invalidated:
            manifest.setdefault("history", []).append({
                "ts": ts,
                "action": "invalidate",
                "artifacts": list(invalidated),
                "reason": str(reason or "")[:200],
                "current_script_hash": str(manifest.get("current_script_hash") or "")[:16],
                "current_script_version": int(manifest.get("current_script_version") or 0),
            })
            save_manifest(abs_dir, manifest)
    return invalidated


def record_script_version_and_invalidate(
    project_dir: str,
    script_doc: dict[str, Any],
    *,
    reason: str = "guion_actualizado",
) -> dict[str, Any]:
    """Compute canonical script hash/version, register script artifact, and cascade-invalidate dependents on change."""
    abs_dir = os.path.abspath(project_dir)
    with _MANIFEST_LOCK:
        manifest = load_manifest(abs_dir)
        prev_hash = str(manifest.get("current_script_hash") or "")
        prev_ver = int(manifest.get("current_script_version") or 0)
        new_hash = compute_script_hash_from_doc(script_doc)
        if not new_hash:
            return {
                "changed": False,
                "script_version": prev_ver,
                "script_hash": prev_hash,
                "previous_script_hash": prev_hash,
                "invalidated_artifacts": [],
                "invalidated_stages": [],
            }

        hash_changed = (prev_hash != new_hash)
        # Even on first registration (prev_hash == ""), any pre-existing untracked audio/subs/seo/render on disk
        # cannot be assumed to match this script and must be invalidated.
        if hash_changed:
            new_ver = prev_ver + 1 if prev_ver > 0 else max(1, int(script_doc.get("script_version") or 1))
        else:
            new_ver = max(1, prev_ver or int(script_doc.get("script_version") or 1))

        script_doc["script_version"] = new_ver
        script_doc["script_hash"] = new_hash
        script_doc["source_script_hash"] = new_hash

        manifest["current_script_hash"] = new_hash
        manifest["current_script_version"] = new_ver
        save_manifest(abs_dir, manifest)

        register_artifact(
            abs_dir,
            "script",
            "guion_estructurado.json",
            script_version=new_ver,
            script_hash=new_hash,
            source_script_hash=new_hash,
            generation_status="vigente",
            metadata={"total_words": int(script_doc.get("total_words") or 0), "blocks_count": len(script_doc.get("blocks") or [])},
        )

        invalidated_artifacts: list[str] = []
        invalidated_stages: list[str] = []
        if hash_changed:
            inv_reason = (
                f"{reason}: script_hash cambió ({prev_hash[:12] or 'sin_hash'} -> {new_hash[:12]})"
            )
            invalidated_artifacts = invalidate_artifacts(
                abs_dir,
                SCRIPT_DEPENDENT_ARTIFACTS,
                reason=inv_reason,
                new_script_hash=new_hash,
                new_script_version=new_ver,
            )
            # If prev_hash existed (genuine script change) OR obsolete artifacts were found on disk, invalidate downstream stages
            if prev_hash or invalidated_artifacts:
                invalidated_stages = list(SCRIPT_DEPENDENT_STAGES)

        return {
            "changed": hash_changed,
            "had_previous_script": bool(prev_hash),
            "script_version": new_ver,
            "script_hash": new_hash,
            "previous_script_hash": prev_hash,
            "invalidated_artifacts": invalidated_artifacts,
            "invalidated_stages": invalidated_stages,
        }


def on_audio_updated(project_dir: str, audio_rel: str = "", *, source_script_hash: str = "", script_version: int | None = None) -> dict[str, Any]:
    """Register new audio version and invalidate downstream audio-dependent artifacts if audio hash changed."""
    abs_dir = os.path.abspath(project_dir)
    with _MANIFEST_LOCK:
        manifest = load_manifest(abs_dir)
        prev_audio_hash = str(manifest.get("current_audio_hash") or "")
        cur_sh, cur_sv = compute_project_script_hash(abs_dir)
        eff_sh = str(source_script_hash or cur_sh)
        eff_sv = int(script_version if script_version is not None else cur_sv)
        new_audio_hash, detected_rel = compute_project_audio_hash(abs_dir)
        rel_use = audio_rel or detected_rel

        entry = register_artifact(
            abs_dir,
            "audio",
            rel_use,
            script_version=eff_sv,
            script_hash=eff_sh,
            source_script_hash=eff_sh,
            source_audio_hash=new_audio_hash,
            generation_status="vigente" if new_audio_hash else "faltante",
        )
        audio_changed = bool(new_audio_hash and prev_audio_hash != new_audio_hash)
        invalidated: list[str] = []
        if audio_changed:
            # Invalidate downstream artifacts that depended on older audio (excluding word_timestamps if written right alongside)
            downstream = [a for a in AUDIO_DEPENDENT_ARTIFACTS if a != "word_timestamps"]
            invalidated = invalidate_artifacts(
                abs_dir,
                downstream,
                reason=f"audio_hash cambió ({prev_audio_hash[:12] or 'sin_hash'} -> {new_audio_hash[:12]})",
            )
        return {
            "changed": audio_changed,
            "audio_hash": new_audio_hash,
            "previous_audio_hash": prev_audio_hash,
            "entry": entry,
            "invalidated_artifacts": invalidated,
            "invalidated_stages": list(AUDIO_DEPENDENT_STAGES) if audio_changed else [],
        }


def _embedded_hashes_for_file(abs_file: str) -> tuple[str, str]:
    """Extract embedded (source_script_hash, source_audio_hash) from known JSON artifacts if present."""
    if not abs_file or not abs_file.lower().endswith(".json"):
        return "", ""
    data = _read_json(abs_file, None)
    if not isinstance(data, dict):
        return "", ""
    ai = data.get("artifact_integrity") if isinstance(data.get("artifact_integrity"), dict) else {}
    src_sh = str(data.get("source_script_hash") or ai.get("source_script_hash") or data.get("script_hash") or ai.get("script_hash") or "")
    src_ah = str(data.get("source_audio_hash") or ai.get("source_audio_hash") or "")
    return src_sh, src_ah


def check_artifact_freshness(
    project_dir: str,
    artifact_type: str,
    *,
    require_audio_match: bool | None = None,
    file_path: str = "",
) -> dict[str, Any]:
    """Strictly verify whether an artifact on disk matches current script_hash (and audio_hash) by content hashes.

    NEVER relies solely on modification timestamps (mtime).
    """
    abs_dir = os.path.abspath(project_dir)
    manifest = load_manifest(abs_dir)
    cur_sh, cur_sv = compute_project_script_hash(abs_dir)
    cur_ah, _ = compute_project_audio_hash(abs_dir)
    entry = (manifest.get("artifacts") or {}).get(artifact_type)
    resolved = _resolve_artifact_file(abs_dir, artifact_type, file_path or (entry or {}).get("file_path", ""))

    if require_audio_match is None:
        require_audio_match = artifact_type in AUDIO_DEPENDENT_ARTIFACTS

    base = {
        "artifact_type": artifact_type,
        "exists_on_disk": bool(resolved),
        "file_path": os.path.relpath(resolved, abs_dir).replace("\\", "/") if resolved else "",
        "expected_script_hash": cur_sh,
        "expected_script_version": cur_sv,
        "expected_audio_hash": cur_ah,
        "actual_source_script_hash": "",
        "actual_source_audio_hash": "",
        "file_hash_matches": False,
    }

    if not resolved:
        return {**base, "fresh": False, "status": "faltante", "reason": f"Artefacto '{artifact_type}' no existe en disco."}

    disk_hash = sha256_file(resolved)
    emb_sh, emb_ah = _embedded_hashes_for_file(resolved)

    if not isinstance(entry, dict):
        # Not in manifest: if a structured script exists, an untracked file without matching embedded hash is NOT trusted!
        if cur_sh and emb_sh == cur_sh:
            if require_audio_match and cur_ah and emb_ah and emb_ah != cur_ah:
                return {
                    **base,
                    "actual_source_script_hash": emb_sh,
                    "actual_source_audio_hash": emb_ah,
                    "fresh": False,
                    "status": "obsoleto",
                    "reason": f"'{artifact_type}' pertenece a otro audio ({emb_ah[:12]} != {cur_ah[:12]}).",
                }
            return {
                **base,
                "actual_source_script_hash": emb_sh,
                "actual_source_audio_hash": emb_ah,
                "file_hash_matches": True,
                "fresh": True,
                "status": "vigente",
                "reason": "OK (verificado por hash embebido).",
            }
        if cur_sh:
            return {
                **base,
                "actual_source_script_hash": emb_sh,
                "actual_source_audio_hash": emb_ah,
                "fresh": False,
                "status": "sin_version",
                "reason": f"'{artifact_type}' existe en disco sin registro de versión/hash compatible con el guion actual ({cur_sh[:12]}).",
            }
        return {**base, "file_hash_matches": True, "fresh": True, "status": "vigente", "reason": "Sin guion estructurado registrado."}

    rec_status = str(entry.get("generation_status") or "").lower()
    rec_sh = str(entry.get("source_script_hash") or "")
    rec_ah = str(entry.get("source_audio_hash") or "")
    rec_file_hash = str(entry.get("artifact_hash") or "")
    hash_matches_disk = bool(rec_file_hash and rec_file_hash == disk_hash)

    base["actual_source_script_hash"] = rec_sh or emb_sh
    base["actual_source_audio_hash"] = rec_ah or emb_ah
    base["file_hash_matches"] = hash_matches_disk

    if rec_status == "obsoleto":
        return {
            **base,
            "fresh": False,
            "status": "obsoleto",
            "reason": str(entry.get("invalidation_reason") or f"'{artifact_type}' fue invalidado por cambio de dependencias."),
        }

    if rec_status in ("error", "fallido"):
        return {**base, "fresh": False, "status": rec_status, "reason": f"'{artifact_type}' tiene estado '{rec_status}'."}

    if rec_file_hash and not hash_matches_disk:
        return {
            **base,
            "fresh": False,
            "status": "obsoleto",
            "reason": f"El archivo en disco de '{artifact_type}' cambió fuera del manifiesto ({disk_hash[:12]} != {rec_file_hash[:12]}).",
        }

    if cur_sh and rec_sh != cur_sh:
        return {
            **base,
            "fresh": False,
            "status": "obsoleto",
            "reason": f"'{artifact_type}' fue generado con otra versión del guion ({rec_sh[:12] or 'ninguna'} != {cur_sh[:12]}).",
        }

    if emb_sh and cur_sh and emb_sh != cur_sh:
        return {
            **base,
            "fresh": False,
            "status": "obsoleto",
            "reason": f"Hash embebido de '{artifact_type}' no coincide con el guion actual ({emb_sh[:12]} != {cur_sh[:12]}).",
        }

    if require_audio_match and cur_ah:
        effective_ah = rec_ah or emb_ah
        if effective_ah and effective_ah != cur_ah:
            return {
                **base,
                "fresh": False,
                "status": "obsoleto",
                "reason": f"'{artifact_type}' pertenece a otro audio ({effective_ah[:12]} != {cur_ah[:12]}).",
            }
        if not effective_ah:
            return {
                **base,
                "fresh": False,
                "status": "obsoleto",
                "reason": f"'{artifact_type}' no registra hash de audio verificable frente al audio actual ({cur_ah[:12]}).",
            }

    return {**base, "fresh": True, "status": "vigente", "reason": "OK"}


def verify_project_integrity(project_dir: str) -> dict[str, Any]:
    """Audit consistency across all present artifacts in a project folder."""
    abs_dir = os.path.abspath(project_dir)
    cur_sh, cur_sv = compute_project_script_hash(abs_dir)
    cur_ah, cur_audio_file = compute_project_audio_hash(abs_dir)
    checks: dict[str, dict[str, Any]] = {}
    issues: list[dict[str, Any]] = []

    stage_by_artifact = {
        "audio": "audio",
        "word_timestamps": "audio",
        "subtitles_srt": "sincronizacion",
        "subtitles_vtt": "sincronizacion",
        "subtitles_ass": "sincronizacion",
        "subtitles_timestamps": "sincronizacion",
        "subtitles_remotion": "sincronizacion",
        "timeline": "montaje",
        "render": "montaje",
        "seo": "empaquetado",
        "thumbnail": "empaquetado",
    }

    for atype in (
        "audio",
        "word_timestamps",
        "subtitles_srt",
        "subtitles_vtt",
        "subtitles_ass",
        "subtitles_timestamps",
        "subtitles_remotion",
        "timeline",
        "render",
        "seo",
        "thumbnail",
    ):
        chk = check_artifact_freshness(abs_dir, atype)
        if atype == "timeline" and chk["exists_on_disk"] and chk["fresh"]:
            tl_val = validate_timeline_integrity(abs_dir, require_exists=False)
            if not tl_val["ok"]:
                chk = {
                    **chk,
                    "fresh": False,
                    "status": "obsoleto" if tl_val["code"] == "STALE_TIMELINE" else "error",
                    "reason": tl_val["detail"],
                }
        checks[atype] = chk
        if chk["exists_on_disk"] and not chk["fresh"]:
            issues.append({
                "artifact_type": atype,
                "status": chk["status"],
                "responsible_stage": stage_by_artifact.get(atype, "montaje"),
                "reason": chk["reason"],
            })

    return {
        "ok": len(issues) == 0,
        "project_id": os.path.basename(abs_dir),
        "current_script_version": cur_sv,
        "current_script_hash": cur_sh,
        "current_audio_file": cur_audio_file,
        "current_audio_hash": cur_ah,
        "issues": issues,
        "checks": checks,
    }


# ---------------------------------------------------------------------------
# Phase 2: Explicit Authority Separation (F13 vs Classic) & Project Lock
# ---------------------------------------------------------------------------

def is_f13_project(project_dir: str) -> bool:
    """Return True iff *project_dir* is managed by Factory 13 (expediente.json or explicit F13 marker)."""
    if not project_dir:
        return False
    abs_dir = os.path.abspath(project_dir)
    if os.path.isfile(os.path.join(abs_dir, "expediente.json")):
        return True
    pj = _read_json(os.path.join(abs_dir, "proyecto.json"), None)
    if isinstance(pj, dict):
        if str(pj.get("managed_by") or "").strip().lower() == "fabrica_13":
            return True
        if str(pj.get("project_authority") or "").strip().lower() == "fabrica_13":
            return True
        if bool(pj.get("classic_auto_orchestrator_blocked")):
            return True
    return False


def is_classic_project(project_dir: str) -> bool:
    """Return True iff *project_dir* is a Classic Factory project (proyecto.json and NOT F13)."""
    if not project_dir:
        return False
    abs_dir = os.path.abspath(project_dir)
    return os.path.isfile(os.path.join(abs_dir, "proyecto.json")) and not is_f13_project(abs_dir)


def _pid_is_alive(pid: int) -> bool:
    try:
        pid_int = int(pid)
    except (TypeError, ValueError):
        return False
    if pid_int <= 0:
        return False
    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.OpenProcess(0x1000, False, pid_int)
            if not handle:
                return False
            try:
                code = ctypes.c_ulong()
                if kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                    return int(code.value) == 259
                return False
            finally:
                kernel32.CloseHandle(handle)
        except Exception:
            return False
    try:
        os.kill(pid_int, 0)
        return True
    except OSError:
        return False


def get_project_orchestrator_lock(project_dir: str) -> dict[str, Any] | None:
    """Inspect active orchestrator lock for *project_dir* (in-process + lock file)."""
    abs_dir = os.path.abspath(project_dir)
    norm = os.path.normcase(os.path.realpath(abs_dir))
    with _PROJECT_ORCH_LOCK:
        mem = _ACTIVE_PROJECT_OWNERS.get(norm)
        if mem:
            return dict(mem)
    lock_file = os.path.join(abs_dir, LOCK_FILENAME)
    data = _read_json(lock_file, None)
    if isinstance(data, dict):
        pid = int(data.get("pid") or 0)
        if pid and _pid_is_alive(pid):
            return data
    return None


def acquire_project_orchestrator_lock(project_dir: str, owner: str) -> tuple[bool, str]:
    """Acquire exclusive orchestrator authority lock on *project_dir* to prevent concurrent dual orchestration."""
    abs_dir = os.path.abspath(project_dir)
    norm = os.path.normcase(os.path.realpath(abs_dir))
    my_pid = os.getpid()
    my_tid = threading.get_ident()
    with _PROJECT_ORCH_LOCK:
        if owner != "f13_delete" and os.path.isfile(os.path.join(abs_dir, ".f13-deleting")):
            return False, "Eliminación de expediente pendiente."
        mem = _ACTIVE_PROJECT_OWNERS.get(norm)
        if mem and mem["owner"] != owner:
            return False, f"Proyecto bloqueado por orquestador activo '{mem['owner']}' (PID {mem['pid']})."
        lock_file = os.path.join(abs_dir, LOCK_FILENAME)
        disk = _read_json(lock_file, None)
        if isinstance(disk, dict):
            other_pid = int(disk.get("pid") or 0)
            other_owner = str(disk.get("owner") or "")
            if other_pid and other_pid != my_pid and _pid_is_alive(other_pid):
                return False, f"Proyecto bloqueado por proceso '{other_owner}' (PID {other_pid})."
        rec = {
            "owner": str(owner),
            "pid": my_pid,
            "thread_id": my_tid,
            "acquired_at": _now_iso(),
            "depth": int((mem or {}).get("depth", 0)) + 1,
        }
        _ACTIVE_PROJECT_OWNERS[norm] = rec
        if os.path.isdir(abs_dir):
            try:
                atomic_write_json(lock_file, {k: v for k, v in rec.items() if k != "depth"}, indent=2)
            except OSError:
                pass
        return True, "OK"


def release_project_orchestrator_lock(project_dir: str, owner: str) -> None:
    """Release exclusive orchestrator lock held by *owner* on *project_dir*."""
    abs_dir = os.path.abspath(project_dir)
    norm = os.path.normcase(os.path.realpath(abs_dir))
    with _PROJECT_ORCH_LOCK:
        mem = _ACTIVE_PROJECT_OWNERS.get(norm)
        if mem and mem["owner"] == owner:
            depth = int(mem.get("depth", 1)) - 1
            if depth > 0:
                mem["depth"] = depth
                return
            _ACTIVE_PROJECT_OWNERS.pop(norm, None)
        lock_file = os.path.join(abs_dir, LOCK_FILENAME)
        disk = _read_json(lock_file, None)
        if isinstance(disk, dict) and int(disk.get("pid") or 0) == os.getpid() and str(disk.get("owner") or "") == owner:
            try:
                os.remove(lock_file)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Phase 4: Mode-Aware Pre-Render Validation (Flow-required vs Motion-only)
# ---------------------------------------------------------------------------

def detect_project_visual_mode(project_dir: str, dossier: dict[str, Any] | None = None) -> dict[str, Any]:
    """Determine whether *project_dir* requires Flow visual assets or is a valid Motion-only project."""
    abs_dir = os.path.abspath(project_dir)
    dos = dossier if isinstance(dossier, dict) else (_read_json(os.path.join(abs_dir, "expediente.json"), {}) or {})

    explicit_mode = str(
        dos.get("visual_mode")
        or dos.get("production_mode")
        or dos.get("render_mode")
        or ""
    ).strip().lower()

    sb = _read_json(os.path.join(abs_dir, "storyboard_continuidad.json"), None)
    escenas = _read_json(os.path.join(abs_dir, "escenas_arte.json"), None)

    if explicit_mode in ("motion_only", "motion-only", "remotion_only"):
        return {
            "project_mode": "motion_only",
            "flow_required": False,
            "required_flow_scenes": [],
            "reason": "Modo explícito motion_only declarado en el expediente.",
        }

    if isinstance(sb, dict) and str(sb.get("visual_mode") or sb.get("production_mode") or "").strip().lower() in ("motion_only", "motion-only", "remotion_only"):
        return {
            "project_mode": "motion_only",
            "flow_required": False,
            "required_flow_scenes": [],
            "reason": "Modo explícito motion_only declarado en storyboard_continuidad.json.",
        }

    # Build map of recurso_visual from escenas_arte.json when present
    recurso_by_num: dict[int, str] = {}
    if isinstance(escenas, list):
        for s in escenas:
            if isinstance(s, dict):
                num = int(s.get("escena_num") or 0)
                if num > 0:
                    recurso_by_num[num] = str(s.get("recurso_visual") or "FLOW_IMAGE").strip().upper()

    required_scenes: list[dict[str, Any]] = []
    if isinstance(sb, dict) and isinstance(sb.get("scenes"), list) and sb["scenes"]:
        for sc in sb["scenes"]:
            if not isinstance(sc, dict):
                continue
            num = int(sc.get("escena_num") or 0)
            rv = str(sc.get("recurso_visual") or recurso_by_num.get(num) or "FLOW_IMAGE").strip().upper()
            if rv in ("FLOW_IMAGE", "FLOW_VIDEO", "EXTERNAL_IMAGE"):
                required_scenes.append({
                    "scene_id": str(sc.get("scene_id") or f"SC_{num:03d}"),
                    "escena_num": num,
                    "recurso_visual": rv,
                })
        if required_scenes:
            return {
                "project_mode": "flow_required",
                "flow_required": True,
                "required_flow_scenes": required_scenes,
                "reason": f"Storyboard exige {len(required_scenes)} escena(s) de imagen Flow.",
            }
        return {
            "project_mode": "motion_only",
            "flow_required": False,
            "required_flow_scenes": [],
            "reason": "Todas las escenas del storyboard son recursos Motion/Remotion (0 escenas Flow requeridas).",
        }

    if isinstance(escenas, list) and escenas:
        for idx, s in enumerate(escenas, start=1):
            if not isinstance(s, dict):
                continue
            num = int(s.get("escena_num") or idx)
            rv = str(s.get("recurso_visual") or "FLOW_IMAGE").strip().upper()
            if rv in ("FLOW_IMAGE", "FLOW_VIDEO", "EXTERNAL_IMAGE"):
                required_scenes.append({
                    "scene_id": f"SC_{num:03d}",
                    "escena_num": num,
                    "recurso_visual": rv,
                })
        if required_scenes:
            return {
                "project_mode": "flow_required",
                "flow_required": True,
                "required_flow_scenes": required_scenes,
                "reason": f"escenas_arte.json exige {len(required_scenes)} escena(s) Flow.",
            }
        return {
            "project_mode": "motion_only",
            "flow_required": False,
            "required_flow_scenes": [],
            "reason": "escenas_arte.json no requiere imágenes Flow.",
        }

    # Neither storyboard nor escenas_arte exists: treat as motion_only if stage produccion isn't pending_external
    prod_st = str(((dos.get("stages") or {}).get("produccion") or {}).get("status") or "")
    if prod_st in ("pendiente_produccion_externa", "pendiente_generacion_externa"):
        return {
            "project_mode": "flow_required",
            "flow_required": True,
            "required_flow_scenes": [],
            "reason": "La etapa 'produccion' figura pendiente de producción externa.",
        }
    return {
        "project_mode": "motion_only",
        "flow_required": False,
        "required_flow_scenes": [],
        "reason": "Sin escenas Flow declaradas; modo Motion-only aplicable.",
    }


def _find_valid_scene_media(abs_dir: str, scene_num: int) -> str:
    media_dir = os.path.join(abs_dir, "media")
    if not os.path.isdir(media_dir):
        return ""
    for ext in ("mp4", "png", "jpg", "jpeg", "webp"):
        cand = os.path.join(media_dir, f"escena_{scene_num:03d}.{ext}")
        if os.path.isfile(cand) and os.path.getsize(cand) > 512:
            return cand
    return ""


def _has_nonempty_word_timestamps(abs_dir: str) -> bool:
    data = _read_json(os.path.join(abs_dir, "word_timestamps.json"), None)
    if isinstance(data, list):
        return len(data) > 0
    if isinstance(data, dict):
        return bool(data.get("words") or data.get("segments"))
    return False


def _has_nonempty_subtitle_cues(abs_dir: str) -> bool:
    data = _read_json(os.path.join(abs_dir, "subtitulos_timestamps.json"), None)
    return isinstance(data, dict) and isinstance(data.get("cues"), list) and len(data["cues"]) > 0


def validate_timeline_integrity(
    project_dir: str,
    *,
    require_exists: bool = True,
    timeline_obj: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify existence, schema v2 structural validity, tamper integrity, and dependency freshness of timeline_central.json.

    Never relies solely on file modification timestamps (mtime). Checks content hashes
    against current script, audio, word_timestamps.json, and subtitulos_timestamps.json.
    """
    abs_dir = os.path.abspath(project_dir)
    tl_path = os.path.join(abs_dir, "timeline_central.json")
    has_manifest = os.path.isfile(manifest_path(abs_dir))
    gdoc = _read_json(os.path.join(abs_dir, "guion_estructurado.json"), None)
    is_versioned = bool(has_manifest or (isinstance(gdoc, dict) and gdoc.get("script_hash")))
    strict_f13 = bool(is_versioned or is_f13_project(abs_dir))
    cur_sh, cur_sv = compute_project_script_hash(abs_dir)
    cur_ah, _ = compute_project_audio_hash(abs_dir)

    def _fail(code: str, detail: str, stale_deps: list[str] | None = None) -> dict[str, Any]:
        return {
            "ok": False,
            "code": code,
            "required_stage": "montaje",
            "missing_resources": ["timeline_central.json"],
            "stale_artifacts": list(dict.fromkeys(["timeline", *(stale_deps or [])])),
            "stale_dependencies": list(stale_deps or []),
            "detail": detail,
        }

    # 1. Load timeline document (or validate caller-provided versioned object)
    if timeline_obj is None:
        if not os.path.isfile(tl_path) or os.path.getsize(tl_path) <= 0:
            if not require_exists:
                return {
                    "ok": True,
                    "code": "OK",
                    "exists": False,
                    "required_stage": "",
                    "missing_resources": [],
                    "stale_artifacts": [],
                    "stale_dependencies": [],
                    "detail": "Sin timeline_central.json en disco (no requerida aún).",
                }
            return _fail(
                "MISSING_TIMELINE",
                "Render bloqueado: falta timeline_central.json en el proyecto. Ejecutá la dirección de montaje (etapa 'montaje') antes de renderizar.",
            )
        try:
            with open(tl_path, encoding="utf-8") as fh:
                doc = json.load(fh)
        except (OSError, ValueError) as exc:
            return _fail(
                "INVALID_TIMELINE",
                f"Render bloqueado: timeline_central.json está corrupta o no es JSON válido ({exc}). Re-ejecutá la etapa 'montaje'.",
            )
    else:
        doc = timeline_obj

    # 2. Structural schema v2 completeness check
    if not isinstance(doc, dict):
        return _fail(
            "INVALID_TIMELINE",
            "Render bloqueado: timeline_central.json no tiene un objeto JSON válido. Re-ejecutá la etapa 'montaje'.",
        )
    try:
        import timeline_engine
    except ModuleNotFoundError as exc:
        return _fail("LEGACY_TIMELINE_VALIDATOR_UNAVAILABLE",
                     f"El validador de timeline histórico requiere {exc.name}. "
                     "La ruta de composición nativa no depende de ese módulo.")
    val = timeline_engine.validate_timeline(doc)
    if not val.get("ok"):
        errs = "; ".join(str(e) for e in (val.get("errors") or ["estructura inválida"])[:3])
        return _fail(
            "INVALID_TIMELINE",
            f"Render bloqueado: timeline_central.json está incompleta o corrupta ({errs}). Re-ejecutá la etapa 'montaje'.",
        )

    # 3. Internal content_sha256 tamper verification
    declared_sha = str(doc.get("content_sha256") or "").strip()
    if declared_sha:
        recomputed_sha = timeline_engine.compute_timeline_hash(doc)
        if recomputed_sha != declared_sha:
            return _fail(
                "STALE_TIMELINE",
                f"Render bloqueado: timeline_central.json fue alterada externamente (content_sha256 {recomputed_sha[:12]} != {declared_sha[:12]}). Re-ejecutá la etapa 'montaje'.",
                stale_deps=["timeline_content"],
            )

    # 4. Manifest & script/audio hash freshness verification
    manifest = load_manifest(abs_dir)
    entry = (manifest.get("artifacts") or {}).get("timeline")
    in_ver = doc.get("input_versions") if isinstance(doc.get("input_versions"), dict) else {}
    ai_block = doc.get("artifact_integrity") if isinstance(doc.get("artifact_integrity"), dict) else {}

    if timeline_obj is None:
        if strict_f13 or isinstance(entry, dict):
            tl_chk = check_artifact_freshness(abs_dir, "timeline")
            if not tl_chk["fresh"]:
                return _fail(
                    "STALE_TIMELINE",
                    f"Render bloqueado: timeline_central.json está obsoleta o sin versión verificable ({tl_chk['reason']}). Re-ejecutá la etapa 'montaje'.",
                    stale_deps=["timeline"],
                )
    else:
        # Explicit timeline object (e.g., timeline_version=v001 requested directly)
        if strict_f13 and cur_sh:
            obj_sh = str(
                ai_block.get("source_script_hash")
                or ai_block.get("script_hash")
                or in_ver.get("source_script_hash")
                or in_ver.get("script_hash")
                or ""
            )
            if obj_sh != cur_sh:
                return _fail(
                    "STALE_TIMELINE",
                    f"Render bloqueado: la versión de timeline solicitada (v{doc.get('timeline_version', '?')}) corresponde a otra versión del guion ({obj_sh[:12] or 'sin_hash'} != {cur_sh[:12]}). Re-ejecutá la etapa 'montaje'.",
                    stale_deps=["script"],
                )
            if cur_ah:
                obj_ah = str(ai_block.get("source_audio_hash") or in_ver.get("source_audio_hash") or "")
                if obj_ah != cur_ah:
                    return _fail(
                        "STALE_TIMELINE",
                        f"Render bloqueado: la versión de timeline solicitada (v{doc.get('timeline_version', '?')}) corresponde a otro audio ({obj_ah[:12] or 'sin_hash'} != {cur_ah[:12]}). Re-ejecutá la etapa 'montaje'.",
                        stale_deps=["audio"],
                    )

    # 5. Upstream dependency hashes (word_timestamps.json & subtitulos_timestamps.json)
    if strict_f13 or isinstance(entry, dict) or bool(in_ver):
        dep_hashes = (entry.get("dependency_hashes") if (timeline_obj is None and isinstance(entry, dict)) else {}) or {}
        cur_wt_hash = sha256_file(os.path.join(abs_dir, "word_timestamps.json"))
        cur_sub_hash = sha256_file(os.path.join(abs_dir, "subtitulos_timestamps.json"))

        rec_wt = str(dep_hashes.get("word_timestamps") or in_ver.get("word_timestamps_hash") or "")
        if rec_wt and rec_wt != cur_wt_hash:
            return _fail(
                "STALE_TIMELINE",
                f"Render bloqueado: timeline_central.json depende de otra versión de word_timestamps.json ({rec_wt[:12]} != {cur_wt_hash[:12] or 'ausente'}). Re-ejecutá la etapa 'montaje'.",
                stale_deps=["word_timestamps"],
            )
        if not rec_wt and cur_wt_hash and _has_nonempty_word_timestamps(abs_dir):
            return _fail(
                "STALE_TIMELINE",
                "Render bloqueado: timeline_central.json fue generada antes de existir word_timestamps.json vigente. Re-ejecutá la etapa 'montaje'.",
                stale_deps=["word_timestamps"],
            )

        rec_sub = str(dep_hashes.get("subtitles_timestamps") or in_ver.get("subtitles_timestamps_hash") or "")
        if rec_sub and rec_sub != cur_sub_hash:
            return _fail(
                "STALE_TIMELINE",
                f"Render bloqueado: timeline_central.json depende de otra versión de subtitulos_timestamps.json ({rec_sub[:12]} != {cur_sub_hash[:12] or 'ausente'}). Re-ejecutá la etapa 'montaje'.",
                stale_deps=["subtitles_timestamps"],
            )
        if not rec_sub and cur_sub_hash and _has_nonempty_subtitle_cues(abs_dir):
            return _fail(
                "STALE_TIMELINE",
                "Render bloqueado: timeline_central.json fue generada antes de existir subtitulos_timestamps.json vigente. Re-ejecutá la etapa 'montaje'.",
                stale_deps=["subtitles_timestamps"],
            )

        # 6. Audiovisual engine fingerprint verification (when recorded on timeline/manifest)
        rec_av_fp = str(
            dep_hashes.get("audiovisual_engine")
            or in_ver.get("audiovisual_engine_fingerprint")
            or ai_block.get("audiovisual_engine_fingerprint")
            or ((entry.get("metadata") or {}).get("audiovisual_engine_fingerprint") if (timeline_obj is None and isinstance(entry, dict)) else "")
            or ""
        ).strip()
        if rec_av_fp:
            cur_av_fp = compute_audiovisual_engine_fingerprint()
            if rec_av_fp != cur_av_fp:
                return _fail(
                    "STALE_TIMELINE",
                    f"timeline_central.json fue generada con una versión previa del motor audiovisual ({rec_av_fp[:12]} != {cur_av_fp[:12]}). Reconstruí la etapa 'montaje' preservando guion y audio.",
                    stale_deps=["audiovisual_engine"],
                )

    return {
        "ok": True,
        "code": "OK",
        "exists": True,
        "timeline_version": int(doc.get("timeline_version") or 1),
        "script_version": cur_sv,
        "required_stage": "",
        "missing_resources": [],
        "stale_artifacts": [],
        "stale_dependencies": [],
        "detail": "Timeline verificada y vigente.",
    }


def evaluate_render_preconditions(
    project_dir: str,
    dossier: dict[str, Any] | None = None,
    *,
    check_artifacts: bool = True,
    check_visuals: bool = True,
    require_timeline: bool = True,
) -> dict[str, Any]:
    """Evaluate all pre-render gates (Flow asset completeness + artifact hash freshness + timeline integrity)."""
    abs_dir = os.path.abspath(project_dir)
    mode_info = detect_project_visual_mode(abs_dir, dossier=dossier)
    proj_mode = mode_info["project_mode"]

    # 1. Visual resource completeness for Flow-required projects (skipped only for direction-only checks)
    if check_visuals and mode_info["flow_required"]:
        req_scenes = mode_info["required_flow_scenes"]
        missing_resources: list[str] = []
        duplicate_resources: list[str] = []
        seen_hashes: dict[str, str] = {}

        if not req_scenes:
            # Stage marked pending external without scene list
            return {
                "ok": False,
                "code": "MISSING_FLOW_ASSETS",
                "project_mode": proj_mode,
                "required_stage": "produccion",
                "missing_resources": ["Escenas visuales de Flow pendientes de generar"],
                "stale_artifacts": [],
                "detail": "Render bloqueado: la etapa 'produccion' tiene recursos visuales obligatorios de Flow pendientes.",
            }

        for sc in req_scenes:
            num = int(sc["escena_num"])
            sid = str(sc["scene_id"])
            found = _find_valid_scene_media(abs_dir, num)
            if not found:
                missing_resources.append(f"{sid} (media/escena_{num:03d}.png)")
                continue
            fh = sha256_file(found)
            if fh in seen_hashes:
                duplicate_resources.append(f"{sid} duplica exactamente {seen_hashes[fh]}")
            else:
                seen_hashes[fh] = sid

        if missing_resources or duplicate_resources:
            all_missing = missing_resources + duplicate_resources
            code = "MISSING_FLOW_ASSETS" if missing_resources else "DUPLICATE_OR_INVALID_FLOW_ASSETS"
            return {
                "ok": False,
                "code": code,
                "project_mode": proj_mode,
                "required_stage": "produccion",
                "missing_resources": all_missing,
                "stale_artifacts": [],
                "detail": (
                    f"Render bloqueado ({proj_mode}): faltan o son inválidos {len(all_missing)}/{len(req_scenes)} "
                    f"recursos visuales obligatorios de Flow ({', '.join(all_missing[:5])}"
                    f"{'...' if len(all_missing) > 5 else ''}). Completá la etapa 'produccion'."
                ),
            }

    # 2. Artifact version/hash integrity checks (audio, word_timestamps, subtitles)
    if check_artifacts:
        cur_sh, _ = compute_project_script_hash(abs_dir)
        if cur_sh:
            # Audio freshness (if audio exists on disk)
            aud_chk = check_artifact_freshness(abs_dir, "audio")
            if aud_chk["exists_on_disk"] and not aud_chk["fresh"]:
                return {
                    "ok": False,
                    "code": "STALE_AUDIO",
                    "project_mode": proj_mode,
                    "required_stage": "audio",
                    "missing_resources": [aud_chk["file_path"] or "voz.mp3"],
                    "stale_artifacts": ["audio"],
                    "detail": f"Render bloqueado: el audio en disco está obsoleto respecto al guion vigente ({aud_chk['reason']}). Regenerá la etapa 'audio'.",
                }

            # Word timestamps freshness (if word_timestamps.json exists on disk)
            wt_chk = check_artifact_freshness(abs_dir, "word_timestamps")
            if wt_chk["exists_on_disk"] and not wt_chk["fresh"]:
                return {
                    "ok": False,
                    "code": "STALE_WORD_TIMESTAMPS",
                    "project_mode": proj_mode,
                    "required_stage": "audio",
                    "missing_resources": ["word_timestamps.json"],
                    "stale_artifacts": ["word_timestamps"],
                    "detail": f"Render bloqueado: word_timestamps.json no corresponde al guion/audio vigente ({wt_chk['reason']}). Regenerá 'audio'.",
                }

            # Subtitles freshness (if any subtitle artifact exists on disk)
            stale_subs = []
            stale_reasons = []
            for stype in ("subtitles_timestamps", "subtitles_remotion", "subtitles_srt", "subtitles_vtt", "subtitles_ass"):
                schk = check_artifact_freshness(abs_dir, stype)
                if schk["exists_on_disk"] and not schk["fresh"]:
                    stale_subs.append(stype)
                    stale_reasons.append(f"{stype}: {schk['reason']}")
            if stale_subs:
                return {
                    "ok": False,
                    "code": "STALE_SUBTITLES",
                    "project_mode": proj_mode,
                    "required_stage": "sincronizacion",
                    "missing_resources": stale_subs,
                    "stale_artifacts": stale_subs,
                    "detail": f"Render bloqueado: subtítulos obsoletos ({'; '.join(stale_reasons[:3])}). Re-ejecutá la etapa 'sincronizacion'.",
                }

        # 3. Timeline existence, structural completeness, and hash freshness (H1)
        if require_timeline:
            tl_chk = validate_timeline_integrity(abs_dir, require_exists=True)
            if not tl_chk["ok"]:
                return {
                    "ok": False,
                    "code": tl_chk["code"],
                    "project_mode": proj_mode,
                    "required_stage": tl_chk["required_stage"],
                    "missing_resources": tl_chk["missing_resources"],
                    "stale_artifacts": tl_chk["stale_artifacts"],
                    "detail": tl_chk["detail"],
                }

    return {
        "ok": True,
        "code": "OK",
        "project_mode": proj_mode,
        "required_stage": "",
        "missing_resources": [],
        "stale_artifacts": [],
        "detail": f"Requisitos pre-render verificados ({proj_mode}).",
    }


def evaluate_approval_preconditions(
    project_dir: str,
    dossier: dict[str, Any] | None = None,
    *,
    strict_approval: bool = True,
) -> dict[str, Any]:
    """Verify hash-based integrity and freshness of final artifacts before recording human approval (H4).

    Preserves compatibility with pre-P0 legacy projects lacking ``artifact_manifest.json``
    and ``script_hash`` in ``guion_estructurado.json``.
    """
    abs_dir = os.path.abspath(project_dir)
    has_manifest = os.path.isfile(manifest_path(abs_dir))
    gdoc = _read_json(os.path.join(abs_dir, "guion_estructurado.json"), None)
    is_versioned = bool(has_manifest or (isinstance(gdoc, dict) and gdoc.get("script_hash")))

    if not is_versioned:
        return {
            "ok": True,
            "code": "LEGACY_UNVERSIONED",
            "invalid_artifacts": [],
            "invalid_artifact_types": [],
            "detail": "Proyecto legado sin manifiesto de hashes: compatibilidad preservada.",
        }

    manifest = load_manifest(abs_dir)
    arts = manifest.get("artifacts") or {}
    invalid: list[dict[str, str]] = []

    # 1. Final MP4 render (mandatory)
    r_chk = check_artifact_freshness(abs_dir, "render")
    if not r_chk["fresh"]:
        invalid.append({
            "artifact_type": "render",
            "file": r_chk.get("file_path") or "video_final_1080p.mp4",
            "status": str(r_chk.get("status") or "obsoleto"),
            "reason": str(r_chk.get("reason") or "video_final_1080p.mp4 obsoleto o alterado."),
        })
    else:
        r_entry = arts.get("render") if isinstance(arts.get("render"), dict) else {}
        r_deps = r_entry.get("dependency_hashes") if isinstance(r_entry.get("dependency_hashes"), dict) else {}
        rec_tl_hash = str(r_deps.get("timeline") or "")
        cur_tl_hash = sha256_file(os.path.join(abs_dir, "timeline_central.json"))
        if rec_tl_hash and cur_tl_hash and rec_tl_hash != cur_tl_hash:
            invalid.append({
                "artifact_type": "render",
                "file": "video_final_1080p.mp4",
                "status": "obsoleto",
                "reason": (
                    f"video_final_1080p.mp4 fue renderizado desde otra timeline "
                    f"({rec_tl_hash[:12]} != {cur_tl_hash[:12]})."
                ),
            })

    # 2. SEO packaging (mandatory under strict_approval or if present on disk)
    seo_chk = check_artifact_freshness(abs_dir, "seo")
    if (strict_approval or seo_chk["exists_on_disk"]) and not seo_chk["fresh"]:
        invalid.append({
            "artifact_type": "seo",
            "file": seo_chk.get("file_path") or "empaque_seo.json",
            "status": str(seo_chk.get("status") or "obsoleto"),
            "reason": str(seo_chk.get("reason") or "empaque_seo.json obsoleto o alterado."),
        })

    # 3. Timeline consistency (when present on disk or tracked in manifest)
    tl_tracked = "timeline" in arts
    tl_exists = os.path.isfile(os.path.join(abs_dir, "timeline_central.json"))
    if tl_exists or tl_tracked:
        tl_val = validate_timeline_integrity(abs_dir, require_exists=tl_tracked)
        if not tl_val["ok"]:
            invalid.append({
                "artifact_type": "timeline",
                "file": "timeline_central.json",
                "status": str(tl_val.get("code") or "STALE_TIMELINE"),
                "reason": str(tl_val.get("detail") or "timeline_central.json obsoleta o alterada."),
            })

    # 4. QA report consistency (when present on disk or tracked in manifest)
    qa_tracked = "qa" in arts
    qa_chk = check_artifact_freshness(abs_dir, "qa")
    if (qa_chk["exists_on_disk"] or qa_tracked) and not qa_chk["fresh"]:
        invalid.append({
            "artifact_type": "qa",
            "file": qa_chk.get("file_path") or "qa_report.json",
            "status": str(qa_chk.get("status") or "obsoleto"),
            "reason": str(qa_chk.get("reason") or "qa_report.json obsoleto o alterado."),
        })

    # 5. Selected thumbnail consistency (when tracked in manifest)
    if "thumbnail" in arts:
        emp = _read_json(os.path.join(abs_dir, "empaque_seo.json"), {}) or {}
        sel_thumb = str(emp.get("selected_thumbnail_file") or "")
        th_chk = check_artifact_freshness(abs_dir, "thumbnail", file_path=sel_thumb)
        if not th_chk["fresh"]:
            invalid.append({
                "artifact_type": "thumbnail",
                "file": th_chk.get("file_path") or sel_thumb or "miniatura_final.png",
                "status": str(th_chk.get("status") or "obsoleto"),
                "reason": str(th_chk.get("reason") or "miniatura seleccionada obsoleta o alterada."),
            })

    if invalid:
        names = [x["artifact_type"] for x in invalid]
        summary = "; ".join(f"{x['artifact_type']} ({x['file']}): {x['reason']}" for x in invalid)
        return {
            "ok": False,
            "code": "STALE_OR_TAMPERED_ARTIFACTS",
            "invalid_artifacts": invalid,
            "invalid_artifact_types": names,
            "detail": (
                f"Aprobación bloqueada: artefacto(s) obsoleto(s) o alterado(s) [{', '.join(names)}]. "
                f"{summary}"
            ),
        }

    return {
        "ok": True,
        "code": "OK",
        "invalid_artifacts": [],
        "invalid_artifact_types": [],
        "detail": "Integridad y frescura de artefactos verificadas para aprobación humana.",
    }


def _verify_mp4_file_integrity(abs_dir: str) -> dict:
    import security_utils
    mp4_path = os.path.join(abs_dir, "video_final_1080p.mp4")
    if not security_utils.is_safe_subpath_no_reparse(abs_dir, mp4_path, must_not_equal_base=True, allow_missing_leaf=False):
        return {"ok": False, "exists": False, "size_bytes": 0, "reason": "Falta video_final_1080p.mp4 o ruta inválida."}
    if not os.path.isfile(mp4_path):
        return {"ok": False, "exists": False, "size_bytes": 0, "reason": "Falta video_final_1080p.mp4."}
    try:
        sz = os.path.getsize(mp4_path)
        if sz <= 10000:
            return {"ok": False, "exists": True, "size_bytes": sz, "reason": f"video_final_1080p.mp4 demasiado pequeño ({sz} bytes)."}
        with open(mp4_path, "rb") as fh:
            head = fh.read(32)
        if b"ftyp" not in head[:24]:
            return {"ok": False, "exists": True, "size_bytes": sz, "reason": "video_final_1080p.mp4 no contiene cabecera ISO BMFF/ftyp válida."}
        return {"ok": True, "exists": True, "size_bytes": sz, "sha256": sha256_file(mp4_path), "reason": "ok"}
    except OSError as exc:
        return {"ok": False, "exists": True, "size_bytes": 0, "reason": f"Error leyendo MP4: {exc}"}


def _verify_miniatura_final_integrity(abs_dir: str) -> dict:
    import security_utils
    thumb_path = os.path.join(abs_dir, "miniatura_final.png")
    if not security_utils.is_safe_subpath_no_reparse(abs_dir, thumb_path, must_not_equal_base=True, allow_missing_leaf=False):
        return {"ok": False, "exists": False, "size_bytes": 0, "reason": "Falta miniatura_final.png o ruta inválida."}
    if not os.path.isfile(thumb_path):
        return {"ok": False, "exists": False, "size_bytes": 0, "reason": "Falta miniatura_final.png."}
    try:
        sz = os.path.getsize(thumb_path)
        if sz <= 1024:
            return {"ok": False, "exists": True, "size_bytes": sz, "reason": f"miniatura_final.png inválida ({sz} bytes)."}
        from PIL import Image
        with Image.open(thumb_path) as im:
            im.verify()
        with Image.open(thumb_path) as im2:
            w, h = im2.size
        if w < 320 or h < 180:
            return {"ok": False, "exists": True, "size_bytes": sz, "reason": f"Resolución insuficiente en miniatura_final.png ({w}x{h})."}
        return {"ok": True, "exists": True, "size_bytes": sz, "width": w, "height": h, "sha256": sha256_file(thumb_path), "reason": "ok"}
    except Exception as exc:
        return {"ok": False, "exists": True, "size_bytes": 0, "reason": f"miniatura_final.png ilegible: {exc}"}


def evaluate_integral_delivery_state(
    project_dir: str,
    dossier: dict | None = None,
    *,
    include_m3: bool = True,
) -> dict:
    """Single read-only source of truth for F13 integral delivery, private review, M3, and H4 status.

    Guarantees:
    - Never marks delivery_ready=True if MP4, QA, SEO, miniatura_final.png, or artifact manifest is missing/corrupt/stale.
    - Keeps private_review_ready strictly independent from commercial M3 rights and H4 publication approval.
    - Never auto-approves commercial rights or publishes content.
    """
    abs_dir = os.path.abspath(project_dir)
    if dossier is None:
        dossier = _read_json(os.path.join(abs_dir, "expediente.json"), {}) or {}
    stages = dossier.get("stages") or {}

    def _stage_complete(sid: str) -> bool:
        row = stages.get(sid) or {}
        return row.get("status") == "completado" and not row.get("invalidated")

    manifest = load_manifest(abs_dir).get("artifacts") or {}
    integrity = verify_project_integrity(abs_dir)
    manifest_ok = bool(integrity.get("ok"))

    mp4_file = _verify_mp4_file_integrity(abs_dir)
    render_entry = manifest.get("render") or {}
    render_hash = str(render_entry.get("artifact_hash") or "")
    render_fresh = bool(render_hash and check_artifact_freshness(abs_dir, "render")["fresh"])
    mp4_ready = bool(_stage_complete("montaje") and mp4_file["ok"] and render_fresh)

    qa_doc = _read_json(os.path.join(abs_dir, "qa_report.json"), {}) or {}
    qa_entry = manifest.get("qa") or {}
    systemic_av = qa_doc.get("systemic_av_qa") if isinstance(qa_doc.get("systemic_av_qa"), dict) else {}
    systemic_av_ok = len(systemic_av.get("critical_blockers") or []) == 0 and (systemic_av.get("ok", True) is not False)
    qa_verdict_ok = (str((qa_entry.get("metadata") or {}).get("verdict") or qa_doc.get("verdict") or "") == "aprobado")
    qa_passed = bool(
        mp4_ready
        and _stage_complete("control_calidad")
        and (qa_entry.get("dependency_hashes") or {}).get("render") == render_hash
        and qa_verdict_ok
        and systemic_av_ok
        and check_artifact_freshness(abs_dir, "qa")["fresh"]
    )

    emp_doc = _read_json(os.path.join(abs_dir, "empaque_seo.json"), {}) or {}
    seo_fields_ok = bool(
        str(emp_doc.get("titulo_ganador") or emp_doc.get("titulo_seleccionado") or "").strip()
        and str(emp_doc.get("descripcion") or emp_doc.get("descripcion_seo") or "").strip()
    )
    seo_ready = bool(
        _stage_complete("empaquetado")
        and seo_fields_ok
        and check_artifact_freshness(abs_dir, "seo")["fresh"]
    )

    thumb_file = _verify_miniatura_final_integrity(abs_dir)
    thumb_fresh = bool(
        "thumbnail" in manifest
        and check_artifact_freshness(abs_dir, "thumbnail", file_path="miniatura_final.png")["fresh"]
    )
    thumbnail_ready = bool(_stage_complete("empaquetado") and thumb_file["ok"] and thumb_fresh)

    missing_deliverables: list[str] = []
    if not mp4_ready:
        missing_deliverables.append("video_final_1080p.mp4")
    if not qa_passed:
        missing_deliverables.append("qa_report.json")
    if not seo_ready:
        missing_deliverables.append("empaque_seo.json")
    if not thumbnail_ready:
        missing_deliverables.append("miniatura_final.png")
    if not manifest_ok:
        missing_deliverables.append("artifact_manifest")

    # Private review availability depends ONLY on verified MP4 on disk (independent of M3/H4!)
    private_review_ready = bool(mp4_file["ok"] and mp4_ready)
    delivery_ready = bool(mp4_ready and qa_passed and seo_ready and thumbnail_ready and manifest_ok)

    # Commercial M3 check (read-only; NEVER auto-approves!)
    m3_status = "NOT_EVALUATED"
    m3_fingerprint = ""
    commercial_rights_approved = False
    if include_m3:
        try:
            import monetization_guard
            if not monetization_guard.applies(dossier):
                m3_status = "NOT_APPLICABLE"
                commercial_rights_approved = True
            else:
                m3_report = monetization_guard.evaluate(abs_dir, "M3", dossier=dossier)
                m3_status = str(m3_report.get("status") or "BLOCKED")
                m3_fingerprint = str(m3_report.get("decision_fingerprint") or "")
                commercial_rights_approved = m3_status in ("PASS", "PASS_WITH_WARNINGS")
        except Exception:
            m3_status = "BLOCKED"
            commercial_rights_approved = False

    # Explicit human H4 approval freshness check against current deliverables & M3 fingerprint
    appr_stage = stages.get("aprobacion") or {}
    h4_recorded = bool(appr_stage.get("approved_by_human") and appr_stage.get("status") == "completado")
    h4_hashes_ok = False
    if h4_recorded and delivery_ready:
        approved_hashes = dossier.get("approved_artifact_hashes") or {}
        cur_hashes = {
            "video_final_1080p.mp4": sha256_file(os.path.join(abs_dir, "video_final_1080p.mp4")),
            "timeline_central.json": sha256_file(os.path.join(abs_dir, "timeline_central.json")),
            "qa_report.json": sha256_file(os.path.join(abs_dir, "qa_report.json")),
            "empaque_seo.json": sha256_file(os.path.join(abs_dir, "empaque_seo.json")),
            "miniatura_seleccionada": sha256_file(os.path.join(abs_dir, "miniatura_final.png")),
        }
        h4_hashes_ok = all(
            bool(cur_hashes[k]) and approved_hashes.get(k) == cur_hashes[k]
            for k in cur_hashes
        )
        if h4_hashes_ok and include_m3 and m3_status not in ("NOT_APPLICABLE", "NOT_EVALUATED") and m3_fingerprint:
            approvals = [a for a in (dossier.get("approvals") or []) if isinstance(a, dict) and a.get("status") == "approved"]
            if not approvals or approvals[-1].get("monetization_fingerprint") != m3_fingerprint:
                h4_hashes_ok = False

    h4_approved = bool(h4_recorded and h4_hashes_ok)
    commercial_publish_ready = bool(delivery_ready and commercial_rights_approved and h4_approved)

    return {
        "mp4_ready": mp4_ready,
        "mp4_integrity": mp4_file,
        "qa_passed": qa_passed,
        "seo_ready": seo_ready,
        "thumbnail_ready": thumbnail_ready,
        "thumbnail_integrity": thumb_file,
        "manifest_ok": manifest_ok,
        "manifest_issues": integrity.get("issues") or [],
        "delivery_ready": delivery_ready,
        "missing_deliverables": missing_deliverables,
        "private_review_ready": private_review_ready,
        "m3_status": m3_status,
        "commercial_rights_approved": commercial_rights_approved,
        "h4_approved": h4_approved,
        "commercial_publish_ready": commercial_publish_ready,
        "can_mark_completed": delivery_ready,
    }
