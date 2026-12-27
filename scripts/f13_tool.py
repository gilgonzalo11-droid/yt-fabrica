#!/usr/bin/env python3
"""Unified lightweight CLI toolkit for REINICIA Studio — Fábrica 13 (Agentic Mode).

Exposes existing F13 audiovisual engines, catalogs, voice synthesis, chapter or
continuous composition scaffolding, functional QA, chapter/episode rendering with
SHA-256 checkpoints, calibrated multi-stem audio mixing (voice_master.wav +
sfx_master.wav + audio_master.wav), final 1080p assembly, packaging, and honest
rights reporting as composable CLI commands for Google Antigravity.

Design invariants:
- No new permanent backend, daemon, dashboard, or VoiceStudio dependency.
- Use cleared music where it supports the emotional arc.
- Never fabricates success or commercial clearance; reports real status & blockers.
- Never prints secrets from .env.
- All episode writes stay confined within C:\\Users\\Usuario\\yt-fabrica.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import wave
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
for _p in (str(ROOT), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from PIL import Image, ImageDraw, ImageFont

import f13_craft_qa
import f13_free_voice
import f13_local_voice
import f13_procedural_sfx
import f13_render_contract
import f13_retry_policy
import f13_vocal_mastering
import f13_word_aligner
import hyperframes_backend
import media_tools

PUBLIC_DIR = ROOT / "remotion" / "public"
RIGHTS_CATALOG_PATH = ROOT / "config" / "f13_asset_rights_catalog.json"
EDITORIAL_CATALOG_PATH = ROOT / "reinicia-editorial-engine" / "knowledge" / "f13_catalogs.json"
FLOW_EXT_MANIFEST = Path(r"C:\Users\Usuario\OneDrive\Desktop\veo-automation-extension\manifest.json")
ROOT_GSAP_MIN = ROOT / "node_modules" / "gsap" / "dist" / "gsap.min.js"
DEFAULT_EDGE_VOICE = "es-MX-JorgeNeural"
DEFAULT_EDGE_SPEED = 1.10


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(text or "").strip().lower())
    s = re.sub(r"_+", "_", s).strip("_-")
    return s[:48] or "episodio"


def _free_disk_gib(path: Path = ROOT) -> float:
    usage = shutil.disk_usage(str(path))
    return round(usage.free / (1024 ** 3), 2)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_tree(folder: Path) -> str:
    h = hashlib.sha256()
    if not folder.is_dir():
        return ""
    for p in sorted(folder.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(folder).parts
        if any(part in {"node_modules", ".cache", "__pycache__", ".hyperframes", ".remotion", ".git"} or part.startswith(".") for part in rel_parts):
            continue
        rel = p.relative_to(folder).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(_sha256_file(p).encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()


def _confine_path(target: str | Path) -> Path:
    p = Path(target)
    if not p.is_absolute():
        p = ROOT / p
    resolved = p.resolve()
    root_res = ROOT.resolve()
    if not resolved.is_relative_to(root_res):
        raise ValueError(f"Ruta fuera del workspace permitido: {resolved}")
    return resolved


def _read_json(path: Path, default: Any = None) -> Any:
    if not path.is_file() or path.stat().st_size == 0:
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    media_tools.atomic_write_json(str(path), data)


def _load_env_value(key: str) -> str:
    """Read a single env value from process env or .env without ever logging or returning secrets."""
    val = os.environ.get(key)
    if val:
        return val.strip().strip("\"'")
    env_file = ROOT / ".env"
    if env_file.is_file():
        for raw in env_file.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip() == key:
                    return v.strip().strip("\"'")
    return ""


def _load_env_flags() -> dict[str, bool]:
    """Return boolean presence of known env keys without ever exposing values."""
    keys = (
        "YOUTUBE_API_KEY",
        "YT_KEY",
        "YOUTUBE_OAUTH_CLIENT_ID",
        "YOUTUBE_OAUTH_REDIRECT_URI",
        "GEMINI_API_KEY",
        "F13_GEMINI_FREE_PROJECT",
        "GOOGLE_API_KEY",
    )
    vals: dict[str, str] = {}
    env_file = ROOT / ".env"
    if env_file.is_file():
        for raw in env_file.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
            line = raw.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip("\"'")
    out: dict[str, bool] = {}
    for k in keys:
        v = os.environ.get(k) or vals.get(k, "")
        out[k] = bool(v and len(v) > 3)
    return out


def _load_rights_catalog() -> dict[str, Any]:
    return _read_json(RIGHTS_CATALOG_PATH, {}) or {}


def _resolve_audio_asset(episode_dir: Path, ref: str) -> Path:
    if not ref or "\x00" in ref or re.search(r"^[a-z]+://", ref, re.I):
        raise ValueError(f"Referencia de audio inválida: {ref}")
    p = Path(ref)
    if ".." in p.parts:
        raise ValueError(f"Path traversal no permitido: {ref}")
    candidates = [p] if p.is_absolute() else [episode_dir / p, PUBLIC_DIR / p, ROOT / p]
    for cand in candidates:
        res = cand.resolve()
        if not res.is_relative_to(ROOT.resolve()):
            continue
        if res.is_file() and res.stat().st_size > 0:
            return res
    raise FileNotFoundError(f"Asset de audio no encontrado: {ref}")


def _fmt_srt_time(sec: float) -> str:
    s = max(0.0, float(sec))
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    secs = int(s % 60)
    ms = int(round((s - int(s)) * 1000))
    if ms >= 1000:
        secs += 1
        ms -= 1000
    return f"{h:02d}:{m:02d}:{secs:02d},{ms:03d}"


def _fmt_yt_time(sec: float) -> str:
    s = max(0, int(round(float(sec))))
    h = s // 3600
    m = (s % 3600) // 60
    r = s % 60
    return f"{h}:{m:02d}:{r:02d}" if h > 0 else f"{m:02d}:{r:02d}"


def _wav_duration_fast(path: Path) -> float | None:
    if path.suffix.lower() != ".wav":
        return None
    try:
        with wave.open(str(path), "rb") as w:
            fr = w.getframerate()
            if fr > 0:
                return w.getnframes() / float(fr)
    except Exception:
        return None
    return None


def _sync_compatible_dossier(ep_dir: Path, state: dict[str, Any]) -> None:
    """Keep minimal compatible expediente.json & proyecto.json so dashboard Production tab reads status cleanly."""
    chapters = state.get("chapters") or {}
    done_ch = sum(1 for c in chapters.values() if c.get("status") in {"rendered", "approved"})
    total_ch = len(chapters)
    final_ok = bool((state.get("assembly") or {}).get("ok"))
    status = "completado" if final_ok else ("en_edicion" if done_ch > 0 else "en_guion")
    progress = 100 if final_ok else (int(round(15 + 75 * (done_ch / max(1, total_ch)))) if total_ch else 10)

    proj_json = {
        "schema_version": 2,
        "production_mode": "antigravity_direct",
        "creado_por": "antigravity_direct",
        "titulo": state.get("title", ep_dir.name),
        "slug": state.get("slug", ep_dir.name),
        "estado": status,
        "progreso": progress,
        "duracion_objetivo_min": state.get("target_duration_min", 10.0),
        "music_enabled": bool(state.get("music_enabled", False)),
        "capitulos_total": total_ch,
        "capitulos_listos": done_ch,
        "video_final": (state.get("assembly") or {}).get("output_mp4", ""),
        "actualizado_en": _now_iso(),
    }
    _write_json(ep_dir / "proyecto.json", proj_json)

    exp_path = ep_dir / "expediente.json"
    exp = _read_json(exp_path, {}) or {}
    exp.update({
        "schema_version": 2,
        "expediente_id": ep_dir.name,
        "production_mode": "antigravity_direct",
        "titulo": state.get("title", ep_dir.name),
        "estado_proyecto": status,
        "progreso_pct": progress,
        "music_enabled": bool(state.get("music_enabled", False)),
        "episode_state_file": "episode_state.json",
        "video_final": (state.get("assembly") or {}).get("output_mp4", ""),
        "actualizado_en": _now_iso(),
    })
    _write_json(exp_path, exp)


# ---------------------------------------------------------------------------
# 1. Episode Management (init-episode, episode-status, list-episodes, checkpoint, resume)
# ---------------------------------------------------------------------------

def cmd_init_episode(args: argparse.Namespace) -> dict[str, Any]:
    slug = _slugify(args.slug or args.title)
    if args.dir:
        ep_dir = _confine_path(args.dir)
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ep_dir = _confine_path(ROOT / "videos" / f"f13_ag_{stamp}_{slug}")

    subdirs = [
        "audio", "audio/cache", "flow_assets", "assets", "shared",
        "compositions", "chapters", "qa", "packaging", "output", "recursos_usuario",
    ]
    for sd in subdirs:
        (ep_dir / sd).mkdir(parents=True, exist_ok=True)

    if not (ep_dir / "brief.md").exists():
        (ep_dir / "brief.md").write_text(
            f"# {args.title}\n\n"
            f"- Slug: `{slug}`\n"
            f"- Duración objetivo: {args.duration_min} min\n"
            f"- Formato: 1920x1080 (16:9), 30 fps, H.264 + AAC 48 kHz\n"
            f"- Música y silencio: decidir según la progresión emocional. Usar pistas verificadas.\n"
            f"- Modo: Producción Directa Antigravity (Fábrica 13 Agéntica)\n",
            encoding="utf-8",
        )
    if not (ep_dir / "guion.txt").exists():
        (ep_dir / "guion.txt").write_text("", encoding="utf-8")

    comp_mode = str(getattr(args, "mode", "auto") or "auto").strip().lower()
    defaults: list[tuple[str, Any]] = [
        ("art_bible.json", {
            "schema_version": 3,
            "status": "draft_empty",
            "title": args.title,
            "composition_mode": comp_mode,
            "format": {"width": 1920, "height": 1080, "fps": 30, "aspect": "16:9"},
            "visual_world": "",
            "palette": {},
            "typography": {},
            "materials": {},
            "lighting": {},
            "characters": [],
            "camera_grammar": {},
            "motion_rules": {},
            "flow_layering_strategy": "",
            "safe_zones": {"subtitle_bottom_px": 170, "margin_x_px": 96, "margin_top_px": 72},
            "applied_techniques": {
                "skills_used": [],
                "lemo_opuscar_references": [],
                "shorts_craft_techniques": [],
                "animation_principles": [],
                "camera_grammar": [],
                "sound_design_layers": [],
                "notes": "",
            },
        }),
        ("continuity_ledger.json", {
            "schema_version": 1,
            "episode": ep_dir.name,
            "recurring_entities": [],
            "chapter_bridges": [],
            "visual_motifs": [],
        }),
        ("storyboard.json", {
            "schema_version": 2,
            "status": "draft_empty",
            "title": args.title,
            "composition_mode": comp_mode,
            "hook_strategy": "",
            "promise_alignment": "",
            "rehooks": [],
            "closing_callback": "",
            "scenes": [],
            "chapters": [],
        }),
        ("voice_script.json", {
            "schema_version": 1,
            "provider": "gemini-tts",
            "model": f13_free_voice.MODEL,
            "chapters": [],
        }),
        ("timeline.json", {"schema_version": 1, "fps": 30, "chapters": []}),
        ("audio_mix_plan.json", {
            "schema_version": 1,
            "sample_rate": 48000,
            "target_lufs": -14.0,
            "true_peak_dbtp": -2.0,
            "music_tracks": [],
            "sfx_events": [],
        }),
    ]
    for fname, payload in defaults:
        fp = ep_dir / fname
        if not fp.exists():
            _write_json(fp, payload)

    state_path = ep_dir / "episode_state.json"
    state = _read_json(state_path, None)
    if not isinstance(state, dict):
        state = {
            "schema_version": 1,
            "episode_id": ep_dir.name,
            "slug": slug,
            "title": args.title,
            "production_mode": "antigravity_direct",
            "composition_mode": comp_mode,
            "target_duration_min": float(args.duration_min),
            "music_enabled": False,
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
            "chapters": {},
            "voice": {},
            "audio_mix": {},
            "assembly": {},
            "packaging": {},
            "rights": {},
            "applied_techniques": {
                "skills_used": [],
                "lemo_opuscar_references": [],
                "shorts_craft_techniques": [],
                "animation_principles": [],
                "camera_grammar": [],
                "sound_design_layers": [],
                "notes": "",
            },
            "qa_log": [],
        }
        _write_json(state_path, state)
    _sync_compatible_dossier(ep_dir, state)
    return {
        "ok": True,
        "episode_dir": str(ep_dir),
        "episode_id": ep_dir.name,
        "music_enabled": False,
        "disk_free_gib": _free_disk_gib(),
    }


def cmd_episode_status(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    state = _read_json(ep_dir / "episode_state.json", None)
    if not state:
        return {"ok": False, "error": f"No se encontró episode_state.json en {ep_dir}"}
    verified_chapters = {}
    for cid, cinfo in (state.get("chapters") or {}).items():
        vpath = Path(cinfo["video_mp4"]) if cinfo.get("video_mp4") else (ep_dir / "chapters" / f"{cid}_video.mp4")
        exists = vpath.is_file() and vpath.stat().st_size > 4096
        hash_ok = bool(exists and cinfo.get("video_sha256") and _sha256_file(vpath) == cinfo.get("video_sha256"))
        verified_chapters[cid] = {
            "status": cinfo.get("status"),
            "engine": cinfo.get("engine"),
            "duration_sec": cinfo.get("duration_sec"),
            "video_exists": exists,
            "video_hash_verified": hash_ok,
        }
    return {
        "ok": True,
        "episode_dir": str(ep_dir),
        "title": state.get("title"),
        "music_enabled": bool(state.get("music_enabled", False)),
        "chapters": verified_chapters,
        "voice_ready": bool((state.get("voice") or {}).get("ok")),
        "audio_mix_ready": bool((state.get("audio_mix") or {}).get("ok")),
        "assembly_ready": bool((state.get("assembly") or {}).get("ok")),
        "disk_free_gib": _free_disk_gib(),
    }


def cmd_list_episodes(_args: argparse.Namespace) -> dict[str, Any]:
    vdir = ROOT / "videos"
    found = []
    if vdir.is_dir():
        for d in sorted(vdir.iterdir()):
            st = _read_json(d / "episode_state.json", None)
            if isinstance(st, dict):
                found.append({
                    "episode_id": d.name,
                    "episode_dir": str(d),
                    "title": st.get("title"),
                    "chapters": len(st.get("chapters") or {}),
                    "assembly_ok": bool((st.get("assembly") or {}).get("ok")),
                    "updated_at": st.get("updated_at"),
                })
    return {"ok": True, "count": len(found), "episodes": found}


def cmd_checkpoint(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    state_path = ep_dir / "episode_state.json"
    state = _read_json(state_path, None)
    if not state:
        return {"ok": False, "error": f"Falta episode_state.json en {ep_dir}"}
    ch = state.setdefault("chapters", {}).setdefault(args.chapter, {})
    ch["status"] = args.status
    if args.engine:
        ch["engine"] = args.engine
    if args.source:
        src = _confine_path(args.source)
        ch["source_dir"] = str(src)
        ch["source_sha256"] = _sha256_tree(src)
    if args.video:
        vp = _confine_path(args.video)
        if vp.is_file():
            ch["video_mp4"] = str(vp)
            ch["video_sha256"] = _sha256_file(vp)
            info = f13_render_contract.inspect_media(str(vp))
            ch["duration_sec"] = round(float(info.get("duration_sec") or 0), 3)
            ch["frames"] = info.get("frames")
    if args.notes:
        ch["notes"] = args.notes
    ch["updated_at"] = _now_iso()
    state["updated_at"] = _now_iso()
    _write_json(state_path, state)
    _sync_compatible_dossier(ep_dir, state)
    return {"ok": True, "chapter": args.chapter, "state": ch}


def cmd_resume(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    state = _read_json(ep_dir / "episode_state.json", None)
    if not state:
        return {"ok": False, "error": f"Falta episode_state.json en {ep_dir}"}
    preserved, pending, invalidated = [], [], []
    voice_chapters = [c.get("chapter_id") for c in (_read_json(ep_dir / "voice_script.json", {}) or {}).get("chapters", []) if c.get("chapter_id")]
    all_ids = list(dict.fromkeys(voice_chapters + list((state.get("chapters") or {}).keys())))
    for cid in all_ids:
        cinfo = (state.get("chapters") or {}).get(cid) or {}
        vpath = Path(cinfo["video_mp4"]) if cinfo.get("video_mp4") else (ep_dir / "chapters" / f"{cid}_video.mp4")
        src_dir = Path(cinfo["source_dir"]) if cinfo.get("source_dir") else (ep_dir / "compositions" / cid)
        if cinfo.get("status") in {"rendered", "approved"} and vpath.is_file():
            vhash_ok = bool(cinfo.get("video_sha256") and _sha256_file(vpath) == cinfo["video_sha256"])
            shash_ok = (not src_dir.is_dir()) or (not cinfo.get("source_sha256")) or (_sha256_tree(src_dir) == cinfo["source_sha256"])
            if vhash_ok and shash_ok:
                preserved.append(cid)
            else:
                invalidated.append({"chapter": cid, "video_hash_ok": vhash_ok, "source_unchanged": shash_ok})
        else:
            pending.append(cid)
    approved = _read_json(ep_dir / "editorial" / "aprobado.json")
    waiting = (
        not all_ids
        and not any((state.get(step) or {}).get("ok") for step in ("voice", "audio_mix", "assembly"))
        and (ep_dir / "recursos_usuario").is_dir()
    )
    if invalidated:
        next_action = f"Re-renderizar capítulo invalidado: {invalidated[0]['chapter']}"
    elif pending:
        next_action = f"Continuar con capítulo pendiente: {pending[0]}"
    elif waiting:
        next_action = "Revisar episode-inputs y continuar la preproducción o el montaje del material recibido"
    elif not (state.get("audio_mix") or {}).get("ok"):
        next_action = "Ejecutar mix-audio (stems separados a 48 kHz con calibración de música y SFX)"
    elif not (state.get("assembly") or {}).get("ok"):
        next_action = "Ejecutar assemble para generar output/final_1080p.mp4"
    else:
        next_action = "MP4 ensamblado; empaquetar si el encargo incluye SEO o miniaturas"
    return {
        "ok": True,
        "episode_dir": str(ep_dir),
        "preserved_chapters": preserved,
        "pending_chapters": pending,
        "invalidated_chapters": invalidated,
        "next_action": next_action,
        "user_resources_dir": str(ep_dir / "recursos_usuario"),
        "approved_editorial": approved,
        "disk_free_gib": _free_disk_gib(),
    }


_INPUT_TYPES = {
    "video": {".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"},
    "image": {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif", ".tif", ".tiff", ".bmp", ".svg"},
    "audio": {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aif", ".aiff"},
    "document": {".txt", ".md", ".pdf", ".docx", ".json", ".csv", ".rtf", ".url", ".webloc", ".srt", ".vtt"},
}


def _episode_input_dir(arg: str) -> Path:
    episode = _confine_path(arg)
    if not (episode / "episode_state.json").is_file():
        raise ValueError(f"No hay un episodio inicializado en {episode}; usá init-episode.")
    return episode


def _input_entries(folder: Path, query: str) -> list[dict[str, Any]]:
    entries = []
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder)
        if any(part.startswith(".") for part in relative.parts) or not path.is_file():
            continue
        if not path.resolve().is_relative_to(folder):
            continue
        kind = next((k for k, suffixes in _INPUT_TYPES.items() if path.suffix.lower() in suffixes), "other")
        if not query or query in relative.as_posix().casefold():
            entries.append({"file": relative.as_posix(), "kind": kind, "bytes": path.stat().st_size})
    return entries


def cmd_episode_inputs(args: argparse.Namespace) -> dict[str, Any]:
    query = args.query.casefold().strip()
    if not args.episode:
        library = ROOT / "knowledge" / "audiovisual"
        folder = library / "originales"
        with (library / "inventario.csv").open(encoding="utf-8-sig", newline="") as handle:
            catalog = {row["file"].casefold(): row for row in csv.DictReader(handle)}
        entries = []
        for entry in _input_entries(folder, ""):
            prior = catalog.get(entry["file"].casefold())
            title = (prior or {}).get("title", "")
            if query and query not in " ".join((entry["file"], title, (prior or {}).get("id", ""))).casefold():
                continue
            entry["prior_record"] = (
                {k: prior.get(k) for k in ("id", "title", "visual_review_status", "audio_review_status")}
                if prior else None
            )
            entries.append(entry)
        return {"ok": True, "directory": str(folder), "inventory": str(library / "inventario.csv"), "entries": entries}

    episode = _episode_input_dir(args.episode)
    folder = _confine_path(episode / "recursos_usuario")
    if not folder.is_relative_to(episode):
        raise ValueError("recursos_usuario debe quedar dentro del episodio.")
    entries = _input_entries(folder, query)
    if args.probe:
        for entry in entries:
            path = folder / entry["file"]
            try:
                if entry["kind"] in ("video", "audio"):
                    info = f13_render_contract.inspect_media(str(path))
                    entry["media"] = {k: info[k] for k in ("duration_sec", "width", "height", "fps", "has_audio")}
                elif entry["kind"] == "image" and path.suffix.lower() != ".svg":
                    with Image.open(path) as img:
                        entry["media"] = {"width": img.width, "height": img.height}
            except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as exc:
                entry["probe_error"] = str(exc)
    editorial = episode / "editorial"
    return {
        "ok": True, "directory": str(folder), "entries": entries,
        "editorial_dir": str(editorial),
        "editorial_files": _input_entries(editorial, ""),
        "approved_editorial": _read_json(editorial / "aprobado.json"),
        "storyboard": str(episode / "storyboard.json"),
    }


def _store_editorial_copy(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        ready = Path(staging) / "copy"
        ready.write_bytes(data)
        try:
            os.link(ready, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError(f"Ya existe un archivo distinto en {path}.")


def cmd_import_editorial(args: argparse.Namespace) -> dict[str, Any]:
    episode = _episode_input_dir(args.episode)
    source = Path(args.source).resolve()
    if not source.is_file() or source.suffix.lower() not in _INPUT_TYPES["document"]:
        raise ValueError("Indicá un archivo editorial local en un formato de documento admitido.")
    folder = _confine_path(episode / "editorial")
    if not folder.is_relative_to(episode):
        raise ValueError("editorial debe quedar dentro del episodio.")
    if args.approved and args.kind not in ("guion", "paquete"):
        raise ValueError("--approved identifica el guion aprobado; usalo con guion o paquete.")

    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    destination = folder / f"{args.kind}_{digest[:16]}" / source.name
    marker = _confine_path(folder / "aprobado.json")
    if not marker.is_relative_to(folder):
        raise ValueError("El registro de aprobación debe quedar dentro de editorial.")
    record = {"source": destination.relative_to(episode).as_posix(), "sha256": digest, "narration_txt": None}
    narration = None
    if args.approved and args.kind == "paquete":
        package = json.loads(raw.decode("utf-8-sig"))
        if not isinstance(package, dict) or package.get("contract_version") != "reinicia_editorial_package.v1":
            raise ValueError("El paquete aprobado debe usar reinicia_editorial_package.v1.")
        spoken = package.get("spoken_narration")
        blocks = spoken.get("blocks") if isinstance(spoken, dict) else None
        if not isinstance(blocks, list) or not blocks or any(
            not isinstance(b, dict) or not isinstance(b.get("narracion_exacta"), str)
            or not b["narracion_exacta"].strip() for b in blocks
        ):
            raise ValueError("El paquete aprobado requiere bloques con narracion_exacta.")
        narration = "\n\n".join(b["narracion_exacta"] for b in blocks)
        record["narration_txt"] = f"editorial/narracion_{digest[:16]}.txt"
    elif args.approved and source.suffix.lower() == ".txt":
        if not raw.decode("utf-8-sig").strip():
            raise ValueError("El guion aprobado en TXT está vacío.")
        record["narration_txt"] = record["source"]
    if args.approved and marker.is_file() and _read_json(marker) != record:
        raise ValueError("Ya hay un guion aprobado distinto. Conservá esta revisión como insumo hasta que el usuario autorice reemplazar el guion.")

    destination = _confine_path(destination)
    if not destination.is_relative_to(folder):
        raise ValueError("El destino editorial debe quedar dentro de editorial.")
    _store_editorial_copy(destination, raw)
    if args.approved:
        if narration is not None:
            derivative = _confine_path(episode / record["narration_txt"])
            if not derivative.is_relative_to(folder):
                raise ValueError("La narración derivada debe quedar dentro de editorial.")
            _store_editorial_copy(derivative, narration.encode("utf-8"))
        if not marker.exists():
            _store_editorial_copy(marker, (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        if _read_json(marker) != record:
            raise ValueError("Ya hay un guion aprobado distinto.")
    return {"ok": True, "episode_dir": str(episode), "imported": record, "approved": args.approved}


def cmd_resource_prompts(args: argparse.Namespace) -> dict[str, Any]:
    episode = _episode_input_dir(args.episode)
    story = _read_json(episode / "storyboard.json", {}) or {}
    requests = story.get("resource_requests", [])
    if not isinstance(requests, list):
        raise ValueError("storyboard.json requiere una lista resource_requests.")
    folder = _confine_path(episode / "recursos_usuario")
    if not folder.is_relative_to(episode):
        raise ValueError("recursos_usuario debe quedar dentro del episodio.")
    media = [entry for entry in _input_entries(folder, "") if entry["kind"] in ("image", "video")]
    refs = ROOT / "assets" / "references"
    roles = {r["role"]: r["file"] for r in (_read_json(refs / "index.json", {}) or {}).get("references", [])}
    prompts, seen = [], set()
    labels = {
        "action": "Acción", "emotion": "Emoción", "setting": "Escenario", "framing": "Encuadre",
        "lighting": "Iluminación", "movement": "Movimiento", "continuity": "Continuidad",
    }
    for request in requests:
        if not isinstance(request, dict):
            raise ValueError("Cada solicitud de recurso debe ser un objeto.")
        scene = str(request.get("id", "")).strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", scene) or scene.casefold() in seen:
            raise ValueError(f"Identificador de recurso inválido o repetido: {scene!r}.")
        seen.add(scene.casefold())
        kind = request.get("kind")
        if kind not in ("image", "video", "both"):
            raise ValueError(f"{scene}: kind admite image, video o both.")
        character = str(request.get("character", "")).strip()
        if not character or any(not str(request.get(k) or "").strip() for k in labels):
            raise ValueError(f"{scene}: completá character y los campos de acción y dirección.")
        duration = request.get("duration_sec")
        if kind in ("video", "both") and (
            type(duration) not in (int, float) or not math.isfinite(duration) or duration <= 0
        ):
            raise ValueError(f"{scene}: el video requiere duration_sec mayor que cero.")
        reference = refs / roles[character] if character in roles else None
        if reference is not None and not reference.is_file():
            raise ValueError(f"{scene}: falta la referencia canónica de {character}.")
        reference_text = f" Adjuntá {reference.relative_to(ROOT).as_posix()} y conservá su identidad." if reference else ""
        desired = {"image": "imagen", "video": "video", "both": "imagen y video"}[kind]
        lines = [f"Generá {desired} horizontal 16:9 con {character}.{reference_text}"]
        lines.extend(f"{label}. {request[key]}" for key, label in labels.items())
        if kind != "image":
            lines.append(f"Duración aproximada. {duration} s.")
        match_id = re.compile(rf"(?<![A-Za-z0-9]){re.escape(scene)}(?![A-Za-z0-9])", re.IGNORECASE)
        matches = [m for m in media if match_id.search(m["file"])]
        prompts.append({"id": scene, "kind": kind, "prompt": "\n".join(lines), "possible_matches": matches})
    return {"ok": True, "directory": str(folder), "requests": prompts}


# ---------------------------------------------------------------------------
# 2. Research & Catalogs
# ---------------------------------------------------------------------------

def cmd_research(args: argparse.Namespace) -> dict[str, Any]:
    topic = str(args.topic or "").strip()
    tokens = [t.lower() for t in re.findall(r"[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ0-9]{3,}", topic)]
    env_flags = _load_env_flags()

    # Check local memory & trends (zero quota burn)
    mem_hits = []
    for fname in ("memoria_videos.json", "historial.json", "tendencias.json"):
        data = _read_json(ROOT / fname, None)
        if not data:
            continue
        items = data if isinstance(data, list) else (data.get("videos") or data.get("items") or data.get("tendencias") or [])
        if isinstance(items, list):
            for it in items:
                blob = json.dumps(it, ensure_ascii=False).lower()
                score = sum(1 for tk in tokens if tk in blob)
                if score > 0:
                    mem_hits.append({"source": fname, "score": score, "item": it})
    mem_hits.sort(key=lambda x: x["score"], reverse=True)

    radar_result = None
    if args.mode == "radar":
        try:
            import radar
            kw = [topic] if topic else radar.KEYWORDS_BASE[:3]
            auto = radar.fetch_autocomplete_trends(kw)
            radar_result = {
                "mode": "autocomplete_free",
                "autocomplete": auto,
                "youtube_api_v3_key_configured": env_flags["YOUTUBE_API_KEY"] or env_flags["YT_KEY"],
                "note": "Se consultó Autocomplete público gratuito sin consumir cuota paga de YouTube Data API.",
            }
        except Exception as exc:
            radar_result = {"mode": "radar_error", "error": str(exc)}

    return {
        "ok": True,
        "topic": topic,
        "mode": args.mode,
        "youtube_data_api_status": {
            "youtube_api_key_present": env_flags["YOUTUBE_API_KEY"] or env_flags["YT_KEY"],
            "youtube_oauth_client_present": env_flags["YOUTUBE_OAUTH_CLIENT_ID"],
            "youtube_oauth_redirect_present": env_flags["YOUTUBE_OAUTH_REDIRECT_URI"],
            "radar_module_available": (ROOT / "radar.py").is_file(),
        },
        "local_memory_matches": mem_hits[: args.limit],
        "audiovisual_index": str(ROOT / "knowledge" / "audiovisual" / "INDEX.md"),
        "editorial_engine_dir": str(ROOT / "reinicia-editorial-engine"),
        "radar_live": radar_result,
    }


def cmd_catalog(args: argparse.Namespace) -> dict[str, Any]:
    kind = args.kind
    q = (args.query or "").strip().lower()
    cat = _load_rights_catalog()
    shared_assets = cat.get("shared_assets") or {}

    if kind == "sfx":
        sfx_dir = PUBLIC_DIR / "sfx"
        items = []
        verified_count = 0
        unverified_count = 0
        for f in sorted(sfx_dir.rglob("*.wav")):
            rel = f.relative_to(PUBLIC_DIR).as_posix()
            grant = shared_assets.get(rel)
            is_verified = bool(grant)
            if is_verified:
                verified_count += 1
            else:
                unverified_count += 1
            if args.verified_only and not is_verified:
                continue
            if q and q not in rel.lower():
                continue
            items.append({
                "asset": rel,
                "rights_status": "VERIFIED" if is_verified else "UNVERIFIED_LEGACY",
                "license": (grant or {}).get("conditions_key") or "unverified_legacy",
                "duration_sec": _wav_duration_fast(f),
                "size_kb": round(f.stat().st_size / 1024, 1),
            })
        return {
            "ok": True,
            "kind": "sfx",
            "total_on_disk": verified_count + unverified_count,
            "verified_commercial_count": verified_count,
            "unverified_legacy_count": unverified_count,
            "returned": len(items[: args.limit]),
            "items": items[: args.limit],
        }

    if kind == "music":
        mdir = PUBLIC_DIR / "music_acts"
        items = []
        if mdir.is_dir():
            for f in sorted(mdir.rglob("*")):
                if not f.is_file() or f.suffix.lower() not in {".wav", ".mp3", ".ogg"}:
                    continue
                rel = f.relative_to(PUBLIC_DIR).as_posix()
                if q and q not in rel.lower():
                    continue
                grant = shared_assets.get(rel)
                if args.verified_only and not grant:
                    continue
                items.append({
                    "asset": rel,
                    "rights_status": "VERIFIED" if grant else "UNVERIFIED_LEGACY",
                    "size_kb": round(f.stat().st_size / 1024, 1),
                })
        return {
            "ok": True,
            "kind": "music",
            "policy": "MUSIC_OPTIONAL_BY_STORY",
            "count": len(items),
            "items": items[: args.limit],
        }

    if kind == "components":
        ed = _read_json(EDITORIAL_CATALOG_PATH, {}) or {}
        comps = ed.get("components") or ed.get("remotion_components") or []
        if isinstance(comps, dict):
            comps = [{"name": k, **(v if isinstance(v, dict) else {"info": v})} for k, v in comps.items()]
        live_tsx = f13_craft_qa.discover_remotion_components(ROOT, query=q)
        tsx_by_name = {c["name"].lower(): c["relative"] for c in live_tsx}
        out = []
        seen_names = set()
        for c in comps:
            blob = json.dumps(c, ensure_ascii=False).lower()
            if q and q not in blob:
                continue
            item = dict(c) if isinstance(c, dict) else {"name": str(c)}
            cname = str(item.get("name") or item.get("id") or "")
            if cname.lower() in tsx_by_name:
                item["source_file"] = tsx_by_name[cname.lower()]
                seen_names.add(cname.lower())
            out.append(item)
        for lc in live_tsx:
            if lc["name"].lower() not in seen_names:
                out.append(lc)
        return {
            "ok": True,
            "kind": "components",
            "policy": "OPTIONAL_REFERENCE_NOT_CLOSED_TEMPLATE",
            "remotion_tsx_count": len(live_tsx),
            "total": len(out),
            "returned": len(out[: args.limit]),
            "items": out[: args.limit],
        }

    if kind == "references":
        rdir = ROOT / "assets" / "references"
        items = []
        if rdir.is_dir():
            for f in sorted(rdir.iterdir()):
                if f.is_file():
                    if q and q not in f.name.lower():
                        continue
                    items.append({"name": f.name, "path": str(f), "size_kb": round(f.stat().st_size / 1024, 1)})
        return {"ok": True, "kind": "references", "count": len(items), "items": items}

    if kind == "styles":
        runnable_only = bool(getattr(args, "runnable_only", False))
        styles = f13_craft_qa.discover_lemo_styles(ROOT, query=q, runnable_only=runnable_only)
        runnable_count = sum(1 for s in styles if s["has_demo"])
        return {
            "ok": True,
            "kind": "styles",
            "catalog_index": str(ROOT / "knowledge" / "audiovisual" / "lemo-opuscar-catalog.md"),
            "count": len(styles),
            "runnable_demos_count": runnable_count,
            "items": styles[: args.limit],
        }

    if kind == "demos":
        demos = f13_craft_qa.discover_lemo_styles(ROOT, query=q, runnable_only=True)
        reg = f13_craft_qa.discover_hyperframes_registry(ROOT, query=q)
        lemo_core = ROOT / "knowledge" / "audiovisual" / "lemo-opuscar" / "core"
        core_files = [
            p.relative_to(ROOT).as_posix()
            for p in sorted(lemo_core.rglob("*.js"))
        ] if lemo_core.is_dir() else []
        return {
            "ok": True,
            "kind": "demos",
            "lemo_demos_count": len(demos),
            "lemo_demos": demos[: args.limit],
            "lemo_core_files": core_files[:20],
            "hyperframes_registry": reg,
            "local_server_hint": "./.venv/Scripts/python.exe -B -m http.server 8787 --bind 127.0.0.1",
        }

    if kind == "registry":
        reg = f13_craft_qa.discover_hyperframes_registry(ROOT, query=q)
        return {"ok": True, "kind": "registry", **reg}

    if kind == "libs":
        lib_reg = f13_craft_qa.local_library_registry(ROOT)
        items = []
        for k, v in lib_reg.items():
            blob = f"{k} {v.get('role', '')} {' '.join(v.get('plugins', []))} {' '.join(v.get('addons', []))}".lower()
            if q and q not in blob:
                continue
            items.append({"key": k, **{ik: iv for ik, iv in v.items() if ik != "files"}})
        return {
            "ok": True,
            "kind": "libs",
            "scaffold_hint": "Usá --lib <key> en scaffold-chapter o scaffold-composition para enlazar sin copiar a mano.",
            "count": len(items),
            "items": items[: args.limit],
        }

    if kind == "resources":
        demos = f13_craft_qa.discover_lemo_styles(ROOT, query=q, runnable_only=True)
        reg = f13_craft_qa.discover_hyperframes_registry(ROOT, query=q)
        rem_tsx = f13_craft_qa.discover_remotion_components(ROOT, query=q)
        lib_reg = f13_craft_qa.local_library_registry(ROOT)
        libs = [
            {"key": k, "available": v["available"], "role": v["role"], "file_paths": v["file_paths"]}
            for k, v in lib_reg.items()
            if not q or q in f"{k} {v['role']}".lower()
        ]
        cap = max(5, args.limit // 4)
        return {
            "ok": True,
            "kind": "resources",
            "query": q,
            "libs": libs[:cap],
            "lemo_runnable_demos": demos[:cap],
            "hyperframes_registry": {
                **reg,
                "local_blocks": reg["local_blocks"][:cap],
            },
            "remotion_components": rem_tsx[:cap],
        }

    return {"ok": False, "error": f"Tipo de catálogo no soportado: {kind}"}


def cmd_validate_plan(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    return f13_craft_qa.validate_episode_plan(ep_dir)


def cmd_plan_brief(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    scene_ids = [s.strip() for s in str(getattr(args, "scenes", "") or "").split(",") if s.strip()]
    return f13_craft_qa.build_subagent_brief(
        ep_dir,
        chapter=str(getattr(args, "chapter", "") or "").strip(),
        scene_ids=scene_ids or None,
        write_markdown=not bool(getattr(args, "no_md", False)),
    )


# ---------------------------------------------------------------------------
# 3. Google Flow Direct Bridge CLI (standalone :5050, decoupled from dashboard)
# ---------------------------------------------------------------------------

def _flow_probe_bridge(timeout: float = 2.5) -> tuple[bool, Any, str]:
    import requests
    import security_utils

    try:
        headers = security_utils.studio_auth_headers()
        r = requests.get("http://127.0.0.1:5050/v1/automaton/status", headers=headers, timeout=timeout)
        if r.status_code == 200:
            try:
                return True, r.json(), ""
            except ValueError:
                return True, r.text[:300], ""
        return False, None, f"HTTP {r.status_code}"
    except Exception as exc:
        return False, None, str(exc)


def _normalize_reinicia_role(raw: Any) -> str:
    import unicodedata

    txt = unicodedata.normalize("NFD", str(raw or ""))
    txt = "".join(ch for ch in txt if unicodedata.category(ch) != "Mn")
    txt = re.sub(r"[\s-]+", "_", txt.upper())
    txt = re.sub(r"[^A-Z0-9_]", "", txt).strip("_")
    aliases = {
        "NONE": "NONE",
        "SIN_PERSONAJE": "NONE",
        "NO_CHARACTER": "NONE",
        "SKETCH_2D": "NONE",
        "TRAZO_2D": "NONE",
        "PLANO_CONJUNTO": "PLANO_CONJUNTO",
        "PLANOCONJUNTO": "PLANO_CONJUNTO",
        "TRIO": "PLANO_CONJUNTO",
        "LOS_TRES": "PLANO_CONJUNTO",
        "ALL_THREE": "PLANO_CONJUNTO",
        "EL_AHORA": "EL_AHORA",
        "ELAHORA": "EL_AHORA",
        "AHORA": "EL_AHORA",
        "AMARILLO": "EL_AHORA",
        "EL_MANANA": "EL_MANANA",
        "ELMANANA": "EL_MANANA",
        "MANANA": "EL_MANANA",
        "VIOLETA": "EL_MANANA",
        "PURPURA": "EL_MANANA",
        "EL_HOY": "EL_HOY",
        "ELHOY": "EL_HOY",
        "HOY": "EL_HOY",
        "VERDE": "EL_HOY",
        "VERDE_AGUA": "EL_HOY",
        "MENTA": "EL_HOY",
        "TURQUESA": "EL_HOY",
    }
    return aliases.get(txt, txt)


def _encode_reinicia_character_refs(roles: list[str]) -> dict[str, dict[str, Any]]:
    """Load and encode canonical REINICIA 3D character sheets with deterministic SHA-256 names."""
    import base64
    from io import BytesIO
    from PIL import ImageOps
    import reference_assets

    wanted: list[str] = []
    for raw_r in roles:
        nr = _normalize_reinicia_role(raw_r)
        if nr == "PLANO_CONJUNTO":
            for r in ("EL_AHORA", "EL_MANANA", "EL_HOY"):
                if r not in wanted:
                    wanted.append(r)
        elif nr in ("EL_AHORA", "EL_MANANA", "EL_HOY") and nr not in wanted:
            wanted.append(nr)
    if not wanted:
        return {}

    by_role = {str(it.get("role") or "").strip(): it for it in reference_assets.list_references() if it.get("exists")}
    out: dict[str, dict[str, Any]] = {}
    for role in wanted:
        meta = by_role.get(role)
        if not meta:
            raise FileNotFoundError(f"Referencia oficial de personaje REINICIA faltante: {role}")
        raw = reference_assets.read_reference_bytes(meta)
        with Image.open(BytesIO(raw)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            im.thumbnail((1024, 1024))
            buf = BytesIO()
            im.save(buf, format="JPEG", quality=85, optimize=True)
            jpg_bytes = buf.getvalue()
        digest = hashlib.sha256(jpg_bytes).hexdigest()[:20]
        b64 = base64.b64encode(jpg_bytes).decode("ascii")
        out[role] = {
            "base64": f"data:image/jpeg;base64,{b64}",
            "name": f"{role.lower()}_{digest}.jpg",
            "role": role,
            "label": str(meta.get("label") or role),
            "description": str(meta.get("description") or "").strip(),
        }
    return out


def _encode_local_flow_ref(path_str: str, label: str = "") -> dict[str, Any] | None:
    import base64
    from io import BytesIO
    from PIL import ImageOps

    ref_path = _confine_path(path_str)
    if not ref_path.is_file():
        raise FileNotFoundError(f"Referencia Flow inexistente: {ref_path}")
    with Image.open(ref_path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((1024, 1024))
        buf = BytesIO()
        im.save(buf, format="JPEG", quality=85, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return {
        "base64": f"data:image/jpeg;base64,{b64}",
        "name": ref_path.name,
        "label": label or ref_path.stem,
    }


def cmd_flow_status(_args: argparse.Namespace) -> dict[str, Any]:
    import f13_flow_identity

    ext_present = FLOW_EXT_MANIFEST.is_file()
    bridge_ok, bridge_payload, bridge_error = _flow_probe_bridge(timeout=2.5)
    bridge_connected = bool(isinstance(bridge_payload, dict) and bridge_payload.get("bridge_connected"))
    return {
        "ok": True,
        "bridge_url": "http://127.0.0.1:5050",
        "bridge_reachable": bridge_ok,
        "bridge_connected": bridge_connected,
        "dashboard_required": False,
        "max_batch_size": f13_flow_identity.MAX_BATCH_SIZE,
        "bridge_status": bridge_payload if bridge_ok else None,
        "bridge_error": "" if bridge_ok else bridge_error,
        "external_extension_manifest_present": ext_present,
        "external_extension_path": str(FLOW_EXT_MANIFEST.parent),
        "policy": "ON_DEMAND_ART_ASSET_GENERATION_ONLY",
    }


def cmd_flow_start(args: argparse.Namespace) -> dict[str, Any]:
    import f13_services

    already_ok, payload, _ = _flow_probe_bridge(timeout=1.5)
    started_now = False
    service_info: dict[str, Any] = {}
    if not already_ok:
        res = f13_services.start(selected=["flow"])
        started_now = True
        service_info = (res.get("services") or {}).get("flow") or {}

    wait_ext = max(0.0, float(getattr(args, "wait_extension", 4.0) or 0.0))
    deadline = time.monotonic() + wait_ext
    bridge_ok, payload, bridge_err = _flow_probe_bridge(timeout=2.0)
    bridge_connected = bool(isinstance(payload, dict) and payload.get("bridge_connected"))
    while bridge_ok and not bridge_connected and time.monotonic() < deadline:
        time.sleep(0.5)
        bridge_ok, payload, bridge_err = _flow_probe_bridge(timeout=1.5)
        bridge_connected = bool(isinstance(payload, dict) and payload.get("bridge_connected"))

    out = {
        "ok": bridge_ok,
        "started_now": started_now,
        "services_started": ["flow"] if started_now else [],
        "dashboard_started": False,
        "dashboard_required": False,
        "bridge_url": "http://127.0.0.1:5050",
        "bridge_reachable": bridge_ok,
        "bridge_connected": bridge_connected,
        "bridge_status": payload if bridge_ok else None,
        "service_status": service_info,
    }
    if not bridge_ok:
        out["error"] = bridge_err or "El puente Flow (:5050) no respondió tras iniciar."
    elif not bridge_connected:
        out["hint"] = (
            "Puente :5050 activo sin dashboard, pero la extensión Chrome aún no se conectó. "
            "Abrí Google Flow en Chrome (y recargá la extensión en chrome://extensions si acabás de actualizarla)."
        )
    return out


def cmd_flow_stop(_args: argparse.Namespace) -> dict[str, Any]:
    import f13_services

    res = f13_services.stop(selected=["flow"])
    bridge_ok, _, _ = _flow_probe_bridge(timeout=1.0)
    return {
        "ok": True,
        "stop_result": res,
        "bridge_still_reachable": bridge_ok,
    }


def cmd_flow_probe(args: argparse.Namespace) -> dict[str, Any]:
    """Read-only zero-generation UI/DOM verification probe against the live Flow tab."""
    import requests
    import security_utils

    if getattr(args, "auto_start", False):
        bridge_ok, _, _ = _flow_probe_bridge(timeout=1.5)
        if not bridge_ok:
            start_res = cmd_flow_start(argparse.Namespace(wait_extension=5.0))
            if not start_res.get("ok"):
                return start_res

    bridge_ok, status_payload, bridge_err = _flow_probe_bridge(timeout=2.0)
    if not bridge_ok:
        return {"ok": False, "error": f"Puente Flow :5050 no accesible: {bridge_err}", "zero_generations": True}
    if not (isinstance(status_payload, dict) and status_payload.get("bridge_connected")):
        return {
            "ok": False,
            "error": "Puente :5050 activo pero extensión Chrome desconectada.",
            "bridge_connected": False,
            "zero_generations": True,
        }

    headers = security_utils.studio_auth_headers({"Content-Type": "application/json"})
    open_panel = bool(getattr(args, "open_panel", False))
    timeout_s = max(2.0, min(25.0, float(getattr(args, "timeout", 8.0) or 8.0)))
    req_resp = requests.post(
        "http://127.0.0.1:5050/v1/automaton/probe",
        headers=headers,
        json={"openPanel": open_panel},
        timeout=5,
    )
    if req_resp.status_code >= 300:
        return {
            "ok": False,
            "error": f"El puente rechazó /v1/automaton/probe (HTTP {req_resp.status_code}): {req_resp.text[:240]}",
            "zero_generations": True,
        }
    req_data = req_resp.json()
    probe_id = str(req_data.get("probeId") or "")
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        time.sleep(0.4)
        poll = requests.get("http://127.0.0.1:5050/v1/automaton/probe", headers=headers, timeout=3)
        if poll.status_code == 200:
            pdata = poll.json()
            res = pdata.get("result") or {}
            if res and (not probe_id or str(res.get("probeId") or "") == probe_id):
                return {
                    "ok": bool(res.get("ok", True)),
                    "probe_id": probe_id,
                    "zero_generations": True,
                    "open_panel": open_panel,
                    "result": res,
                }
    return {
        "ok": False,
        "probe_id": probe_id,
        "zero_generations": True,
        "error": (
            "Timeout esperando respuesta de F13_PROBE_UI desde la extensión Chrome. "
            "Si actualizaste los archivos de la extensión, recargala una vez en chrome://extensions y reintentá."
        ),
    }


def cmd_flow_queue(args: argparse.Namespace) -> dict[str, Any]:
    import f13_flow_identity

    ep_dir = _confine_path(args.episode)
    req_path = _confine_path(args.requests)
    reqs = _read_json(req_path, None)
    if not isinstance(reqs, list) or not reqs:
        return {"ok": False, "error": "El archivo de solicitudes Flow debe ser una lista JSON no vacía."}

    max_batch = int(getattr(args, "max_batch", f13_flow_identity.MAX_BATCH_SIZE) or f13_flow_identity.MAX_BATCH_SIZE)
    if max_batch < 1 or max_batch > f13_flow_identity.MAX_BATCH_SIZE:
        return {
            "ok": False,
            "error": (
                f"--max-batch debe estar entre 1 y {f13_flow_identity.MAX_BATCH_SIZE} "
                f"(nunca >= 24); recibido: {max_batch}."
            ),
        }

    allow_reuse = not bool(getattr(args, "no_reuse", False))
    manifest_path = ep_dir / "flow_assets" / "flow_queue.json"
    all_items: list[dict[str, Any]] = []
    reused_items: list[dict[str, Any]] = []
    already_pending_items: list[dict[str, Any]] = []
    to_plan_items: list[dict[str, Any]] = []

    # Check active unresolved checkpoints once to prevent duplicate resends
    scene_nums_all: list[int] = []
    for idx, row in enumerate(reqs, 1):
        scene_nums_all.append(int(row.get("scene") or row.get("escena_num") or idx))
    unresolved_by_scene: dict[int, dict[str, Any]] = {}
    for prev_batch in f13_flow_identity.pending_batches(ep_dir, scene_nums_all):
        for sc_num in f13_flow_identity.unresolved_scene_numbers([prev_batch]):
            req_meta = (prev_batch.get("requests") or {}).get(str(sc_num)) or {}
            unresolved_by_scene[int(sc_num)] = {
                "folder": prev_batch.get("folder", ""),
                "request_id": req_meta.get("request_id", ""),
            }

    for idx, row in enumerate(reqs, 1):
        prompt = str(row.get("prompt") or "").strip()
        if not prompt:
            return {"ok": False, "error": f"Solicitud #{idx} sin prompt válido."}
        scene_num = int(row.get("scene") or row.get("escena_num") or idx)
        asset_id = str(row.get("asset_id") or f"flow_{scene_num:03d}").strip()
        raw_mode = str(row.get("mode") or "").strip()
        asset_type = str(row.get("asset_type") or ("video" if "video" in raw_mode.lower() else "image")).strip().lower()
        if asset_type not in {"image", "video"}:
            return {"ok": False, "error": f"asset_type inválido en solicitud #{idx}: {asset_type}"}
        refs = row.get("reference_images") or []
        raw_char = row.get("personaje_id") or row.get("character") or ""
        char_role = _normalize_reinicia_role(raw_char) if raw_char else ""
        raw_chars_list = row.get("personajes") or row.get("characters") or []
        char_roles_list = (
            [_normalize_reinicia_role(c) for c in raw_chars_list if _normalize_reinicia_role(c) not in ("", "NONE")]
            if isinstance(raw_chars_list, list)
            else []
        )
        has_char_ref = bool(
            (char_role and char_role not in ("NONE",))
            or char_roles_list
        )
        effective_refs_count = (len(refs) if isinstance(refs, list) else 0) + (
            3 if char_role == "PLANO_CONJUNTO" else (len(char_roles_list) if char_roles_list else (1 if has_char_ref else 0))
        )
        mode = raw_mode or (
            (("componentsToVideo" if has_char_ref else "framesToVideo") if (refs or has_char_ref) else "textToVideo")
            if asset_type == "video"
            else ("imageToImage" if (refs or has_char_ref) else "textToImage")
        )
        model = str(row.get("model") or ("Veo 3.1 - Lite" if asset_type == "video" else "Nano Banana 2.1")).strip()
        aspect = str(row.get("aspect_ratio") or row.get("aspectRatio") or "16:9").strip()
        outputs = max(1, min(4, int(row.get("outputs") or 1)))
        quality = str(row.get("quality") or ("720p" if asset_type == "video" else "default")).strip()
        vres = str(row.get("video_resolution") or ("720p" if asset_type == "video" else "")).strip()
        prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        req_cfg = {
            "mode": mode,
            "aspect_ratio": aspect,
            "outputs": outputs,
            "quality": quality,
            "video_resolution": vres,
            "personaje_id": char_role or ("NONE" if not char_roles_list else "+".join(char_roles_list)),
            "references_count": effective_refs_count,
        }
        item: dict[str, Any] = {
            "request_id": asset_id,
            "asset_id": asset_id,
            "episode": ep_dir.name,
            "scene": scene_num,
            "escena_num": scene_num,
            "chapter": str(row.get("chapter") or "ch01"),
            "asset_type": asset_type,
            "mode": mode,
            "model": model,
            "aspect_ratio": aspect,
            "outputs": outputs,
            "quality": quality,
            "video_resolution": vres,
            "personaje_id": char_role,
            "personajes": char_roles_list,
            "reference_images": refs,
            "depends_on": row.get("depends_on"),
            "prompt": prompt,
            "prompt_sha256": prompt_hash,
            "requested_config": req_cfg,
            "generation_status": "queued_local",
            "downloaded_file": "",
            "verification_status": "PENDING",
            "created_at": _now_iso(),
        }

        reused = (
            f13_flow_identity.find_existing_verified_asset(
                ep_dir,
                scene_num=scene_num,
                asset_id=asset_id,
                prompt_sha256=prompt_hash,
                asset_type=asset_type,
            )
            if allow_reuse
            else None
        )
        if reused:
            item["generation_status"] = "reused"
            item["downloaded_file"] = reused["path"]
            item["verification_status"] = "VERIFIED"
            item["reuse_info"] = reused
            if reused.get("request_id"):
                item["request_id"] = reused["request_id"]
            reused_items.append(item)
        elif scene_num in unresolved_by_scene:
            prev_info = unresolved_by_scene[scene_num]
            item["generation_status"] = "awaiting_result"
            item["verification_status"] = "PENDING"
            item["skipped_duplicate_send"] = True
            item["pending_checkpoint"] = prev_info
            if prev_info.get("request_id"):
                item["request_id"] = prev_info["request_id"]
            already_pending_items.append(item)
        else:
            to_plan_items.append(item)
        all_items.append(item)

    planned_batches = f13_flow_identity.plan_batches(to_plan_items, max_batch_size=max_batch)
    batch_summaries = [
        {
            "batch_index": b["batch_index"],
            "batch_total": b["batch_total"],
            "count": b["count"],
            "asset_type": b["asset_type"],
            "mode": b["mode"],
            "model": b["model"],
            "aspect_ratio": b["aspect_ratio"],
            "outputs": b["outputs"],
            "has_dependencies": b["has_dependencies"],
            "scenes": [it["scene"] for it in b["items"]],
            "asset_ids": [it["asset_id"] for it in b["items"]],
        }
        for b in planned_batches
    ]

    if args.submit and getattr(args, "auto_start", False):
        bridge_ok, _, _ = _flow_probe_bridge(timeout=1.5)
        if not bridge_ok:
            cmd_flow_start(argparse.Namespace(wait_extension=5.0))

    status = cmd_flow_status(args)
    payload: dict[str, Any] = {
        "schema_version": 2,
        "episode": ep_dir.name,
        "max_batch_size": max_batch,
        "bridge_reachable": status["bridge_reachable"],
        "bridge_connected": status["bridge_connected"],
        "dashboard_required": False,
        "submitted": False,
        "reused_count": len(reused_items),
        "already_pending_count": len(already_pending_items),
        "to_submit_count": len(to_plan_items),
        "batch_sizes": [b["count"] for b in planned_batches],
        "batches": batch_summaries,
        "dispatched_batches": [],
        "items": all_items,
        "updated_at": _now_iso(),
    }

    if args.submit:
        if not planned_batches:
            payload["submitted"] = False
            payload["note"] = (
                "Sin nuevos prompts para enviar: todos fueron reutilizados o ya tienen un lote pendiente de reconciliación."
            )
            _write_json(manifest_path, payload)
            return {
                "ok": True,
                "manifest": str(manifest_path),
                "count": len(all_items),
                "reused_count": len(reused_items),
                "already_pending_count": len(already_pending_items),
                "to_submit_count": 0,
                "batch_sizes": [],
                "submitted": False,
                "note": payload["note"],
            }
        if not status["bridge_reachable"]:
            payload["blocker"] = "Bridge :5050 no accesible; cola planificada localmente sin pérdida de progreso (usá flow-start o --auto-start)."
            _write_json(manifest_path, payload)
            return {"ok": False, "manifest": str(manifest_path), "error": payload["blocker"]}
        if not status["bridge_connected"]:
            payload["blocker"] = "Bridge :5050 activo pero extensión Chrome desconectada; envío bloqueado para evitar colas ciegas."
            _write_json(manifest_path, payload)
            return {"ok": False, "manifest": str(manifest_path), "error": payload["blocker"]}

        import requests
        import security_utils

        # Dispatch ONLY wave 1 by default so Antigravity inspects/collects before launching wave 2
        target_batches = planned_batches if getattr(args, "all_batches", False) else planned_batches[:1]
        for batch in target_batches:
            b_items = batch["items"]
            ckpt = f13_flow_identity.prepare(ep_dir, b_items)
            folder = ckpt["folder"]
            encoded_refs: dict[str, Any] = {}
            scenes_payload = []
            prompts_payload = []
            for b_it in b_items:
                sc_num = int(b_it["scene"])
                req_entry = (ckpt.get("requests") or {}).get(str(sc_num)) or {}
                f13_req_id = req_entry.get("request_id") or b_it["request_id"]
                b_it["request_id"] = f13_req_id
                b_it["folder"] = folder
                ref_key = "NONE"
                scene_roles: list[str] = []
                if b_it.get("personajes"):
                    scene_roles = [r for r in b_it["personajes"] if r in ("EL_AHORA", "EL_MANANA", "EL_HOY")]
                elif b_it.get("personaje_id") in ("EL_AHORA", "EL_MANANA", "EL_HOY", "PLANO_CONJUNTO"):
                    ref_key = b_it["personaje_id"]
                    scene_roles = ["EL_AHORA", "EL_MANANA", "EL_HOY"] if ref_key == "PLANO_CONJUNTO" else [ref_key]
                if scene_roles:
                    encoded_refs.update(_encode_reinicia_character_refs(scene_roles))
                if b_it.get("reference_images"):
                    ref_paths = b_it["reference_images"]
                    if isinstance(ref_paths, list) and ref_paths:
                        first_ref = str(ref_paths[0])
                        ref_key = f"REF_{sc_num:03d}"
                        encoded_refs[ref_key] = _encode_local_flow_ref(first_ref, label=b_it["asset_id"])
                tagged_prompt = (
                    b_it["prompt"]
                    if b_it["prompt"].startswith(f"[{f13_req_id}]")
                    else f"[{f13_req_id}] Identificador de solicitud. No dibujar ni escribir el identificador. {b_it['prompt']}"
                )
                scenes_payload.append({
                    "escena_num": sc_num,
                    "personaje_id": ref_key,
                    "personajes": scene_roles if len(scene_roles) > 1 and ref_key != "PLANO_CONJUNTO" else [],
                    "request_id": f13_req_id,
                    "asset_id": b_it["asset_id"],
                    "prompt": tagged_prompt,
                })
                prompts_payload.append(tagged_prompt)

            run_body = {
                "instruction": (
                    f"F13 Antigravity Direct · lote {batch['batch_index']}/{batch['batch_total']} "
                    f"({len(prompts_payload)}/{max_batch} máx) · {ep_dir.name}"
                ),
                "mode": batch["mode"],
                "aspectRatio": batch["aspect_ratio"],
                "outputs": batch["outputs"],
                "model": batch["model"],
                "quality": batch["quality"],
                "videoResolution": batch["video_resolution"] or "720p",
                "delayMin": 0,
                "delayMax": 0,
                "concurrentPrompts": min(f13_flow_identity.MAX_BATCH_SIZE, len(prompts_payload)),
                "burstMode": len(prompts_payload) > 1,
                "compoundMode": False,
                "noAutoRetry": True,
                "maxRetries": 0,
                "folder": folder,
                "project_path": str(ep_dir.resolve()),
                "batchIndex": int(batch["batch_index"]),
                "batchTotal": int(batch["batch_total"]),
                "newProjectPerBatch": bool(int(batch["batch_index"]) > 1),
                "replaceActive": False,
                "references": encoded_refs,
                "scenes": scenes_payload,
                "prompts": prompts_payload,
            }
            resp = requests.post(
                "http://127.0.0.1:5050/v1/automaton/run",
                headers=security_utils.studio_auth_headers({"Content-Type": "application/json"}),
                json=run_body,
                timeout=20,
            )
            try:
                rdata = resp.json()
            except ValueError:
                rdata = {"ok": False, "raw": resp.text[:300]}
            if resp.status_code < 300 and rdata.get("ok") is True:
                f13_flow_identity.mark_batch_submitted(ep_dir, folder, bridge_response=rdata)
                for b_it in b_items:
                    b_it["generation_status"] = "submitted"
                payload["dispatched_batches"].append({
                    "batch_index": batch["batch_index"],
                    "folder": folder,
                    "count": len(b_items),
                    "ok": True,
                })
            else:
                err_txt = str(rdata.get("error") or f"HTTP {resp.status_code}")
                for b_it in b_items:
                    b_it["generation_status"] = "submit_failed"
                    b_it["error"] = err_txt
                payload["dispatched_batches"].append({
                    "batch_index": batch["batch_index"],
                    "folder": folder,
                    "count": len(b_items),
                    "ok": False,
                    "error": err_txt,
                })
                _write_json(manifest_path, payload)
                return {
                    "ok": False,
                    "manifest": str(manifest_path),
                    "error": f"Error enviando lote {batch['batch_index']} a /v1/automaton/run: {err_txt}",
                    "dispatched_batches": payload["dispatched_batches"],
                }
        payload["submitted"] = len(payload["dispatched_batches"]) > 0

    _write_json(manifest_path, payload)
    return {
        "ok": True,
        "manifest": str(manifest_path),
        "count": len(all_items),
        "reused_count": len(reused_items),
        "already_pending_count": len(already_pending_items),
        "to_submit_count": len(to_plan_items),
        "batch_sizes": payload["batch_sizes"],
        "batches": batch_summaries,
        "dispatched_batches": payload["dispatched_batches"],
        "submitted": payload["submitted"],
    }


def cmd_flow_results(args: argparse.Namespace) -> dict[str, Any]:
    import f13_flow_identity
    import flow_integration

    ep_dir = _confine_path(args.episode)
    fdir = ep_dir / "flow_assets"
    mdir = ep_dir / "media"
    ckpt_dir = ep_dir / "flow_f13_checkpoints"
    _, download_dir = flow_integration.extension_paths()
    downloads_path = Path(download_dir)

    recovered_files: list[str] = []
    if getattr(args, "recover", False):
        recovered_files = list(f13_flow_identity.recover(ep_dir, download_dir))
        # Also recover verified .mp4/.webm/.mov videos staged under Downloads/<f13id-*>
        if ckpt_dir.is_dir():
            fdir.mkdir(parents=True, exist_ok=True)
            for ckpt in sorted(ckpt_dir.glob("f13id-*.json")):
                cdata = f13_flow_identity.read(ckpt)
                folder = str(cdata.get("folder") or ckpt.stem)
                sdir = downloads_path / folder
                if not sdir.is_dir():
                    continue
                reqs_map = cdata.get("requests") or {}
                accepted_map = cdata.setdefault("accepted", {})
                changed = False
                for sc_key, req in reqs_map.items():
                    if not isinstance(req, dict) or req.get("asset_type") != "video":
                        continue
                    req_id = str(req.get("request_id") or "")
                    if not req_id:
                        continue
                    cands = [
                        p for p in sorted(sdir.iterdir())
                        if p.is_file() and p.suffix.lower() in {".mp4", ".mov", ".webm"}
                        and (p.name.startswith(req_id) or len(reqs_map) == 1)
                    ]
                    if not cands:
                        continue
                    src_vid = cands[0]
                    info = f13_flow_identity._validate_existing_media_file(src_vid, "video")
                    if not info:
                        continue
                    clean_aid = re.sub(r"[^A-Za-z0-9._-]+", "_", str(req.get("asset_id") or f"escena_{int(sc_key):03d}")).strip("_")
                    dest = fdir / f"{clean_aid}{src_vid.suffix.lower()}"
                    if not dest.is_file() or _sha256_file(dest) != info["sha256"]:
                        shutil.copy2(src_vid, dest)
                    accepted_map[sc_key] = {
                        "request_id": req_id,
                        "sha256": info["sha256"],
                        "downloaded_file": str(dest),
                        "verification_status": "VERIFIED",
                    }
                    req["generation_status"] = "verified"
                    req["downloaded_file"] = str(dest)
                    req["verification_status"] = "VERIFIED"
                    req["sha256"] = info["sha256"]
                    cdata["status"] = "finished"
                    changed = True
                    recovered_files.append(str(dest))
                if changed:
                    media_tools.atomic_write_json(str(ckpt), cdata)

    valid_assets: list[dict[str, Any]] = []
    invalid_assets: list[dict[str, Any]] = []
    seen_sha: dict[str, str] = {}

    for scope_name, scan_dir in (("flow_assets", fdir), ("media", mdir)):
        if not scan_dir.is_dir():
            continue
        for p in sorted(scan_dir.iterdir()):
            if not p.is_file() or p.is_symlink():
                continue
            suf = p.suffix.lower()
            if suf in {".png", ".jpg", ".jpeg", ".webp"}:
                info = f13_flow_identity._validate_existing_media_file(p, "image")
                if info:
                    dup_of = seen_sha.get(info["sha256"], "")
                    if not dup_of:
                        seen_sha[info["sha256"]] = str(p)
                    valid_assets.append({
                        "scope": scope_name,
                        "file": p.name,
                        **info,
                        "duplicate_of": dup_of,
                    })
                else:
                    invalid_assets.append({"scope": scope_name, "file": p.name, "error": "invalid_image"})
            elif suf in {".mp4", ".mov", ".webm"}:
                info = f13_flow_identity._validate_existing_media_file(p, "video")
                if info:
                    dup_of = seen_sha.get(info["sha256"], "")
                    if not dup_of:
                        seen_sha[info["sha256"]] = str(p)
                    valid_assets.append({
                        "scope": scope_name,
                        "file": p.name,
                        **info,
                        "duplicate_of": dup_of,
                    })
                else:
                    invalid_assets.append({"scope": scope_name, "file": p.name, "error": "invalid_video"})

    checkpoints: list[dict[str, Any]] = []
    downloads_receipts: list[dict[str, Any]] = []
    if ckpt_dir.is_dir():
        for ckpt in sorted(ckpt_dir.glob("f13id-*.json")):
            data = f13_flow_identity.read(ckpt)
            folder = str(data.get("folder") or ckpt.stem)
            receipt = f13_flow_identity.bridge_receipt(folder)
            checkpoints.append({
                "folder": folder,
                "status": data.get("status", ""),
                "scene_numbers": data.get("scene_numbers") or [],
                "requests_count": len(data.get("requests") or {}),
                "accepted_count": len(data.get("accepted") or {}),
                "requests": data.get("requests") or {},
                "accepted": data.get("accepted") or {},
                "bridge_receipt_state": receipt.get("state", ""),
                "bridge_receipt_error": receipt.get("error", ""),
            })
            staging_dir = downloads_path / folder
            if staging_dir.is_dir():
                for rc in sorted(staging_dir.glob("*.receipt.json")):
                    rdata = f13_flow_identity.read(rc)
                    req_id = str(rdata.get("request_id") or "")
                    img_path = staging_dir / f"{req_id}.png"
                    sha_ok = False
                    if img_path.is_file() and rdata.get("sha256"):
                        sha_ok = _sha256_file(img_path) == str(rdata.get("sha256"))
                    downloads_receipts.append({
                        "folder": folder,
                        "request_id": req_id,
                        "scene_number": rdata.get("scene_number"),
                        "media_id": rdata.get("media_id", ""),
                        "staging_file": str(img_path) if img_path.is_file() else "",
                        "receipt_sha_match": sha_ok,
                        "reusable": sha_ok and img_path.is_file(),
                    })

    queue = _read_json(fdir / "flow_queue.json", {})
    return {
        "ok": True,
        "episode": ep_dir.name,
        "valid_assets": valid_assets,
        "invalid_assets": invalid_assets,
        "recovered_files": recovered_files,
        "checkpoints": checkpoints,
        "downloads_receipts": downloads_receipts,
        "queue": queue,
    }


# ---------------------------------------------------------------------------
# 4. Voice Direction & Segmented Synthesis (Edge TTS / Kokoro Local — NO VoiceStudio)
# ---------------------------------------------------------------------------

def cmd_voice_providers(_args: argparse.Namespace) -> dict[str, Any]:
    env_flags = _load_env_flags()
    edge_ok = False
    try:
        import edge_tts  # noqa: F401
        edge_ok = True
    except Exception:
        edge_ok = False
    kokoro_avail = bool(f13_local_voice.available())
    kokoro_ver = bool(f13_local_voice.verified()) if kokoro_avail else False
    chatterbox_venv = (ROOT / "work" / "f13_chatterbox" / "venv" / "Scripts" / "python.exe").is_file()
    aligner_info = f13_word_aligner.status_info()
    return {
        "ok": True,
        "word_aligner": aligner_info,
        "procedural_sfx": {
            "available": True,
            "kinds": list(f13_procedural_sfx.SUPPORTED_KINDS),
            "commercial_status": "PROCEDURAL_GENERATED_ZERO_RIGHTS",
        },
        "providers": {
            "kokoro-local": {
                "available": kokoro_avail,
                "verified_model_sha256": kokoro_ver,
                "offline": True,
                "commercial_status": "COMMERCIAL_VERIFIED_APACHE2" if kokoro_ver else "LOCAL_UNVERIFIED",
                "voices_es": {
                    "narrator_male": 29,
                    "narrator_male_alex": 29,
                    "narrator_male_santa": 53,
                    "narrator_female": 28,
                },
                "capabilities": ["speed", "pause", "multi_speaker_id", "offline_deterministic"],
                "limitations": ["neutral_es_accent_not_rioplatense", "low_dynamic_range_flat_prosody", "dc_offset_requires_highpass"],
            },
            "gemini-tts": {
                "available": env_flags["GEMINI_API_KEY"] and env_flags["F13_GEMINI_FREE_PROJECT"],
                "api_key_configured": env_flags["GEMINI_API_KEY"],
                "free_project_configured": env_flags["F13_GEMINI_FREE_PROJECT"],
                "default_model": f13_free_voice.MODEL,
                "model_order": [f13_free_voice.MODEL, f13_free_voice.LITE_MODEL],
                "studio_voices": f13_free_voice.STUDIO_VOICES,
                "availability_scope": "local_configuration_only",
                "recommended_voices_es_ar": {"Orus": "masculina firme/conversacional", "Charon": "masculina grave/documental"},
                "capabilities": [
                    "natural_language_acting_style",
                    "per_block_delivery",
                    "multipart_emotional_turns",
                    "multi_speaker_dialogue_up_to_2",
                    "rioplatense_argentine_spanish",
                    "cohesive_paragraph_prosody",
                    "zero_spend_billing_off_guard",
                ],
                "limitations": [
                    "no_native_word_boundary",
                    "free_tier_rpd_rpm_limits",
                    "transient_503_possible",
                    "unpaid_standard_terms_require_human_verification",
                ],
                "commercial_status": "GEMINI_FREE_TIER_VERIFY_TERMS",
            },
            "inworld-tts-2": {"available": False, "reason": "Falta verificar la cuenta, un límite sin sobrecargos y acceso API autorizado."},
            "donatello": {"available": False, "reason": "Acceso automático comercial a USD 0 sin verificar."},
            "external": {
                "available": True,
                "offline": True,
                "commercial_status": "USER_OWNED_EXTERNAL_AUDIO",
                "capabilities": [
                    "import_user_wav_mp3",
                    "48khz_stereo_pcm_normalization",
                    "dc_offset_removal",
                    "speech_interval_alignment",
                ],
            },
            "edge-tts": {
                "available": edge_ok,
                "offline": False,
                "default_voice": DEFAULT_EDGE_VOICE,
                "default_global_speed": DEFAULT_EDGE_SPEED,
                "commercial_status": "PRIVATE_REVIEW_ONLY",
                "capabilities": ["rate", "pitch", "volume", "word_boundary_exact", "pause"],
                "limitations": ["synthetic_prosody_no_native_acting", "private_review_only"],
            },
            "chatterbox-local": {
                "available": chatterbox_venv,
                "commercial_status": "NOT_INSTALLED" if not chatterbox_venv else "LOCAL_MIT",
            },
        },
        "retired": ["VoiceStudio (permanently excluded per F13 consolidation policy)"],
    }


async def _edge_synth_one(text: str, voice: str, rate: str, pitch: str, volume: str, out_mp3: Path) -> list[dict[str, Any]]:
    import edge_tts

    comm = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        volume=volume,
        boundary="WordBoundary",
    )
    words: list[dict[str, Any]] = []
    with out_mp3.open("wb") as fh:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                fh.write(chunk["data"])
            elif ctype == "WordBoundary":
                st = float(chunk["offset"]) / 1e7
                dur = float(chunk["duration"]) / 1e7
                words.append({
                    "text": str(chunk.get("text") or "").strip(),
                    "start_sec": round(st, 4),
                    "end_sec": round(st + max(0.03, dur), 4),
                })
    return words


def _align_words_by_speech_intervals(wav_path: Path, text: str) -> list[dict[str, Any]]:
    """Align spoken words proportionally across real FFmpeg speech intervals (non-silent spans)."""
    tokens = [w for w in re.split(r"\s+", text.strip()) if w]
    dur = float(media_tools.audio_duration_seconds(str(wav_path)) or 0.0)
    if not tokens or dur <= 0:
        return []
    ff = media_tools.ffmpeg_executable()
    proc = subprocess.run(
        [ff, "-hide_banner", "-nostats", "-i", str(wav_path), "-af", "silencedetect=n=-38dB:d=0.18", "-f", "null", "-"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    stderr = proc.stderr or ""
    starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", stderr)]
    silences = []
    for idx, st in enumerate(starts):
        en = ends[idx] if idx < len(ends) else dur
        silences.append((max(0.0, st), min(dur, en)))
    speech: list[tuple[float, float]] = []
    cur = 0.0
    for s0, s1 in silences:
        if s0 > cur + 0.04:
            speech.append((cur, s0))
        cur = max(cur, s1)
    if dur > cur + 0.04:
        speech.append((cur, dur))
    if not speech:
        speech = [(0.0, dur)]
    total_speech = sum(b - a for a, b in speech)
    weights = [max(2, len(re.sub(r"[^\wáéíóúüñ]", "", t))) for t in tokens]
    total_w = float(sum(weights))

    def _map_t(speech_pos: float) -> float:
        acc = 0.0
        for a, b in speech:
            span = b - a
            if acc + span >= speech_pos:
                return a + (speech_pos - acc)
            acc += span
        return speech[-1][1]

    out = []
    w_acc = 0.0
    for tok, w in zip(tokens, weights):
        s_pos = (w_acc / total_w) * total_speech
        w_acc += w
        e_pos = (w_acc / total_w) * total_speech
        st = _map_t(s_pos)
        en = max(st + 0.04, _map_t(e_pos))
        out.append({"text": tok, "start_sec": round(st, 4), "end_sec": round(en, 4)})
    return out


def _align_words(
    wav_path: Path,
    text: str,
    aligner: str = "auto",
    whisper_model: str = "base",
    language: str = "es",
    fallback_tag: str = "speech_interval_aligned",
) -> tuple[list[dict[str, Any]], str]:
    """Use local CPU Faster-Whisper when requested/available; fall back cleanly to FFmpeg speech intervals."""
    mode = str(aligner or "auto").strip().lower()
    if mode in {"auto", "faster-whisper"} and f13_word_aligner.available():
        try:
            res = f13_word_aligner.align_audio(
                wav_path,
                media_tools.ffmpeg_executable(),
                reference_text=text,
                language=language or "es",
                model_size=whisper_model or "base",
            )
            if res.get("ok") and res.get("words"):
                return list(res["words"]), f"faster_whisper_{res.get('model', whisper_model or 'base')}"
        except Exception:
            if mode == "faster-whisper":
                raise
    return _align_words_by_speech_intervals(wav_path, text), fallback_tag


def cmd_align_audio(args: argparse.Namespace) -> dict[str, Any]:
    audio_path = _confine_path(args.audio)
    if not audio_path.is_file():
        return {"ok": False, "error": f"Audio no encontrado: {audio_path}"}
    ref_text = str(args.text or "").strip()
    if args.text_file:
        tf = _confine_path(args.text_file)
        if not tf.is_file():
            return {"ok": False, "error": f"Archivo de texto no encontrado: {tf}"}
        ref_text = tf.read_text(encoding="utf-8-sig").strip()

    mode = str(args.aligner or "auto").strip().lower()
    model = str(args.model or "base").strip().lower()
    lang = str(args.language or "es").strip().lower()

    if mode in {"auto", "faster-whisper"} and f13_word_aligner.available():
        res = f13_word_aligner.align_audio(
            audio_path,
            media_tools.ffmpeg_executable(),
            reference_text=ref_text,
            language=lang,
            model_size=model,
        )
        words = res.get("words") or []
        timing_source = f"faster_whisper_{res.get('model', model)}"
        meta = {k: v for k, v in res.items() if k != "words"}
    else:
        if mode == "faster-whisper":
            return {"ok": False, "error": "faster-whisper no está instalado en este entorno."}
        words = _align_words_by_speech_intervals(audio_path, ref_text)
        timing_source = "speech_interval_aligned"
        meta = {
            "ok": bool(words),
            "aligner": "speech-intervals",
            "duration_sec": round(float(media_tools.audio_duration_seconds(str(audio_path)) or 0.0), 3),
        }

    cues = _build_subtitle_cues(words, max_chars=int(args.max_chars), max_words=int(args.max_words))
    payload = {
        "ok": bool(words),
        "audio": str(audio_path),
        "timing_source": timing_source,
        "word_count": len(words),
        "cue_count": len(cues),
        "meta": meta,
        "words": words,
        "subtitles": cues,
    }
    if args.out:
        out_p = _confine_path(args.out)
        _write_json(out_p, payload)
        payload["out_json"] = str(out_p)
    if args.srt_out:
        srt_p = _confine_path(args.srt_out)
        _write_srt(cues, srt_p)
        payload["out_srt"] = str(srt_p)
    return payload


def cmd_synth_sfx(args: argparse.Namespace) -> dict[str, Any]:
    out_p = _confine_path(args.out)
    dur = float(args.duration) if args.duration is not None else None
    f13_procedural_sfx.write_procedural_wav(
        out_p,
        kind=args.kind,
        pitch=float(args.pitch),
        duration=dur,
        seed=int(args.seed),
    )
    return {
        "ok": out_p.is_file(),
        "kind": args.kind,
        "out_wav": str(out_p),
        "sample_rate": f13_procedural_sfx.SR,
        "duration_sec": _wav_duration_fast(out_p),
        "rights_status": "PROCEDURAL_GENERATED_ZERO_RIGHTS",
    }


def _build_subtitle_cues(words: list[dict[str, Any]], max_chars: int = 44, max_words: int = 8) -> list[dict[str, Any]]:
    cues: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []
    buf_len = 0
    for w in words:
        txt = str(w.get("text") or "").strip()
        if not txt:
            continue
        gap = (float(w["start_sec"]) - float(buf[-1]["end_sec"])) if buf else 0.0
        add = len(txt) + (1 if buf else 0)
        if buf and (buf_len + add > max_chars or len(buf) >= max_words or gap > 0.65):
            cues.append({
                "text": " ".join(x["text"] for x in buf),
                "start_sec": round(float(buf[0]["start_sec"]), 3),
                "end_sec": round(float(buf[-1]["end_sec"]), 3),
            })
            buf, buf_len = [], 0
        buf.append(w)
        buf_len += len(txt) + (1 if len(buf) > 1 else 0)
        if txt.endswith((".", "?", "!", "…")) and len(buf) >= 2:
            cues.append({
                "text": " ".join(x["text"] for x in buf),
                "start_sec": round(float(buf[0]["start_sec"]), 3),
                "end_sec": round(float(buf[-1]["end_sec"]), 3),
            })
            buf, buf_len = [], 0
    if buf:
        cues.append({
            "text": " ".join(x["text"] for x in buf),
            "start_sec": round(float(buf[0]["start_sec"]), 3),
            "end_sec": round(float(buf[-1]["end_sec"]), 3),
        })
    return cues


def _write_srt(cues: list[dict[str, Any]], out_srt: Path) -> None:
    lines = []
    for idx, c in enumerate(cues, 1):
        lines.append(str(idx))
        lines.append(f"{_fmt_srt_time(c['start_sec'])} --> {_fmt_srt_time(c['end_sec'])}")
        lines.append(c["text"])
        lines.append("")
    out_srt.parent.mkdir(parents=True, exist_ok=True)
    out_srt.write_text("\n".join(lines), encoding="utf-8")


def _validate_allowed_keys(obj: dict[str, Any], allowed: set[str], label: str) -> None:
    unknown = sorted(set(obj.keys()) - allowed)
    if unknown:
        raise ValueError(f"Claves desconocidas en {label}: {unknown}. Permitidas: {sorted(allowed)}")


_TTS_INLINE_TAG_RE = re.compile(r"<[a-zA-Z][a-zA-Z0-9_\s-]{0,30}>")
DEFAULT_GEMINI_MULTIPART_TARGET_WORDS = 185
DEFAULT_GEMINI_MULTIPART_MAX_WORDS = 260
DEFAULT_GEMINI_MULTIPART_MAX_CHARS = 2100
EXPLICIT_GROUP_MAX_WORDS = 450
EXPLICIT_GROUP_MAX_CHARS = 3600
MAX_GEMINI_MULTIPART_PARTS = 16
MAX_GEMINI_MULTIPART_PAYLOAD_CHARS = 12000
DRAMATIC_PAUSE_SPLIT_SEC = 1.0


def _strip_tts_inline_tags(text: str) -> str:
    """Strip Gemini 3.8 inline vocal tags (e.g. <short pause>, <sigh>) for alignment and subtitles."""
    cleaned = _TTS_INLINE_TAG_RE.sub(" ", str(text or ""))
    return re.sub(r"\s+", " ", cleaned).strip()


def _spoken_tokens(text: str) -> list[str]:
    cleaned = _strip_tts_inline_tags(text)
    return [tok for tok in re.split(r"\s+", cleaned) if tok] if cleaned else []


def _resolve_cast_map(spec: dict[str, Any]) -> dict[str, dict[str, str]]:
    raw_cast = spec.get("cast")
    if raw_cast is None:
        return {}
    if not isinstance(raw_cast, list) or not raw_cast:
        raise ValueError("cast en voice_script.json debe ser una lista no vacía de hablantes.")
    cast_map: dict[str, dict[str, str]] = {}
    for idx, entry in enumerate(raw_cast):
        if not isinstance(entry, dict):
            raise ValueError(f"cast[{idx}] inválido en voice_script.json.")
        _validate_allowed_keys(entry, {"speaker", "voice", "style", "style_prompt"}, f"cast[{idx}]")
        sp = str(entry.get("speaker") or "").strip()
        vc = str(entry.get("voice") or "").strip()
        if not sp or not vc:
            raise ValueError(f"cast[{idx}] requiere speaker y voice no vacíos.")
        if sp in cast_map:
            raise ValueError(f"Hablante duplicado en cast: {sp!r}.")
        cast_map[sp] = {
            "speaker": sp,
            "voice": vc,
            "style": str(entry.get("style") or entry.get("style_prompt") or "").strip(),
        }
    return cast_map


def _split_gemini_fragment(fragment: dict) -> list[dict]:
    """Keep the words and paragraph order when a cloud voice block is long."""
    remaining = str(fragment.get("text") or "").strip()
    parts = []
    while remaining:
        words = list(re.finditer(r"\S+", remaining))
        limit = min(6000, words[549].end() if len(words) > 550 else len(remaining))
        if limit >= len(remaining):
            parts.append(remaining)
            break
        boundary = max((m.end() for m in re.finditer(r"[.!?…](?=\s)", remaining[:limit + 1])
                        if m.end() >= limit * .65), default=0)
        if not boundary:
            boundary = max((w.end() for w in words if w.end() <= limit), default=0)
        if not boundary:
            raise ValueError("La locución contiene una palabra que excede el tamaño de bloque.")
        parts.append(remaining[:boundary])
        remaining = remaining[boundary:].lstrip()
    if len(parts) <= 1:
        return [fragment]
    return [
        {**fragment, "text": part,
         "pause_before_ms": fragment.get("pause_before_ms", 0) if idx == 0 else 0,
         "pause_after_ms": fragment.get("pause_after_ms", 180) if idx == len(parts) - 1 else 0}
        for idx, part in enumerate(parts)
    ]


def _partition_segment_balanced(
    segment: list[dict[str, Any]],
    *,
    is_explicit_group: bool,
    target_words: int,
    max_words: int,
    max_chars: int,
    max_parts: int = MAX_GEMINI_MULTIPART_PARTS,
    max_payload_chars: int = MAX_GEMINI_MULTIPART_PAYLOAD_CHARS,
) -> list[list[dict[str, Any]]]:
    """Split a contiguous narrative segment into balanced multipart batches respecting real model limits."""
    if len(segment) <= 1:
        return [segment]

    eff_max_words = max(max_words, EXPLICIT_GROUP_MAX_WORDS) if is_explicit_group else max_words
    eff_max_chars = max(max_chars, EXPLICIT_GROUP_MAX_CHARS) if is_explicit_group else max_chars
    eff_target_words = eff_max_words if is_explicit_group else min(target_words, eff_max_words)

    tot_words = sum(item["word_count"] for item in segment)
    tot_chars = sum(item["text_chars"] for item in segment)
    tot_payload = sum(item["payload_chars"] for item in segment)

    if (
        len(segment) <= max_parts
        and tot_words <= eff_target_words
        and tot_chars <= eff_max_chars
        and tot_payload <= max_payload_chars
    ):
        return [segment]

    k_est = max(
        2,
        math.ceil(tot_words / max(1, eff_target_words)),
        math.ceil(tot_chars / max(1, eff_max_chars)),
        math.ceil(len(segment) / max(1, max_parts)),
        math.ceil(tot_payload / max(1, max_payload_chars)),
    )
    bal_words = tot_words / float(k_est)
    bal_chars = tot_chars / float(k_est)

    batches: list[list[dict[str, Any]]] = []
    cur: list[dict[str, Any]] = []
    cur_w = 0
    cur_c = 0
    cur_p = 0

    for item in segment:
        iw = item["word_count"]
        ic = item["text_chars"]
        ip = item["payload_chars"]
        hard_overflow = bool(cur) and (
            len(cur) + 1 > max_parts
            or cur_w + iw > eff_max_words
            or cur_c + ic > eff_max_chars
            or cur_p + ip > max_payload_chars
        )
        soft_overflow = (
            bool(cur)
            and (len(batches) + 1 < k_est)
            and cur_w >= bal_words * 0.85
            and (cur_w + iw > bal_words * 1.15 or cur_c + ic > bal_chars * 1.15)
        )
        if hard_overflow or soft_overflow:
            batches.append(cur)
            cur = [item]
            cur_w, cur_c, cur_p = iw, ic, ip
        else:
            cur.append(item)
            cur_w += iw
            cur_c += ic
            cur_p += ip
    if cur:
        batches.append(cur)
    return batches


def _plan_gemini_multipart_batches(
    items: list[dict[str, Any]],
    *,
    multipart_enabled: bool,
    target_words: int = DEFAULT_GEMINI_MULTIPART_TARGET_WORDS,
    max_words: int = DEFAULT_GEMINI_MULTIPART_MAX_WORDS,
    max_chars: int = DEFAULT_GEMINI_MULTIPART_MAX_CHARS,
) -> list[list[dict[str, Any]]]:
    """Group chapter fragments by narrative/emotional continuity and Gemini 3.8 speaker/size limits."""
    if not items:
        return []
    if not multipart_enabled:
        return [[item] for item in items]

    segments: list[list[dict[str, Any]]] = []
    cur_seg: list[dict[str, Any]] = []
    cur_speakers: dict[str, str] = {}

    for item in items:
        sp = item["speaker"]
        vc = item["voice"]
        grp = item["group"]
        must_split = False
        if cur_seg:
            prev = cur_seg[-1]
            if grp != prev["group"]:
                must_split = True
            elif not grp and (
                item["pause_before"] >= DRAMATIC_PAUSE_SPLIT_SEC
                or prev["pause_after"] >= DRAMATIC_PAUSE_SPLIT_SEC
            ):
                must_split = True
            elif sp in cur_speakers and cur_speakers[sp] != vc:
                must_split = True
            elif sp not in cur_speakers and len(cur_speakers) >= f13_free_voice.MAX_INTERACTIONS_SPEAKERS:
                must_split = True
        if must_split:
            segments.append(cur_seg)
            cur_seg = []
            cur_speakers = {}
        cur_seg.append(item)
        cur_speakers[sp] = vc
    if cur_seg:
        segments.append(cur_seg)

    batches: list[list[dict[str, Any]]] = []
    for seg in segments:
        is_explicit = bool(seg[0]["group"])
        batches.extend(
            _partition_segment_balanced(
                seg,
                is_explicit_group=is_explicit,
                target_words=target_words,
                max_words=max_words,
                max_chars=max_chars,
            )
        )
    return batches


def _map_batch_words_to_fragments(
    batch_items: list[dict[str, Any]],
    raw_words: list[dict[str, Any]],
    *,
    cid: str,
    ch_cursor: float,
    pause_before: float,
    lead: float,
    spoken: float,
    eff_speed: float,
    batch_id: str,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Assign aligned batch words back to each original fragment's line_id and compute real fragment spans."""
    counts = [len(item["spoken_tokens"]) for item in batch_items]
    total_expected = sum(counts)
    n_raw = len(raw_words)

    slices: list[list[dict[str, Any]]] = []
    if n_raw == total_expected:
        pos = 0
        for cnt in counts:
            slices.append(raw_words[pos:pos + cnt])
            pos += cnt
    elif total_expected > 0 and n_raw > 0:
        acc = 0
        prev_idx = 0
        for idx, cnt in enumerate(counts):
            acc += cnt
            next_idx = n_raw if idx == len(counts) - 1 else min(n_raw, int(round((acc / float(total_expected)) * n_raw)))
            next_idx = max(prev_idx, next_idx)
            slices.append(raw_words[prev_idx:next_idx])
            prev_idx = next_idx
    else:
        slices = [[] for _ in batch_items]

    mapped_words: list[dict[str, Any]] = []
    frag_timings: list[dict[str, Any]] = []
    last_end = round(ch_cursor + pause_before, 3)

    for item, frag_raw_words in zip(batch_items, slices):
        adj_words: list[dict[str, Any]] = []
        for w in frag_raw_words:
            ws = max(0.0, float(w["start_sec"]) - lead) / eff_speed
            we = max(ws + 0.03, min(spoken, float(w["end_sec"]) - lead) / eff_speed)
            rec = {
                "line_id": item["line_id"],
                "chapter_id": cid,
                "text": w["text"],
                "start_sec": round(ch_cursor + pause_before + ws, 3),
                "end_sec": round(ch_cursor + pause_before + we, 3),
            }
            adj_words.append(rec)
            mapped_words.append(rec)
        if adj_words:
            f_start = adj_words[0]["start_sec"]
            f_end = adj_words[-1]["end_sec"]
            last_end = f_end
        else:
            f_start = last_end
            f_end = last_end
        frag_timings.append({
            "line_id": item["line_id"],
            "chapter_id": cid,
            "speaker": item["speaker"],
            "voice": item["voice"],
            "batch_id": batch_id,
            "start_sec": f_start,
            "end_sec": f_end,
            "duration_sec": round(max(0.0, f_end - f_start), 3),
            "word_count": len(adj_words),
        })
    return mapped_words, frag_timings


def cmd_voice(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    script_path = _confine_path(args.script)
    if script_path.suffix.lower() == ".txt":
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", script_path.read_text(encoding="utf-8-sig")) if p.strip()]
        spec = {"chapters": [{"chapter_id": getattr(args, "chapter", "ch01"),
                              "fragments": [{"text": paragraph} for paragraph in paragraphs]}]}
    else:
        spec = _read_json(script_path, None)
    if not isinstance(spec, dict) or not spec.get("chapters"):
        return {"ok": False, "error": "voice_script.json inválido o sin chapters[]."}

    _validate_allowed_keys(
        spec,
        {"schema_version", "provider", "voice", "model", "global_speed", "style", "style_prompt", "aligner",
         "whisper_model", "chapters", "fallback_voices", "source_engine", "commercial_status", "commercial_cleared",
         "rights_note", "multipart", "multipart_max_words", "multipart_max_chars", "cast"},
        "voice_script.json",
    )
    cast_map = _resolve_cast_map(spec)
    if "multipart" in spec and type(spec["multipart"]) is not bool:
        raise ValueError("multipart en voice_script.json debe ser booleano.")
    if "multipart_max_words" in spec:
        mw = spec["multipart_max_words"]
        if type(mw) is not int or not 60 <= mw <= 500:
            raise ValueError("multipart_max_words debe ser un entero entre 60 y 500.")
    if "multipart_max_chars" in spec:
        mc = spec["multipart_max_chars"]
        if type(mc) is not int or not 400 <= mc <= 4500:
            raise ValueError("multipart_max_chars debe ser un entero entre 400 y 4500.")

    for c_idx, c_item in enumerate(spec.get("chapters") or []):
        if not isinstance(c_item, dict) or not c_item.get("chapter_id"):
            raise ValueError(f"Capítulo #{c_idx} inválido en voice_script.json (falta chapter_id).")
        _validate_allowed_keys(c_item, {"chapter_id", "audio_file", "fragments"}, f"chapters[{c_idx}]")
        for f_idx, f_item in enumerate(c_item.get("fragments") or []):
            if not isinstance(f_item, dict):
                raise ValueError(f"Fragmento {c_idx}/{f_idx} inválido en voice_script.json.")
            _validate_allowed_keys(
                f_item,
                {"line_id", "text", "style", "style_prompt", "delivery", "voice", "speaker", "group",
                 "speed", "rate", "pitch", "volume", "pause_before_ms", "pause_after_ms",
                 "preserve_exact_timing", "audio_file", "words"},
                f"chapters[{c_idx}].fragments[{f_idx}]",
            )
            sp = str(f_item.get("speaker") or "").strip()
            if sp and cast_map and sp not in cast_map:
                raise ValueError(f"Fragmento {c_idx}/{f_idx} refiere a speaker ausente en cast: {sp!r}.")

    mapping = spec.get("fallback_voices", {})
    if not isinstance(mapping, dict) or any(
        not name.strip() or type(sid) is not int or sid < 0 for name, sid in mapping.items()
    ):
        raise ValueError("fallback_voices debe asignar cada voz Gemini elegida a un SID Kokoro entero.")

    provider = str(args.provider or spec.get("provider") or "gemini-tts").strip().lower()
    target_model = str(args.model or spec.get("model") or f13_free_voice.MODEL).strip()
    if provider == "gemini-tts" and target_model in f13_free_voice.INTERACTIONS_MODELS:
        for chapter in spec["chapters"]:
            chapter["fragments"] = [
                part for frag in chapter.get("fragments") or [] for part in _split_gemini_fragment(frag)
            ]

    (ep_dir / "audio" / "cache").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ep_dir / "audio") as staging:
        result = _run_voice(args, ep_dir, spec, Path(staging))
    failure = result.get("voice_failure")
    if not failure or provider != "gemini-tts":
        return result
    if failure["code"] in {"GEMINI_SAFETY_BLOCKED", "GEMINI_REQUEST_REJECTED"}:
        return result

    lead = str(args.voice or spec.get("voice") or (next(iter(cast_map.values()))["voice"] if cast_map else f13_free_voice.MASTER_VOICE))

    def _frag_voice_for_fallback(frag: dict) -> str:
        sp = str(frag.get("speaker") or "").strip()
        if frag.get("voice"):
            return str(frag["voice"])
        if sp and sp in cast_map:
            return cast_map[sp]["voice"]
        return lead

    voices = {_frag_voice_for_fallback(frag) for ch in spec["chapters"]
              for frag in ch.get("fragments") or [] if str(frag.get("text") or "").strip()}
    distinct = voices and voices <= mapping.keys() and len({mapping[voice] for voice in voices}) == len(voices)
    if not (distinct and f13_local_voice.available() and f13_local_voice.verified()):
        result["fallback"] = "Confirmá una asignación fallback_voices a Kokoro local verificado o aportá una locución autorizada."
        result["alternatives"] = [
            "Esperar el restablecimiento de cuota/disponibilidad y reanudar con el mismo voice_script.json (el caché conserva bloques ya sintetizados).",
            "Importar una locución aprobada externa con --provider external.",
            "Solo si aceptás menor expresividad vocal offline, definir explícitamente fallback_voices hacia Kokoro verificado.",
        ]
        return result
    fallback = {
        **spec,
        "cast": None,
        "multipart": False,
        "chapters": [
            {**ch, "fragments": [{**frag, "voice": str(mapping.get(_frag_voice_for_fallback(frag), ""))}
                                   for frag in ch.get("fragments") or []]}
            for ch in spec["chapters"]
        ],
    }
    fallback.pop("cast", None)
    with tempfile.TemporaryDirectory(dir=ep_dir / "audio") as staging:
        return _run_voice(args, ep_dir, fallback, Path(staging), fallback_info=failure)


def _run_voice(args: argparse.Namespace, ep_dir: Path, spec: dict, staging: Path, *, fallback_info=None) -> dict[str, Any]:
    provider = "kokoro-local" if fallback_info else str(args.provider or spec.get("provider") or "gemini-tts").strip().lower()
    cast_map = _resolve_cast_map(spec) if not fallback_info else {}
    default_voice_map = {
        "edge-tts": DEFAULT_EDGE_VOICE,
        "kokoro-local": "",
        "gemini-tts": next(iter(cast_map.values()))["voice"] if cast_map else f13_free_voice.MASTER_VOICE,
        "external": "user_external",
    }
    voice_id = "según_fragmento" if fallback_info else str(args.voice or spec.get("voice") or default_voice_map.get(provider, DEFAULT_EDGE_VOICE))
    default_speed = DEFAULT_EDGE_SPEED if provider == "edge-tts" else 1.0
    global_speed = float(args.global_speed if args.global_speed is not None else spec.get("global_speed", default_speed))
    gemini_model = str(getattr(args, "model", "") or spec.get("model") or f13_free_voice.MODEL).strip()
    aligner = str(getattr(args, "aligner", "") or spec.get("aligner") or "auto").strip().lower()
    whisper_model = str(getattr(args, "whisper_model", "") or spec.get("whisper_model") or "base").strip().lower()
    script_style = str(spec.get("style") or spec.get("style_prompt") or "").strip()

    cli_no_multipart = bool(getattr(args, "no_multipart", False))
    spec_multipart = spec.get("multipart", True)
    multipart_enabled = (
        provider == "gemini-tts"
        and gemini_model in f13_free_voice.INTERACTIONS_MODELS
        and bool(spec_multipart)
        and not cli_no_multipart
    )
    mp_max_words = int(spec.get("multipart_max_words") or DEFAULT_GEMINI_MULTIPART_MAX_WORDS)
    mp_target_words = min(DEFAULT_GEMINI_MULTIPART_TARGET_WORDS, mp_max_words)
    mp_max_chars = int(spec.get("multipart_max_chars") or DEFAULT_GEMINI_MULTIPART_MAX_CHARS)

    if provider == "kokoro-local" and not f13_local_voice.available():
        return {"ok": False, "error": "kokoro-local no disponible en work/f13_kokoro."}

    gemini_api_key = ""
    gemini_project_id = ""
    gemini_active_model = gemini_model
    gemini_used_models: set[str] = set()
    if provider == "gemini-tts" and gemini_model not in f13_free_voice.MODELS:
        raise ValueError("Modelo Gemini TTS fuera de la ruta gratuita.")

    cache_dir = ep_dir / "audio" / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    chapter_summaries = []
    chapter_wavs: list[Path] = []
    chapter_word_records = []
    model_fallbacks = []
    used_voices = set()
    episode_words: list[dict[str, Any]] = []
    episode_fragments: list[dict[str, Any]] = []
    episode_cursor = 0.0
    timing_sources = set()
    requests_synthesized = 0
    cache_hits = 0
    total_multipart_batches = 0
    used_multipart_synthesis = False

    def _read_valid_cache(ident_obj: dict[str, Any], ext: str) -> tuple[Path, Path, dict[str, Any] | None]:
        key = hashlib.sha256(json.dumps(ident_obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:24]
        c_audio = cache_dir / f"{key}.{ext}"
        c_meta = cache_dir / f"{key}.json"
        if c_audio.is_file() and c_meta.is_file():
            meta = _read_json(c_meta, {})
            if meta.get("identity") == ident_obj and meta.get("sha256") == _sha256_file(c_audio):
                return c_audio, c_meta, meta
        return c_audio, c_meta, None

    def _maybe_upgrade_cached_alignment(
        c_audio: Path,
        c_meta: Path,
        meta: dict[str, Any],
        ident_obj: dict[str, Any],
        ref_text: str,
    ) -> tuple[list[dict[str, Any]], str]:
        raw_words = meta.get("words") or []
        t_src = str(meta.get("timing_source") or "")
        if (
            provider in {"gemini-tts", "kokoro-local", "external"}
            and (
                t_src == "gemini_alignment_pending"
                or (
                    aligner == "faster-whisper"
                    and not t_src.startswith("faster_whisper_")
                    and meta.get("alignment_model_attempted") != whisper_model
                    and f13_word_aligner.available()
                )
            )
            and t_src != "external_supplied_words"
        ):
            raw_words, t_src = _align_words(
                c_audio, ref_text, aligner=aligner, whisper_model=whisper_model,
                fallback_tag=f"{provider.split('-')[0]}_speech_interval_aligned",
            )
            _write_json(c_meta, {
                **meta,
                "identity": ident_obj,
                "sha256": _sha256_file(c_audio),
                "timing_source": t_src,
                "words": raw_words,
                "alignment_model_attempted": whisper_model if aligner != "speech-intervals" and f13_word_aligner.available() else None,
            })
        return raw_words, t_src

    for ch in spec["chapters"]:
        cid = str(ch["chapter_id"])
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", cid):
            raise ValueError(f"Identificador de capítulo inválido: {cid!r}.")
        frags = list(ch.get("fragments") or [])
        if not frags:
            continue
        ch_words: list[dict[str, Any]] = []
        ch_fragments: list[dict[str, Any]] = []
        ch_batch_summaries: list[dict[str, Any]] = []
        ch_parts: list[Path] = []
        ch_cursor = 0.0

        # Pre-normalize spoken fragments for this chapter
        norm_items: list[dict[str, Any]] = []
        for idx, frag in enumerate(frags):
            text = str(frag.get("text") or "").strip()
            if not text:
                continue
            rate = str(frag.get("rate") or "+0%")
            pitch = str(frag.get("pitch") or "+0Hz")
            volume = str(frag.get("volume") or "+0%")
            default_pause_after_ms = 0 if provider == "external" else (180 if provider == "gemini-tts" else 240)
            pause_before = max(0.0, min(2.0, float(frag.get("pause_before_ms", 0)) / 1000.0))
            pause_after = max(0.0, min(2.5, float(frag.get("pause_after_ms", default_pause_after_ms)) / 1000.0))
            frag_speaker = str(frag.get("speaker") or "").strip()
            cast_entry = cast_map.get(frag_speaker) if frag_speaker else None
            frag_voice = str(frag.get("voice") or (cast_entry["voice"] if cast_entry else "") or voice_id)
            if cast_entry and frag_voice != cast_entry["voice"]:
                raise ValueError(f"Fragmento {cid}/{idx} contradice la voz del cast para {frag_speaker!r}.")
            if not frag_speaker:
                frag_speaker = frag_voice
            if provider == "kokoro-local" and not re.fullmatch(r"[0-9]+", frag_voice):
                raise ValueError("Kokoro requiere un SID numérico explícito en --voice, voice_script.json o cada fragmento.")
            frag_speed = float(frag.get("speed", 1.0))
            frag_style = str(frag.get("style") or frag.get("style_prompt") or (cast_entry["style"] if cast_entry else "") or script_style).strip()
            frag_delivery = str(frag.get("delivery") or "").strip()
            if provider == "gemini-tts" and gemini_model in f13_free_voice.INTERACTIONS_MODELS:
                local_style = str(frag.get("style") or frag.get("style_prompt") or "").strip()
                base_style = (cast_entry["style"] if cast_entry and cast_entry["style"] else "") or script_style or f13_free_voice.style_for_voice(frag_voice)
                frag_style = f13_free_voice.compose_speech_style(base_style, local_style, "")
                if not local_style and not frag_delivery:
                    frag_delivery = ("Marcá la curiosidad en las preguntas sin sobreactuar." if "?" in text
                                     else "Marcá el énfasis exclamativo de forma natural." if "!" in text
                                     else "Dejá respirar las ideas y enfatizá los contrastes con naturalidad.")
            used_voices.add(frag_voice)
            ext_audio_ref = str(frag.get("audio_file") or ch.get("audio_file") or "").strip()
            ext_path: Path | None = None
            ext_sha = ""
            if provider == "external":
                if not ext_audio_ref:
                    raise ValueError(f"Proveedor 'external' requiere audio_file en {cid}/{idx}.")
                ext_path = _resolve_audio_asset(ep_dir, ext_audio_ref)
                ext_sha = _sha256_file(ext_path)

            legacy_ident: dict[str, Any] = {
                "provider": provider,
                "voice": frag_voice,
                "text": text,
                "rate": rate,
                "pitch": pitch,
                "volume": volume,
                "frag_speed": frag_speed,
            }
            if provider == "gemini-tts":
                legacy_ident.update({"model": gemini_model, "style": frag_style, "delivery": frag_delivery})
            elif provider == "external":
                legacy_ident.update({"external_sha256": ext_sha})

            spoken_toks = _spoken_tokens(text)
            spoken_txt = " ".join(spoken_toks)
            norm_items.append({
                "orig_idx": idx,
                "line_id": str(frag.get("line_id") or f"{cid}_{idx + 1:02d}"),
                "frag": frag,
                "text": text,
                "spoken_text": spoken_txt or text,
                "spoken_tokens": spoken_toks,
                "word_count": len(spoken_toks) or len(re.findall(r"\S+", text)),
                "text_chars": len(text),
                "payload_chars": len(text) + len(frag_style) + len(frag_delivery),
                "rate": rate,
                "pitch": pitch,
                "volume": volume,
                "pause_before": pause_before,
                "pause_after": pause_after,
                "voice": frag_voice,
                "speaker": frag_speaker,
                "group": str(frag.get("group") or "").strip(),
                "frag_speed": frag_speed,
                "style": frag_style,
                "delivery": frag_delivery,
                "preserve_exact": bool(frag.get("preserve_exact_timing", provider in {"external", "gemini-tts"})),
                "ext_path": ext_path,
                "legacy_ident": legacy_ident,
            })

        if not norm_items:
            continue

        batches = (
            _plan_gemini_multipart_batches(
                norm_items,
                multipart_enabled=multipart_enabled,
                target_words=mp_target_words,
                max_words=mp_max_words,
                max_chars=mp_max_chars,
            )
            if provider == "gemini-tts"
            else [[item] for item in norm_items]
        )

        # Preserve full backward compatibility: if a multipart batch misses its multipart cache
        # but ALL constituent single fragments already exist in audio/cache, reuse those cached singles (0 API calls).
        resolved_batches: list[list[dict[str, Any]]] = []
        for batch in batches:
            if provider == "gemini-tts" and len(batch) > 1:
                batch_cast_order: list[dict[str, str]] = []
                seen_sp: set[str] = set()
                for it in batch:
                    if it["speaker"] not in seen_sp:
                        seen_sp.add(it["speaker"])
                        batch_cast_order.append({"speaker": it["speaker"], "voice": it["voice"]})
                mp_ident = {
                    "provider": "gemini-tts",
                    "mode": "multipart",
                    "model": gemini_model,
                    "cast": batch_cast_order,
                    "parts": [
                        {
                            "speaker": it["speaker"],
                            "voice": it["voice"],
                            "text": it["text"],
                            "style": it["style"],
                            "delivery": it["delivery"],
                        }
                        for it in batch
                    ],
                }
                _, _, mp_meta = _read_valid_cache(mp_ident, "wav")
                if mp_meta is None and all(_read_valid_cache(it["legacy_ident"], "wav")[2] is not None for it in batch):
                    for it in batch:
                        resolved_batches.append([it])
                    continue
            resolved_batches.append(batch)

        with tempfile.TemporaryDirectory(dir=str(ep_dir / "audio")) as tmp_s:
            tmp = Path(tmp_s)
            for b_idx, batch in enumerate(resolved_batches):
                is_mp_batch = provider == "gemini-tts" and len(batch) > 1
                batch_id = f"{cid}_b{b_idx + 1:02d}"
                first_item = batch[0]
                last_item = batch[-1]
                pause_before = first_item["pause_before"]
                pause_after = last_item["pause_after"]
                preserve_exact = all(it["preserve_exact"] for it in batch)
                combined_spoken_text = " ".join(it["spoken_text"] for it in batch if it["spoken_text"]).strip()

                if is_mp_batch:
                    total_multipart_batches += 1
                    used_multipart_synthesis = True
                    batch_cast: list[dict[str, str]] = []
                    seen_sp = set()
                    for it in batch:
                        if it["speaker"] not in seen_sp:
                            seen_sp.add(it["speaker"])
                            batch_cast.append({"speaker": it["speaker"], "voice": it["voice"]})
                    mp_parts = [
                        {
                            "speaker": it["speaker"],
                            "voice": it["voice"],
                            "text": it["text"],
                            "style": it["style"],
                            "delivery": it["delivery"],
                        }
                        for it in batch
                    ]
                    ident: dict[str, Any] = {
                        "provider": "gemini-tts",
                        "mode": "multipart",
                        "model": gemini_model,
                        "cast": batch_cast,
                        "parts": mp_parts,
                    }
                    ext = "wav"
                else:
                    ident = first_item["legacy_ident"]
                    ext = "mp3" if provider == "edge-tts" else "wav"

                cached_audio, cached_meta, meta = _read_valid_cache(ident, ext)
                reused = meta is not None
                if reused:
                    cache_hits += 1
                    if provider == "gemini-tts" and meta.get("actual_model"):
                        gemini_active_model = meta["actual_model"]
                        gemini_used_models.add(gemini_active_model)
                        model_fallbacks.extend(meta.get("model_fallbacks") or [])
                    raw_words, t_src = _maybe_upgrade_cached_alignment(
                        cached_audio, cached_meta, meta, ident, combined_spoken_text,
                    )
                else:
                    audio_meta: dict[str, Any] = {}
                    if provider == "edge-tts":
                        raw_words = asyncio.run(_edge_synth_one(
                            first_item["text"], first_item["voice"], first_item["rate"],
                            first_item["pitch"], first_item["volume"], cached_audio,
                        ))
                        t_src = "edge_word_boundary"
                        if not cached_audio.is_file() or cached_audio.stat().st_size < 512:
                            raise RuntimeError(f"Edge TTS no generó audio válido para {cid}/{first_item['orig_idx']}.")
                    elif provider == "kokoro-local":
                        sid = int(first_item["voice"])
                        arg_text = first_item["text"]
                        if os.name == "nt":
                            enc = arg_text.encode("utf-8")
                            arg_text = enc.decode("mbcs", errors="replace")
                        cmd = [
                            str(f13_local_voice.CLI), "--provider=cpu", "--num-threads=2", "--print-args=false",
                            f"--kokoro-model={f13_local_voice.MODEL / 'model.onnx'}",
                            f"--kokoro-voices={f13_local_voice.MODEL / 'voices.bin'}",
                            f"--kokoro-tokens={f13_local_voice.MODEL / 'tokens.txt'}",
                            f"--kokoro-data-dir={f13_local_voice.MODEL / 'espeak-ng-data'}",
                            "--kokoro-lang=es", f"--sid={sid}",
                            f"--speed={max(0.85, min(1.2, first_item['frag_speed'] * global_speed)):.3f}",
                            f"--output-filename={cached_audio}", "--", arg_text,
                        ]
                        res = subprocess.run(cmd, capture_output=True, timeout=180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                        if res.returncode != 0 or not cached_audio.is_file() or cached_audio.stat().st_size < 1024:
                            raise RuntimeError(f"Kokoro falló ({res.returncode}) en {cid}/{first_item['orig_idx']}.")
                        raw_words, t_src = _align_words(
                            cached_audio, combined_spoken_text, aligner=aligner, whisper_model=whisper_model,
                            fallback_tag="kokoro_speech_interval_aligned",
                        )
                    elif provider == "gemini-tts":
                        if not gemini_api_key:
                            gemini_api_key = _load_env_value("GEMINI_API_KEY")
                        eff_models = f13_free_voice.select_available_models(
                            gemini_project_id, preferred_model=gemini_active_model,
                        )
                        cooldown = [{"model": gemini_active_model, "reason": "GEMINI_FREE_QUOTA", "error_kind": "cooldown"}] if gemini_active_model not in eff_models else []
                        # generate / generate_multipart verifies the free-tier project before requesting synthesis.
                        try:
                            if not gemini_api_key:
                                raise f13_free_voice.VoicePause("GEMINI_KEY_MISSING", error_kind="configuration")
                            with f13_retry_policy.request_scope(ep_dir, "voice"):
                                if is_mp_batch:
                                    wav_bytes, gemini_meta = f13_free_voice.generate_multipart(
                                        mp_parts,
                                        gemini_api_key,
                                        voice=first_item["voice"],
                                        cast=batch_cast,
                                        models=eff_models,
                                        style="",
                                        block_id=batch_id,
                                    )
                                else:
                                    wav_bytes, gemini_meta = f13_free_voice.generate(
                                        first_item["text"],
                                        first_item["voice"],
                                        gemini_api_key,
                                        delivery=first_item["delivery"],
                                        models=eff_models,
                                        style=first_item["style"] or None,
                                        block_id=first_item["line_id"],
                                    )
                        except f13_free_voice.VoicePause as exc:
                            failure = {"code": str(exc), "kind": exc.error_kind or "verification", "model": exc.model or gemini_model}
                            return {"ok": False, "error": str(exc), "chapter": cid, "fragment": first_item["orig_idx"] + 1,
                                    "batch_id": batch_id, "batch_fragments": [it["line_id"] for it in batch],
                                    "model": failure["model"], "retry_at": exc.retry_at, "voice_failure": failure,
                                    "model_fallbacks": model_fallbacks + cooldown, "resume_with_same_script": True}
                        except f13_retry_policy.RequestAuthorizationError as exc:
                            failure = {"code": str(exc), "kind": "request_authorization", "model": gemini_active_model}
                            return {"ok": False, "error": str(exc), "chapter": cid, "fragment": first_item["orig_idx"] + 1,
                                    "batch_id": batch_id, "batch_fragments": [it["line_id"] for it in batch],
                                    "voice_failure": failure, "resume_with_same_script": True}
                        requests_synthesized += 1
                        gemini_project_id = gemini_meta["project_id"]
                        gemini_active_model = gemini_meta["model"]
                        gemini_used_models.add(gemini_active_model)
                        events = cooldown + [
                            {k: row.get(k) for k in ("model", "reason", "error_kind")}
                            for row in gemini_meta.get("model_fallbacks", [])
                        ]
                        model_fallbacks.extend(events)
                        audio_meta = {
                            "actual_model": gemini_active_model,
                            "model_fallbacks": events,
                            "multipart": bool(is_mp_batch),
                            "parts_count": len(batch),
                        }
                        if is_mp_batch:
                            audio_meta["cast"] = batch_cast
                            audio_meta["fragment_word_counts"] = [len(it["spoken_tokens"]) for it in batch]
                        # Preserve generated audio even if local alignment is interrupted.
                        _write_json(cached_meta, {
                            **audio_meta,
                            "identity": ident,
                            "sha256": hashlib.sha256(wav_bytes).hexdigest(),
                            "timing_source": "gemini_alignment_pending",
                            "words": [],
                        })
                        cached_audio.write_bytes(wav_bytes)
                        raw_words, t_src = _align_words(
                            cached_audio, combined_spoken_text, aligner=aligner, whisper_model=whisper_model,
                            fallback_tag="gemini_speech_interval_aligned",
                        )
                    elif provider == "external":
                        ext_path = first_item["ext_path"]
                        assert ext_path is not None
                        media_tools.run_ffmpeg([
                            "-y", "-i", str(ext_path),
                            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
                            str(cached_audio),
                        ])
                        if isinstance(first_item["frag"].get("words"), list) and first_item["frag"]["words"]:
                            raw_words = first_item["frag"]["words"]
                            t_src = "external_supplied_words"
                        else:
                            raw_words, t_src = _align_words(
                                cached_audio, combined_spoken_text, aligner=aligner, whisper_model=whisper_model,
                                fallback_tag="external_speech_interval_aligned",
                            )
                    else:
                        raise ValueError(f"Proveedor de voz no soportado en CLI directa: {provider}")
                    _write_json(cached_meta, {
                        **audio_meta,
                        "identity": ident,
                        "sha256": _sha256_file(cached_audio),
                        "timing_source": t_src,
                        "words": raw_words,
                        "alignment_model_attempted": whisper_model if t_src.endswith("speech_interval_aligned")
                        and aligner in {"auto", "faster-whisper"} and f13_word_aligner.available() else None,
                    })
                timing_sources.add(t_src)

                raw_dur = float(_wav_duration_fast(cached_audio) or media_tools.audio_duration_seconds(str(cached_audio)) or 0.0)
                if raw_dur <= 0.05:
                    raise RuntimeError(f"Fragmento vacío en {cid}/{batch_id}.")
                if preserve_exact:
                    lead = 0.0
                    tail = raw_dur
                else:
                    lead = max(0.0, min(0.22, float(raw_words[0]["start_sec"]) - 0.06)) if raw_words else 0.0
                    tail = min(raw_dur, max(float(raw_words[-1]["end_sec"]) + 0.16, raw_dur - 0.25)) if raw_words else raw_dur
                spoken = max(0.05, tail - lead)

                # Apply ONE global speed pass for edge-tts (and optional user override for gemini/external if != 1.0)
                eff_speed = 1.0 if provider == "kokoro-local" else global_speed
                fade_out = max(0.0, spoken - 0.01)
                filters = [
                    f"atrim=start={lead:.6f}:end={tail:.6f}",
                    "asetpts=PTS-STARTPTS",
                    "highpass=f=25:poles=1",
                    "afade=t=in:st=0:d=0.008",
                    f"afade=t=out:st={fade_out:.6f}:d=0.008",
                ]
                if abs(eff_speed - 1.0) > 0.001:
                    filters.append(f"atempo={eff_speed:.4f}")
                if pause_before > 0.005:
                    filters.append(f"adelay={pause_before * 1000.0:.2f}:all=1")
                if pause_after > 0.005:
                    filters.append(f"apad=pad_dur={pause_after:.4f}")

                part_wav = tmp / f"part_{b_idx:03d}.wav"
                media_tools.run_ffmpeg([
                    "-y", "-i", str(cached_audio),
                    "-af", ",".join(filters),
                    "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
                    str(part_wav),
                ])
                part_dur = float(_wav_duration_fast(part_wav) or 0)
                mapped_words, mapped_frags = _map_batch_words_to_fragments(
                    batch,
                    raw_words,
                    cid=cid,
                    ch_cursor=ch_cursor,
                    pause_before=pause_before,
                    lead=lead,
                    spoken=spoken,
                    eff_speed=eff_speed,
                    batch_id=batch_id,
                )
                ch_words.extend(mapped_words)
                ch_fragments.extend(mapped_frags)
                ch_batch_summaries.append({
                    "batch_id": batch_id,
                    "multipart": bool(is_mp_batch),
                    "parts_count": len(batch),
                    "line_ids": [it["line_id"] for it in batch],
                    "reused_cache": bool(reused),
                    "start_sec": round(ch_cursor, 3),
                    "end_sec": round(ch_cursor + part_dur, 3),
                    "duration_sec": round(part_dur, 3),
                })
                ch_parts.append(part_wav)
                ch_cursor += part_dur

            ch_wav = staging / f"{cid}_voice.wav"
            draft_wav = tmp / "chapter.wav"
            with wave.open(str(draft_wav), "wb") as chapter_audio:
                chapter_audio.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
                for part_wav in ch_parts:
                    with wave.open(str(part_wav), "rb") as part:
                        while block := part.readframes(48000):
                            chapter_audio.writeframesraw(block)
            os.replace(draft_wav, ch_wav)

        ch_dur = round(float(_wav_duration_fast(ch_wav) or ch_cursor), 3)
        ch_cues = _build_subtitle_cues(ch_words)
        chapter_word_records.append((ep_dir / "audio" / f"{cid}_words.json", {
            "chapter_id": cid,
            "provider": provider,
            "voice": voice_id,
            "global_speed": global_speed,
            "timing_source": sorted(timing_sources),
            "duration_sec": ch_dur,
            "fragments": ch_fragments,
            "batches": ch_batch_summaries,
            "words": ch_words,
            "subtitles": ch_cues,
        }))
        for w in ch_words:
            episode_words.append({
                **w,
                "episode_start_sec": round(episode_cursor + w["start_sec"], 3),
                "episode_end_sec": round(episode_cursor + w["end_sec"], 3),
            })
        for ft in ch_fragments:
            episode_fragments.append({
                **ft,
                "episode_start_sec": round(episode_cursor + ft["start_sec"], 3),
                "episode_end_sec": round(episode_cursor + ft["end_sec"], 3),
            })
        chapter_wavs.append(ch_wav)
        chapter_summaries.append({
            "chapter_id": cid,
            "voice_wav": str(ep_dir / "audio" / ch_wav.name),
            "duration_sec": ch_dur,
            "word_count": len(ch_words),
            "fragment_count": len(ch_fragments),
            "batch_count": len(ch_batch_summaries),
            "subtitle_cues": len(ch_cues),
            "episode_offset_sec": round(episode_cursor, 3),
        })
        episode_cursor += ch_dur

    # Concatenate raw voice master (48 kHz stereo PCM)
    raw_master = ep_dir / "audio" / "voice_master_raw.wav"
    if not chapter_wavs:
        return {"ok": False, "error": "El guion de voz no contiene fragmentos hablados."}
    with tempfile.TemporaryDirectory(dir=staging) as tmp_s:
        ct = Path(tmp_s) / "concat_ep.txt"
        staged_master = staging / raw_master.name
        ct.write_text("\n".join(f"file '{p.as_posix()}'" for p in chapter_wavs) + "\n", encoding="utf-8")
        media_tools.run_ffmpeg([
            "-y", "-f", "concat", "-safe", "0", "-i", str(ct),
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
            str(staged_master),
        ])
    for ch_wav in chapter_wavs:
        os.replace(ch_wav, ep_dir / "audio" / ch_wav.name)
    os.replace(staged_master, raw_master)
    for path, words in chapter_word_records:
        _write_json(path, words)

    ep_cues = _build_subtitle_cues([
        {"text": w["text"], "start_sec": w["episode_start_sec"], "end_sec": w["episode_end_sec"]}
        for w in episode_words
    ])
    _write_srt(ep_cues, ep_dir / "packaging" / "subtitles.srt")
    _write_json(ep_dir / "audio" / "episode_words.json", {
        "provider": provider,
        "voice": voice_id,
        "global_speed": global_speed,
        "total_duration_sec": round(episode_cursor, 3),
        "chapters": chapter_summaries,
        "fragments": episode_fragments,
        "words": episode_words,
        "subtitles": ep_cues,
    })

    if provider == "kokoro-local" and f13_local_voice.verified():
        commercial_status = "COMMERCIAL_VERIFIED_APACHE2"
        commercial_cleared = True
        rights_note = "Kokoro local (Apache-2.0) verificado por SHA-256."
    elif provider == "gemini-tts":
        review_note = str(spec.get("rights_note") or "").strip()
        commercial_cleared = spec.get("commercial_cleared") is True and bool(review_note)
        commercial_status = "GEMINI_FREE_TIER_HUMAN_REVIEWED" if commercial_cleared else "GEMINI_FREE_TIER_VERIFY_TERMS"
        origin_note = (
            f"La síntesis nueva usó el proyecto {gemini_project_id}, verificado sin facturación."
            if gemini_project_id else "Se reutilizó el audio local del caché."
        )
        rights_note = (
            f"Google Gemini TTS Free Tier (modelo solicitado: {gemini_model}). {origin_note} "
            + (f"Revisión comercial declarada por el usuario. {review_note}" if commercial_cleared else
               "Requiere verificación humana de términos comerciales unpaid_standard "
               "(https://ai.google.dev/gemini-api/terms) antes de monetización comercial.")
        )
    elif provider == "external":
        commercial_cleared = spec.get("commercial_cleared") is True
        commercial_status = str(spec.get("commercial_status") or (
            "USER_OWNED_EXTERNAL_AUDIO" if commercial_cleared else "EXTERNAL_RIGHTS_UNDECLARED"
        ))
        rights_note = str(
            spec.get("rights_note")
            or "Audio narrado externo/propio importado por el usuario. La titularidad y derechos dependen del origen declarado."
        )
    else:
        commercial_status = "PRIVATE_REVIEW_ONLY"
        commercial_cleared = False
        rights_note = "Edge TTS es únicamente para revisión privada/piloto técnico; no cuenta con licencia comercial acreditada para monetización."

    synthesis_mode = "multipart" if used_multipart_synthesis else "single_part"
    rights_report = {
        "provider": provider,
        "voice": voice_id,
        "model": gemini_model if provider == "gemini-tts" else str(spec.get("source_engine") or ""),
        "actual_models": sorted(gemini_used_models),
        "voices_used": sorted(used_voices),
        "synthesis_mode": synthesis_mode,
        "multipart_batches": total_multipart_batches,
        "requests_synthesized": requests_synthesized,
        "cache_hits": cache_hits,
        "plan": "unpaid_standard" if provider == "gemini-tts" else "offline" if provider == "kokoro-local" else None,
        "model_fallbacks": model_fallbacks,
        "provider_fallback": fallback_info,
        "global_speed": global_speed,
        "commercial_status": commercial_status,
        "commercial_cleared": commercial_cleared,
        "note": rights_note,
        "generated_at": _now_iso(),
    }
    _write_json(ep_dir / "audio" / "voice_rights_report.json", rights_report)

    state_path = ep_dir / "episode_state.json"
    state = _read_json(state_path, {}) or {}
    state["voice"] = {
        "ok": True,
        "provider": provider,
        "voice": voice_id,
        "synthesis_mode": synthesis_mode,
        "multipart_batches": total_multipart_batches,
        "requests_synthesized": requests_synthesized,
        "cache_hits": cache_hits,
        "provider_fallback": fallback_info,
        "model_fallbacks": model_fallbacks,
        "global_speed": global_speed,
        "commercial_status": commercial_status,
        "total_duration_sec": round(episode_cursor, 3),
        "chapters": chapter_summaries,
        "updated_at": _now_iso(),
    }
    state["updated_at"] = _now_iso()
    _write_json(state_path, state)
    _sync_compatible_dossier(ep_dir, state)

    return {
        "ok": True,
        "provider": provider,
        "voice": voice_id,
        "synthesis_mode": synthesis_mode,
        "multipart_batches": total_multipart_batches,
        "requests_synthesized": requests_synthesized,
        "cache_hits": cache_hits,
        "commercial_status": commercial_status,
        "total_duration_sec": round(episode_cursor, 3),
        "voice_master_raw": str(raw_master),
        "subtitles_srt": str(ep_dir / "packaging" / "subtitles.srt"),
        "chapters": chapter_summaries,
        "actual_models": sorted(gemini_used_models),
        "voices_used": sorted(used_voices),
        "provider_fallback": fallback_info,
        "model_fallbacks": model_fallbacks,
    }


# ---------------------------------------------------------------------------
# 5. Chapter Check (Lint + Snapshots + Contact Sheet) & Chapter Render
# ---------------------------------------------------------------------------

def _make_contact_sheet(images_with_labels: list[tuple[Path, str]], out_png: Path, cols: int = 3, tile_w: int = 640, tile_h: int = 360) -> Path:
    valid = [(p, lbl) for p, lbl in images_with_labels if p.is_file()]
    if not valid:
        raise ValueError("No hay imágenes válidas para construir el contact sheet.")
    rows = math.ceil(len(valid) / cols)
    pad = 12
    bar_h = 28
    canvas_w = cols * tile_w + (cols + 1) * pad
    canvas_h = rows * (tile_h + bar_h) + (rows + 1) * pad
    sheet = Image.new("RGB", (canvas_w, canvas_h), (14, 16, 22))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    for idx, (img_path, lbl) in enumerate(valid):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = pad + r * (tile_h + bar_h + pad)
        with Image.open(img_path) as im:
            thumb = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            sheet.paste(thumb, (x, y))
        draw.rectangle([x, y + tile_h, x + tile_w, y + tile_h + bar_h], fill=(24, 28, 38))
        draw.text((x + 8, y + tile_h + 5), lbl[:60], fill=(235, 240, 248), font=font)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png, format="PNG")
    return out_png


def _ensure_local_gsap(source_dir: Path) -> None:
    target = source_dir / "gsap.min.js"
    if not target.is_file():
        if ROOT_GSAP_MIN.is_file():
            shutil.copy2(ROOT_GSAP_MIN, target)
        elif os.path.isfile(hyperframes_backend.VENDORED_GSAP):
            shutil.copy2(hyperframes_backend.VENDORED_GSAP, target)


def cmd_check_chapter(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    src_dir = _confine_path(args.source)
    cid = args.chapter
    engine = args.engine.lower()

    if engine == "hyperframes":
        _ensure_local_gsap(src_dir)
        lint = hyperframes_backend.lint_hyperframes_project(str(src_dir))
        if args.at:
            at_secs = [float(x.strip()) for x in args.at.split(",") if x.strip()]
        else:
            at_secs = [0.5, 4.0, 9.0, 15.0, 22.0, 29.0]
        if getattr(args, "burst", ""):
            parts = [float(x.strip()) for x in str(args.burst).split(":") if x.strip()]
            if len(parts) == 3 and parts[2] > 0 and parts[1] >= parts[0]:
                cur_t = parts[0]
                while cur_t <= parts[1] + 1e-6 and len(at_secs) < 48:
                    at_secs.append(round(cur_t, 3))
                    cur_t += parts[2]
        if args.transitions:
            for ts in [float(x.strip()) for x in args.transitions.split(",") if x.strip()]:
                # 4-frame seam-gate strip (~2 frames apart at 30 fps) to expose mask leaks, contact jumps & handoffs
                for dt in (-0.07, 0.0, 0.07, 0.14):
                    at_secs.append(max(0.0, round(ts + dt, 3)))
        at_secs = sorted(set(round(s, 3) for s in at_secs))

        snap_dir = ep_dir / "qa" / f"{cid}_snapshots"
        if snap_dir.exists():
            shutil.rmtree(snap_dir, ignore_errors=True)
        snap = hyperframes_backend.snapshot_hyperframes_frames(str(src_dir), at_secs, str(snap_dir), timeout_sec=120)
        sheet_path = ""
        frames = [Path(f) for f in (snap.get("frames") or [])]
        if frames:
            labeled = [(p, f"{cid} | {p.stem}") for p in frames]
            cs = _make_contact_sheet(labeled, ep_dir / "qa" / f"{cid}_contact_sheet.png", cols=3)
            sheet_path = str(cs)
        snap_motion = f13_craft_qa.analyze_snapshots_motion(frames, at_secs) if frames else {}
        plan_check = f13_craft_qa.validate_episode_plan(ep_dir) if getattr(args, "check_plan", False) else None
        return {
            "ok": bool(lint.get("ok") and snap.get("ok")),
            "chapter": cid,
            "engine": "hyperframes",
            "lint": lint,
            "snapshot_ok": bool(snap.get("ok")),
            "timestamps": at_secs,
            "frames": [str(p) for p in frames],
            "contact_sheet": sheet_path,
            "snapshot_motion": snap_motion,
            "plan_check": plan_check,
            "stderr_tail": snap.get("stderr_tail", ""),
        }

    if engine == "remotion":
        bun_exe = shutil.which("bun") or os.path.join(os.path.expanduser("~"), ".bun", "bin", "bun.exe")
        proc = subprocess.run(
            [bun_exe, "x", "tsc", "--noEmit", "-p", str(ROOT / "remotion" / "tsconfig.json")],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            timeout=90,
            encoding="utf-8",
            errors="replace",
        )
        return {
            "ok": proc.returncode == 0,
            "chapter": cid,
            "engine": "remotion",
            "tsc_returncode": proc.returncode,
            "stdout_tail": (proc.stdout or "")[-500:],
            "stderr_tail": (proc.stderr or "")[-500:],
        }

    return {"ok": False, "error": f"Motor no soportado: {engine}"}


def cmd_qa_check(args: argparse.Namespace) -> dict[str, Any]:
    """Run lightweight functional QA: plan completeness, storyboard vs code, temporal stillness/continuity & music audibility."""
    ep_dir = _confine_path(args.episode)
    video_mp4 = _confine_path(args.video) if getattr(args, "video", "") else None
    src_dirs = [_confine_path(args.source)] if getattr(args, "source", "") else None
    report = f13_craft_qa.run_episode_qa(
        ep_dir,
        media_tools.ffmpeg_executable(),
        video_mp4=video_mp4,
        source_dirs=src_dirs,
        sample_fps=float(getattr(args, "sample_fps", 2.0) or 2.0),
        still_min_sec=float(getattr(args, "still_min_sec", 3.5) or 3.5),
    )
    if getattr(args, "preview_mp4", False):
        target_v = video_mp4 or (ep_dir / "output" / "final_1080p.mp4")
        if target_v.is_file():
            prev_out = ep_dir / "qa" / "preview_480p.mp4"
            prev_out.parent.mkdir(parents=True, exist_ok=True)
            media_tools.run_ffmpeg([
                "-y", "-i", str(target_v),
                "-vf", "scale=854:480:flags=bilinear,fps=15,format=yuv420p",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
                "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart",
                str(prev_out),
            ])
            report["preview_mp4"] = str(prev_out)
    _write_json(ep_dir / "qa" / "qa_report.json", report)
    report["report_json"] = str(ep_dir / "qa" / "qa_report.json")
    return report


def cmd_render_preflight(args: argparse.Namespace) -> dict[str, Any]:
    output_dir = _confine_path(args.output_dir)
    while not output_dir.is_dir():
        output_dir = output_dir.parent
    return hyperframes_backend.render_storage(
        args.duration, args.width, args.height, args.fps, str(output_dir),
        workers=args.workers, engine=args.engine,
    )


def cmd_render_chapter(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    src_dir = _confine_path(args.source)
    cid = args.chapter
    engine = args.engine.lower()
    out_mp4 = ep_dir / "chapters" / f"{cid}_video.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    state_path = ep_dir / "episode_state.json"
    state = _read_json(state_path, {}) or {}
    prev = (state.get("chapters") or {}).get(cid) or {}
    src_hash = _sha256_tree(src_dir)

    target_w = int(getattr(args, "width", 1920) or 1920)
    target_h = int(getattr(args, "height", 1080) or 1080)
    render_options = {"quality": args.quality, "crf": args.crf, "composition": args.composition,
                      "props_sha256": _sha256_file(_confine_path(args.props)) if args.props else ""}

    if not args.force and prev.get("status") in {"rendered", "approved"} and out_mp4.is_file():
        if (
            prev.get("source_sha256") == src_hash
            and prev.get("video_sha256") == _sha256_file(out_mp4)
            and int(prev.get("width") or 1920) == target_w
            and int(prev.get("height") or 1080) == target_h
            and prev.get("engine") == engine
            and int(prev.get("fps") or 30) == int(args.fps)
            and prev.get("render_options") in (None, render_options)
        ):
            info = f13_render_contract.inspect_media(str(out_mp4))
            return {
                "ok": True,
                "chapter": cid,
                "reused_checkpoint": True,
                "output_mp4": str(out_mp4),
                "video_sha256": prev["video_sha256"],
                "media": info,
            }

    target_crf = max(14, min(32, int(getattr(args, "crf", 22) or 22)))
    target_workers = max(1, min(4, int(getattr(args, "workers", 2) or 2)))
    duration = getattr(args, "duration", None)
    if duration is None and engine == "hyperframes" and (src_dir / "index.html").is_file():
        html = (src_dir / "index.html").read_text(encoding="utf-8-sig")
        root = re.search(r'(<[^>]+\bdata-composition-id\s*=[^>]+>)', html, re.I)
        if root:
            match = re.search(r"""\bdata-duration\s*=\s*["']([0-9.]+)["']""", root[1])
            if match:
                duration = float(match[1])
    if duration is None and engine == "hyperframes" and (src_dir / "film.js").is_file():
        match = re.search(r"\bconst\s+DUR\s*=\s*(\d+(?:\.\d+)?)\s*;", (src_dir / "film.js").read_text(encoding="utf-8-sig"))
        if match:
            duration = float(match[1])
    if duration is None:
        duration = prev.get("duration_sec")
    if not duration:
        return {"ok": False, "error": "Indicá --duration en segundos para estimar el espacio de render."}
    storage = hyperframes_backend.render_storage(
        float(duration), target_w, target_h, int(args.fps), str(out_mp4.parent),
        workers=target_workers, engine=engine,
    )
    if not storage["ok"]:
        return {"ok": False, "error": "Espacio estimado insuficiente para el tramo.", "storage": storage}
    timeout = getattr(args, "timeout", None) or max(900, math.ceil(float(duration) * 15 + 300))

    if engine == "hyperframes":
        staged_gsap = not (src_dir / "gsap.min.js").is_file()
        _ensure_local_gsap(src_dir)
        if staged_gsap:
            src_hash = _sha256_tree(src_dir)
        raw_out = ep_dir / "chapters" / f"{cid}_raw_hf.mp4"
        res = hyperframes_backend.render_html_composition_with_hyperframes(
            str(src_dir),
            str(raw_out),
            fps=int(args.fps),
            quality=args.quality,
            workers=target_workers,
            crf=target_crf,
            timeout_sec=timeout,
            enforce_lint=True,
            project_dir=str(ep_dir),
            browser_gpu=getattr(args, "browser_gpu", "auto"),
        )
        if not res.get("ok"):
            return {"ok": False, "chapter": cid, "engine": "hyperframes", "detail": res}
        raw_info = f13_render_contract.inspect_media(raw_out)
        canvas = {"width": target_w, "height": target_h, "fps": int(args.fps)}
        copy_video = f13_render_contract.copyable_video_signature(raw_out, canvas, raw_info["frames"])
        if copy_video and raw_info["video_streams"] == 1 and not raw_info["has_audio"]:
            os.replace(raw_out, out_mp4)
        else:
            video_args = ["-c:v", "copy"] if copy_video else [
                "-vf", f"scale={target_w}:{target_h}:flags=lanczos,format=yuv420p,setsar=1",
                "-r", str(int(args.fps)), "-fps_mode", "cfr", "-colorspace", "bt709", "-color_range", "tv",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", str(target_crf), "-threads", str(target_workers),
            ]
            media_tools.run_ffmpeg(["-y", "-i", str(raw_out), "-map", "0:v:0", *video_args, str(out_mp4)])
            raw_out.unlink(missing_ok=True)
    elif engine == "remotion":
        if not args.composition:
            return {"ok": False, "error": "Remotion requiere --composition <id>."}
        bun_exe = shutil.which("bun") or os.path.join(os.path.expanduser("~"), ".bun", "bin", "bun.exe")
        cmd = [
            bun_exe, str(ROOT / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"), "render",
            str(ROOT / "remotion" / "src" / "index.ts"),
            args.composition,
            str(out_mp4),
            f"--crf={target_crf}", f"--concurrency={target_workers}", "--muted",
        ]
        if args.props:
            cmd.extend(["--props", str(_confine_path(args.props))])
        env = os.environ.copy()
        env.update(dict.fromkeys(("TEMP", "TMP", "TMPDIR"), storage["temp_dir"]))
        proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=timeout, encoding="utf-8", errors="replace")
        if proc.returncode != 0 or not out_mp4.is_file():
            return {"ok": False, "chapter": cid, "engine": "remotion", "error": (proc.stderr or proc.stdout)[-700:]}
    else:
        return {"ok": False, "error": f"Motor no soportado: {engine}"}

    info = f13_render_contract.inspect_media(str(out_mp4))
    vhash = _sha256_file(out_mp4)
    state.setdefault("chapters", {})[cid] = {
        "status": "rendered",
        "engine": engine,
        "source_dir": str(src_dir),
        "source_sha256": src_hash,
        "video_mp4": str(out_mp4),
        "video_sha256": vhash,
        "duration_sec": round(float(info.get("duration_sec") or 0), 3),
        "frames": info.get("frames"),
        "width": info.get("width"),
        "height": info.get("height"),
        "fps": info.get("fps"),
        "render_options": render_options,
        "updated_at": _now_iso(),
    }
    state["updated_at"] = _now_iso()
    _write_json(state_path, state)
    _sync_compatible_dossier(ep_dir, state)
    return {
        "ok": True,
        "chapter": cid,
        "reused_checkpoint": False,
        "output_mp4": str(out_mp4),
        "video_sha256": vhash,
        "media": info,
        "disk_free_gib": _free_disk_gib(),
    }


# ---------------------------------------------------------------------------
# 6. Audio Mixing & Separated Stems
# ---------------------------------------------------------------------------

def _measure_window_volume(stem: wave.Wave_read, start_sec: float, duration_sec: float = 0.6) -> dict[str, Any]:
    """Match volumedetect's PCM16 dBFS scale and millisecond window boundaries."""
    rate = stem.getframerate()
    stem.setpos(min(stem.getnframes(), round(round(max(0.0, start_sec), 3) * rate)))
    samples = np.frombuffer(stem.readframes(round(round(duration_sec, 3) * rate)), dtype="<i2").astype(np.float64)
    peak = float(np.max(np.abs(samples))) if samples.size else 0.0
    power = int(float(np.dot(samples, samples)) / samples.size + 0.5) if samples.size else 0
    mean_db = round(10.0 * math.log10(power / 32768**2), 1) if power else -91.0
    max_db = round(20.0 * math.log10(peak / 32768), 1) if peak else -91.0
    return {"mean_volume_db": mean_db, "max_volume_db": max_db, "audible": max_db > -50.0}


def cmd_mix_audio(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    plan_path = _confine_path(args.plan)
    plan = _read_json(plan_path, None)
    if not isinstance(plan, dict):
        return {"ok": False, "error": "audio_mix_plan.json inválido."}

    _validate_allowed_keys(
        plan,
        {"schema_version", "sample_rate", "target_lufs", "true_peak_dbtp", "music_enabled", "music_tracks", "sfx_events", "target_duration_sec", "chapter_durations_sec"},
        "audio_mix_plan.json",
    )
    if not isinstance(plan.get("sfx_events", []), list):
        return {"ok": False, "error": "'sfx_events' debe ser una lista."}
    for idx, ev in enumerate(plan.get("sfx_events") or []):
        if not isinstance(ev, dict):
            return {"ok": False, "error": f"sfx_events[{idx}] debe ser objeto JSON."}
        _validate_allowed_keys(
            ev,
            {"id", "chapter", "chapter_relative", "at_sec", "asset", "gain_db", "trim_start", "trim_end", "fade_in", "fade_out", "pan", "action", "narrative_role", "pitch", "duration", "seed", "offsets_sec", "motif"},
            f"sfx_events[{idx}]",
        )
        if not str(ev.get("asset") or "").strip():
            return {"ok": False, "error": f"sfx_events[{idx}] requiere el campo 'asset'."}

    sr = int(plan.get("sample_rate", 48000))
    target_lufs = float(plan.get("target_lufs", -14.0))
    true_peak = float(plan.get("true_peak_dbtp", -2.0))
    music_enabled = bool(plan.get("music_enabled", plan.get("music_tracks")))
    music_tracks = list(plan.get("music_tracks") or []) if music_enabled else []

    state_path = ep_dir / "episode_state.json"
    state = _read_json(state_path, {}) or {}
    chapters_meta = state.get("chapters") or {}

    # Compute chapter offsets before capture from known composition durations.
    voice_info = _read_json(ep_dir / "audio" / "episode_words.json", {}) or {}
    voiced_chapters = [c["chapter_id"] for c in (voice_info.get("chapters") or [])]
    explicit_total = getattr(args, "target_duration", None)
    if explicit_total is None and plan.get("target_duration_sec") is not None:
        explicit_total = float(plan["target_duration_sec"])
    if explicit_total is None and voiced_chapters:
        for cont_key in ("main", "episode"):
            c_cont = chapters_meta.get(cont_key)
            if isinstance(c_cont, dict) and c_cont.get("duration_sec") and cont_key not in voiced_chapters:
                explicit_total = float(c_cont["duration_sec"])
                break

    chapter_offsets: dict[str, float] = {}
    chapter_target_durs: dict[str, float] = {}
    planned = plan.get("chapter_durations_sec", {})
    if not isinstance(planned, dict):
        raise ValueError("chapter_durations_sec debe ser un objeto por capítulo.")
    ch_order = voiced_chapters or list(chapters_meta or planned) or (["ch01"] if explicit_total else [])
    if not ch_order:
        return {"ok": False, "error": "Indicá una duración de composición o de capítulos para la mezcla."}
    if any(
        key not in ch_order or type(value) not in (int, float) or not 0 < value < float("inf")
        for key, value in planned.items()
    ):
        raise ValueError("chapter_durations_sec requiere capítulos conocidos y duraciones positivas.")
    cursor = 0.0
    for idx_c, cid in enumerate(ch_order):
        chapter_offsets[cid] = cursor
        c_state = chapters_meta.get(cid) or {}
        v_wav = ep_dir / "audio" / f"{cid}_voice.wav"
        v_dur = float(_wav_duration_fast(v_wav) or 0)
        target_d = float(planned.get(cid) or c_state.get("duration_sec") or v_dur)
        if target_d < v_dur:
            target_d = v_dur
        if explicit_total is not None and idx_c == len(ch_order) - 1 and float(explicit_total) > cursor + target_d:
            target_d = float(explicit_total) - cursor
        if target_d <= 0:
            raise ValueError(f"Falta la duración de composición para {cid}.")
        chapter_target_durs[cid] = round(target_d * sr) / sr
        cursor += chapter_target_durs[cid]
    total_samples = round(max(float(explicit_total or 0), cursor) * sr)
    total_dur = total_samples / sr
    if total_dur <= 0.1:
        return {"ok": False, "error": "Duración total de audio inválida."}

    out_dir = ep_dir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    voice_stem = out_dir / "voice_master.wav"
    sfx_stem = out_dir / "sfx_master.wav"
    master_wav = out_dir / "audio_master.wav"
    (ep_dir / "audio").mkdir(exist_ok=True)

    # 1) Build chapter-aligned mastered voice_master.wav (48 kHz stereo PCM)
    with tempfile.TemporaryDirectory(dir=str(ep_dir / "audio")) as tmp_s:
        tmp = Path(tmp_s)
        padded_ch: list[Path] = []
        for cid in ch_order:
            src_v = ep_dir / "audio" / f"{cid}_voice.wav"
            has_voice = src_v.is_file()
            if not has_voice and cid in voiced_chapters:
                raise FileNotFoundError(f"Falta pista vocal de capítulo: {src_v}")
            n = round(chapter_target_durs[cid] * sr)
            dst_v = tmp / f"{cid}_aligned.wav"
            source = ["-i", str(src_v)] if has_voice else ["-f", "lavfi", "-i", f"anullsrc=r={sr}:cl=stereo"]
            media_tools.run_ffmpeg([
                "-y", *source,
                "-af", f"aresample={sr},apad=whole_len={n},atrim=end_sample={n},asetpts=PTS-STARTPTS",
                "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le",
                str(dst_v),
            ])
            padded_ch.append(dst_v)
        raw_voice = padded_ch[0]
        if len(padded_ch) > 1:
            ct = tmp / "voice_concat.txt"
            ct.write_text("\n".join(f"file '{p.as_posix()}'" for p in padded_ch) + "\n", encoding="utf-8")
            raw_voice = tmp / "voice_aligned_raw.wav"
            media_tools.run_ffmpeg([
                "-y", "-f", "concat", "-safe", "0", "-i", str(ct),
                "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le",
                str(raw_voice),
            ])
        # Master voice stem cleanly to -14.5 LUFS / -2.0 dBTP (preserves dynamic headroom for SFX)
        vocal_chain = f13_vocal_mastering.build_vocal_master_filter(
            target_lufs=target_lufs - 0.5,
            true_peak_dbtp=true_peak,
            lra_lu=9.0,
            apply_deesser=True,
        )
        media_tools.run_ffmpeg([
            "-y", "-i", str(raw_voice),
            "-af", f"{vocal_chain},aresample={sr},apad=whole_len={total_samples},atrim=end_sample={total_samples}",
            "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le",
            str(voice_stem),
        ])

    # 2) Build exact-time-origin sfx_master.wav (48 kHz stereo PCM, normalize=0!)
    sfx_events = []
    for idx, event in enumerate(plan.get("sfx_events", []), 1):
        offsets = event.get("offsets_sec")
        if offsets is None:
            sfx_events.append(event)
            continue
        if not isinstance(offsets, list) or any(
            type(offset) not in (int, float) or not math.isfinite(offset) or offset < 0 for offset in offsets
        ):
            raise ValueError("offsets_sec debe ser una lista de segundos finitos no negativos.")
        start = float(event.get("at_sec", 0))
        for n, offset in enumerate(offsets, 1):
            sfx_events.append({**event, "id": f"{event.get('id') or f'sfx_{idx:02d}'}_{n:02d}",
                               "at_sec": start + offset, "seed": event.get("seed", 100 + idx)})
    rights_cat = _load_rights_catalog()
    shared_assets = rights_cat.get("shared_assets") or {}
    resolved_events = []

    if not sfx_events:
        # Pure silent stem matching exact duration
        media_tools.run_ffmpeg([
            "-y", "-f", "lavfi", "-i", f"anullsrc=r={sr}:cl=stereo",
            "-af", f"atrim=end_sample={total_samples}", "-c:a", "pcm_s16le", str(sfx_stem),
        ])
    else:
        with tempfile.TemporaryDirectory(dir=str(ep_dir / "audio")) as proc_tmp_s:
            proc_tmp = Path(proc_tmp_s)
            inputs = ["-f", "lavfi", "-t", f"{total_dur:.4f}", "-i", f"anullsrc=r={sr}:cl=stereo"]
            f_parts = [f"[0:a]aformat=sample_rates={sr}:channel_layouts=stereo[base]"]
            mix_labels = ["[base]"]
            source_indices: dict[Path, int] = {}
            source_lengths: dict[Path, float] = {}
            procedural_files: dict[tuple, Path] = {}
            for idx, ev in enumerate(sfx_events, 1):
                asset_ref = str(ev.get("asset") or "").strip()
                is_proc = asset_ref.lower().startswith("procedural:")
                if is_proc:
                    kind = asset_ref.split(":", 1)[1].strip().lower()
                    pitch = float(ev.get("pitch", 1.0))
                    duration = float(ev["duration"]) if ev.get("duration") is not None else None
                    seed = int(ev.get("seed", 100 + idx))
                    proc_key = (kind, pitch, duration, seed)
                    if proc_key not in procedural_files:
                        asset_path = proc_tmp / f"proc_{idx:03d}.wav"
                        f13_procedural_sfx.write_procedural_wav(asset_path, kind=kind, pitch=pitch, duration=duration, seed=seed)
                        procedural_files[proc_key] = asset_path
                    asset_path = procedural_files[proc_key]
                else:
                    asset_path = _resolve_audio_asset(ep_dir, asset_ref)
                ch_id = str(ev.get("chapter") or "")
                base_off = chapter_offsets.get(ch_id, 0.0) if (ch_id and ev.get("chapter_relative", True)) else 0.0
                abs_sec = round(base_off + float(ev.get("at_sec", 0.0)), 3)
                if abs_sec < 0.0 or abs_sec >= total_dur:
                    raise ValueError(f"SFX '{ev.get('id', idx)}' fuera de duración ({abs_sec}s vs {total_dur}s).")
                gain_db = float(ev.get("gain_db", -12.0))
                trim_start = max(0.0, float(ev.get("trim_start", 0.0)))
                trim_end = float(ev.get("trim_end", 0.0))
                fade_in = max(0.0, float(ev.get("fade_in", 0.01)))
                fade_out = max(0.0, float(ev.get("fade_out", 0.04)))
                pan = max(-1.0, min(1.0, float(ev.get("pan", 0.0))))

                if asset_path not in source_indices:
                    source_indices[asset_path] = len(source_indices) + 1
                    inputs.extend(["-i", str(asset_path)])
                chain = [f"aformat=sample_rates={sr}:channel_layouts=stereo"]
                if trim_end > trim_start:
                    chain.append(f"atrim=start={trim_start:.4f}:end={trim_end:.4f}")
                    eff_len = trim_end - trim_start
                else:
                    if trim_start > 0:
                        chain.append(f"atrim=start={trim_start:.4f}")
                    if asset_path not in source_lengths:
                        source_lengths[asset_path] = float(media_tools.audio_duration_seconds(str(asset_path)) or 0.5)
                    raw_len = source_lengths[asset_path]
                    eff_len = max(0.05, raw_len - trim_start)
                chain.append("asetpts=PTS-STARTPTS")
                if fade_in > 0.002:
                    chain.append(f"afade=t=in:st=0:d={min(fade_in, eff_len / 2):.4f}")
                if fade_out > 0.002 and eff_len > fade_out:
                    chain.append(f"afade=t=out:st={max(0.0, eff_len - fade_out):.4f}:d={fade_out:.4f}")
                if abs(pan) > 0.01:
                    l_gain = math.sqrt(0.5 * (1.0 - pan))
                    r_gain = math.sqrt(0.5 * (1.0 + pan))
                    chain.append(f"pan=stereo|c0={l_gain:.3f}*c0|c1={r_gain:.3f}*c1")
                chain.append(f"volume={gain_db:.2f}dB")
                delay_ms = int(round(abs_sec * 1000.0))
                if delay_ms > 0:
                    chain.append(f"adelay={delay_ms}|{delay_ms}")
                lbl = f"[s{idx}]"
                f_parts.append(f"[{source_indices[asset_path]}:a]{','.join(chain)}{lbl}")
                mix_labels.append(lbl)

                if is_proc:
                    rel_pub = asset_ref
                    r_stat = "PROCEDURAL_GENERATED_ZERO_RIGHTS"
                else:
                    rel_pub = asset_path.relative_to(PUBLIC_DIR).as_posix() if asset_path.is_relative_to(PUBLIC_DIR) else asset_ref
                    r_stat = "VERIFIED" if rel_pub in shared_assets else "UNVERIFIED_LEGACY"
                resolved_events.append({
                    "id": ev.get("id") or f"sfx_{idx:02d}",
                    "chapter": ch_id,
                    "action": ev.get("action") or "",
                    "narrative_role": ev.get("narrative_role") or "",
                    "asset": rel_pub,
                    "motif": ev.get("motif") is True,
                    "rights_status": r_stat,
                    "at_sec_global": abs_sec,
                    "eff_duration_sec": round(eff_len, 3),
                    "gain_db": gain_db,
                })

            f_parts.append(
                f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
                f"alimiter=limit=-2.0dB:level=disabled,apad=whole_len={total_samples},atrim=end_sample={total_samples}[sfxout]"
            )
            graph = proc_tmp / "sfx_graph.txt"
            graph.write_text(";\n".join(f_parts), encoding="utf-8")
            media_tools.run_ffmpeg([
                "-y", *inputs,
                "-/filter_complex", str(graph),
                "-map", "[sfxout]",
                "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le",
                str(sfx_stem),
            ])

    # 3) Mix optional music cues and master the three stems in one final pass.
    # Auto-calibrate gain_db when omitted/"auto" and always measure real post-ducking audibility!
    music_inputs, music_filters, music_rights = [], [], []
    ff_exe = media_tools.ffmpeg_executable()
    for i, track in enumerate(music_tracks, 2):
        path = _resolve_audio_asset(ep_dir, str(track.get("asset") or ""))
        start = float(track.get("at_sec", 0))
        length = min(float(track.get("duration_sec", total_dur - start)), total_dur - start)
        if not 0 <= start < total_dur or not 0 < length <= total_dur - start:
            raise ValueError(f"Cue de música fuera de duración: {path.name}")
        raw_gain = track.get("gain_db", None)
        auto_calibrated = False
        source_rms_db = None
        if raw_gain is None or str(raw_gain).strip().lower() == "auto":
            source_rms_db = f13_craft_qa.measure_audio_rms_db(path, ff_exe)
            # Bring pre-ducking music bed to ~ -18.5 dBFS so sidechain (~ -12..-15 dB) leaves it audible (~ -32..-35 dBFS)
            gain = round(max(-18.0, min(14.0, -18.5 - source_rms_db)), 1) if source_rms_db is not None else -6.0
            auto_calibrated = True
        else:
            gain = float(raw_gain)
        fade_in = min(length / 2, max(0, float(track.get("fade_in", 0))))
        fade_out = min(length / 2, max(0, float(track.get("fade_out", 0))))
        music_inputs.extend(["-stream_loop", "-1", "-i", str(path)])
        chain = (f"[{i}:a]aformat=sample_rates={sr}:channel_layouts=stereo,"
                 f"atrim=0:{length:.4f},asetpts=PTS-STARTPTS,volume={gain:.1f}dB")
        if fade_in:
            chain += f",afade=t=in:d={fade_in:.4f}"
        if fade_out:
            chain += f",afade=t=out:st={length - fade_out:.4f}:d={fade_out:.4f}"
        music_filters.append(f"{chain},adelay={round(start * sr)}S:all=1[m{i}]")
        rel = path.relative_to(PUBLIC_DIR).as_posix() if path.is_relative_to(PUBLIC_DIR) else str(track["asset"])
        music_rights.append({
            "asset": rel,
            "verified": rel in shared_assets,
            "at_sec": start,
            "duration_sec": length,
            "applied_gain_db": gain,
            "auto_calibrated": auto_calibrated,
            "source_rms_db": source_rms_db,
        })

    mix_sources, mix_count = "[0:a][1:a]", 2
    music_audibility: dict[str, Any] = {"measured": False, "reason": "music_disabled"}
    with tempfile.TemporaryDirectory(dir=str(ep_dir / "audio")) as mix_tmp_s:
        ducked_probe_wav = Path(mix_tmp_s) / "music_ducked_probe.wav"
        extra_outputs: list[str] = []
        if music_filters:
            labels = "".join(f"[m{i}]" for i in range(2, 2 + len(music_tracks)))
            music_filters.extend([
                f"{labels}amix=inputs={len(music_tracks)}:normalize=0,apad=whole_dur={total_dur:.4f}[music]",
                "[0:a]asplit[voice][key]",
                f"[music][key]sidechaincompress=threshold=0.025:ratio=4:attack=35:release=300,aresample={sr},apad=whole_len={total_samples},atrim=end_sample={total_samples},asplit[ducked][ducked_probe]",
            ])
            mix_sources, mix_count = "[voice][1:a][ducked]", 3
            extra_outputs = ["-map", "[ducked_probe]", "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le", str(ducked_probe_wav)]
        music_filters.append(
            f"{mix_sources}amix=inputs={mix_count}:duration=first:normalize=0,"
            f"loudnorm=I={target_lufs:.1f}:TP={true_peak:.1f}:LRA=9.0,"
            f"alimiter=limit={true_peak:.1f}dB:level=disabled,aresample={sr},"
            f"apad=whole_len={total_samples},atrim=end_sample={total_samples}[out]"
        )
        media_tools.run_ffmpeg([
            "-y", "-i", str(voice_stem), "-i", str(sfx_stem), *music_inputs,
            "-filter_complex", ";".join(music_filters),
            "-map", "[out]", "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le", str(master_wav),
            *extra_outputs,
        ])
        if music_filters and ducked_probe_wav.is_file():
            music_audibility = f13_craft_qa.analyze_music_audibility(voice_stem, ducked_probe_wav)

    # 4) Acoustic measurements + real per-event SFX audibility verification!
    voice_m = f13_vocal_mastering.measure_audio_loudness(voice_stem, duration_sec=total_dur)
    sfx_m = f13_vocal_mastering.measure_audio_loudness(sfx_stem, duration_sec=total_dur)
    master_m = f13_vocal_mastering.measure_audio_loudness(master_wav, duration_sec=total_dur)

    silent_sfx_ids = []
    masking_risk_ids = []
    under_audible_ids = []
    with wave.open(str(sfx_stem), "rb") as sfx_reader, wave.open(str(voice_stem), "rb") as voice_reader:
        for ev in resolved_events:
            win_start = max(0.0, ev["at_sec_global"] - 0.02)
            win_dur = max(0.35, min(1.5, float(ev.get("eff_duration_sec") or 0.6)))
            sfx_win = _measure_window_volume(sfx_reader, win_start, win_dur)
            voice_win = _measure_window_volume(voice_reader, win_start, win_dur)
            voice_active = voice_win["mean_volume_db"] > -45.0
            rms_diff = round(sfx_win["mean_volume_db"] - voice_win["mean_volume_db"], 1) if voice_active else None
            peak_diff = round(sfx_win["max_volume_db"] - voice_win["max_volume_db"], 1) if voice_active else None
            role_l = str(ev.get("narrative_role") or "").strip().lower()
            is_ambience = any(k in role_l for k in ("ambience", "ambiente", "room_tone", "room tone", "bed", "fondo"))
            masking_risk = bool(voice_active and rms_diff is not None and rms_diff > -3.0)
            under_audible_risk = bool(voice_active and not is_ambience and rms_diff is not None and rms_diff < -26.0)

            ev["measured_window"] = sfx_win
            ev["overlap_calibration"] = {
                "unit": "same_window_RMS_dBFS",
                "window_start_sec": round(win_start, 3),
                "window_dur_sec": round(win_dur, 3),
                "sfx_rms_db": sfx_win["mean_volume_db"],
                "voice_rms_db": voice_win["mean_volume_db"],
                "overlap_rms_diff_db": rms_diff,
                "sfx_peak_db": sfx_win["max_volume_db"],
                "voice_peak_db": voice_win["max_volume_db"],
                "overlap_peak_diff_db": peak_diff,
                "voice_active": voice_active,
                "masking_risk": masking_risk,
                "under_audible_risk": under_audible_risk,
            }
            if not sfx_win["audible"]:
                silent_sfx_ids.append(ev["id"])
            if masking_risk:
                masking_risk_ids.append(ev["id"])
            if under_audible_risk:
                under_audible_ids.append(ev["id"])

    music_inaudible = bool(music_enabled and music_audibility.get("inaudible_music_risk"))
    mix_report = {
        "ok": bool(master_m.get("ok") and not silent_sfx_ids),
        "sample_rate": sr,
        "duration_sec": total_dur,
        "music_enabled": music_enabled,
        "music_tracks_used": len(music_rights),
        "music_tracks": music_rights,
        "music_audible": (not music_inaudible) if music_enabled else None,
        "music_audibility": music_audibility,
        "calibration_methodology": (
            "Same-unit window RMS dBFS comparison (sfx_rms_db - voice_rms_db) during active speech overlap; "
            "window peak dBFS and full-stem integrated LUFS are reported separately and never subtracted across units."
        ),
        "stems": {
            "voice_master": {"path": str(voice_stem), "loudness": voice_m},
            "sfx_master": {"path": str(sfx_stem), "loudness": sfx_m},
            "audio_master": {"path": str(master_wav), "loudness": master_m},
        },
        "sfx_events_count": len(resolved_events),
        "sfx_diversity": f13_craft_qa.sfx_diversity(resolved_events),
        "sfx_all_audible": len(silent_sfx_ids) == 0,
        "silent_sfx_ids": silent_sfx_ids,
        "masking_risk_ids": masking_risk_ids,
        "under_audible_ids": under_audible_ids,
        "sfx_events": resolved_events,
        "chapter_offsets": chapter_offsets,
        "updated_at": _now_iso(),
    }
    _write_json(out_dir / "audio_mix_report.json", mix_report)

    state["music_enabled"] = music_enabled
    state["audio_mix"] = {
        "ok": mix_report["ok"],
        "music_enabled": music_enabled,
        "music_audible": mix_report["music_audible"],
        "inaudible_music_risk": music_inaudible,
        "voice_master": str(voice_stem),
        "sfx_master": str(sfx_stem),
        "audio_master": str(master_wav),
        "integrated_lufs": master_m.get("integrated_lufs"),
        "true_peak_dbtp": master_m.get("true_peak_dbtp"),
        "sfx_events_count": len(resolved_events),
        "sfx_all_audible": mix_report["sfx_all_audible"],
        "updated_at": _now_iso(),
    }
    state["updated_at"] = _now_iso()
    _write_json(state_path, state)
    _sync_compatible_dossier(ep_dir, state)
    return mix_report


# ---------------------------------------------------------------------------
# 7. Final Assembly, Packaging & Rights Audit
# ---------------------------------------------------------------------------

def cmd_assemble(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    state_path = ep_dir / "episode_state.json"
    state = _read_json(state_path, None)
    if not state:
        return {"ok": False, "error": "Falta episode_state.json."}

    voice_info = _read_json(ep_dir / "audio" / "episode_words.json", {}) or {}
    state_chapters = state.get("chapters") or {}
    # Support both continuous single-composition mode (main/episode) and multi-chapter mode seamlessly
    continuous_cid = next(
        (k for k in ("main", "episode") if k in state_chapters and Path(state_chapters[k].get("video_mp4") or (ep_dir / "chapters" / f"{k}_video.mp4")).is_file()),
        None,
    )
    if continuous_cid and (state.get("composition_mode") == "continuous" or len(state_chapters) == 1):
        ch_order = [continuous_cid]
    else:
        ch_order = [c["chapter_id"] for c in (voice_info.get("chapters") or [])] or list(state_chapters.keys())
    clips: list[str] = []
    boundaries: list[float] = []
    acc = 0.0
    first_w, first_h = 1920, 1080
    for cid in ch_order:
        cinfo = (state.get("chapters") or {}).get(cid) or {}
        vp = Path(cinfo["video_mp4"]) if cinfo.get("video_mp4") else (ep_dir / "chapters" / f"{cid}_video.mp4")
        if not vp.is_file():
            return {"ok": False, "error": f"Falta capítulo renderizado: {cid} ({vp})"}
        clips.append(str(vp))
        mi = f13_render_contract.inspect_media(str(vp))
        if len(clips) == 1 and mi.get("width") and mi.get("height"):
            first_w, first_h = int(mi["width"]), int(mi["height"])
        acc += float(mi.get("duration_sec") or 0.0)
        boundaries.append(round(acc, 3))

    master_audio = ep_dir / "output" / "audio_master.wav"
    if not master_audio.is_file():
        return {"ok": False, "error": "Falta output/audio_master.wav (ejecutá mix-audio antes de assemble)."}

    out_mp4 = _confine_path(args.output) if args.output else (ep_dir / "output" / "final_1080p.mp4")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    fps = int(args.fps)

    # Assemble via existing verified hyperframes_backend.assemble_hybrid_segments_with_master_audio!
    asm = hyperframes_backend.assemble_hybrid_segments_with_master_audio(
        clips,
        str(master_audio),
        str(out_mp4),
        fps=fps,
        canvas={"width": first_w, "height": first_h, "fps": fps},
    )
    if not asm.get("ok"):
        return {"ok": False, "error": asm.get("error", "Fallo en ensamblado final."), "detail": asm}

    # Decode both streams and measure EBU R128 in the same FFmpeg pass.
    final_media = asm["streams"]
    dur = float(final_media.get("duration_sec") or 0.0)
    final_lufs = f13_vocal_mastering.measure_audio_loudness(out_mp4, duration_sec=dur, verify_video=True)
    decode_ok = final_lufs.get("decode_ok", False)

    # Extract real frames for final contact sheet (including chapter join boundaries!)
    sample_ts = [0.5, round(dur * 0.15, 2), round(dur * 0.30, 2)]
    for b in boundaries[:-1]:
        sample_ts.extend([max(0.1, round(b - 0.25, 2)), round(b, 2), min(dur - 0.2, round(b + 0.25, 2))])
    sample_ts.extend([round(dur * 0.65, 2), round(dur * 0.82, 2), max(0.5, round(dur - 0.6, 2))])
    sample_ts = sorted(set(t for t in sample_ts if 0.0 <= t < dur))

    f_dir = ep_dir / "qa" / "final_frames"
    if f_dir.exists():
        shutil.rmtree(f_dir, ignore_errors=True)
    f_dir.mkdir(parents=True, exist_ok=True)
    labeled = [(f_dir / f"f_{idx:02d}_{ts:.2f}s.png", f"final @ {ts:.2f}s") for idx, ts in enumerate(sample_ts, 1)]
    for start in range(0, len(labeled), 8):
        inputs, outputs = [], []
        for i, (ts, (fp, _)) in enumerate(zip(sample_ts[start:start + 8], labeled[start:start + 8])):
            inputs.extend(["-ss", f"{ts:.3f}", "-threads", "1", "-i", str(out_mp4)])
            outputs.extend(["-map", f"{i}:v:0", "-vf", "scale=640:-2", "-threads", "1",
                            "-frames:v", "1", "-update", "1", str(fp)])
        media_tools.run_ffmpeg(["-y", *inputs, *outputs])
    labeled = [(fp, label) for fp, label in labeled if fp.is_file()]
    final_cs = _make_contact_sheet(labeled, ep_dir / "qa" / "final_contact_sheet.png", cols=3)

    rights = cmd_rights_report(argparse.Namespace(episode=str(ep_dir)))
    tech_report = {
        "ok": bool(asm.get("ok") and decode_ok and final_lufs.get("ok")),
        "episode_id": ep_dir.name,
        "output_mp4": str(out_mp4),
        "output_sha256": _sha256_file(out_mp4),
        "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
        "media": final_media,
        "decode_integrity_ok": decode_ok,
        "decode_errors": final_lufs.get("decode_errors", ""),
        "video_stream_copy": asm["stream_copy"],
        "audio_adjustment_samples": asm["audio_adjustment_samples"],
        "loudness": final_lufs,
        "chapter_boundaries_sec": boundaries[:-1],
        "final_contact_sheet": str(final_cs),
        "stems": {
            "voice_master": str(ep_dir / "output" / "voice_master.wav"),
            "sfx_master": str(ep_dir / "output" / "sfx_master.wav"),
            "audio_master": str(ep_dir / "output" / "audio_master.wav"),
        },
        "music_enabled": bool(state.get("music_enabled", False)),
        "status_separation": {
            "technically_complete": bool(asm.get("ok") and decode_ok and final_lufs.get("ok")),
            "creatively_reviewed": bool(state.get("creatively_reviewed", False)),
            "commercial_publication_ready": bool(rights.get("commercial_publication_ready", False)),
        },
        "generated_at": _now_iso(),
    }
    _write_json(ep_dir / "output" / "technical_report.json", tech_report)

    state["assembly"] = {
        "ok": tech_report["ok"],
        "output_mp4": str(out_mp4),
        "output_sha256": tech_report["output_sha256"],
        "duration_sec": dur,
        "final_contact_sheet": str(final_cs),
        "updated_at": _now_iso(),
    }
    state["updated_at"] = _now_iso()
    _write_json(state_path, state)
    _sync_compatible_dossier(ep_dir, state)
    return tech_report


def cmd_thumbnails_free(args: argparse.Namespace) -> dict[str, Any]:
    """Native Modo Libre thumbnail composer + mobile legibility sheet + technical hygiene suite (0 Flow credits)."""
    ep_dir = _confine_path(args.episode)
    spec_path = _confine_path(args.spec)
    spec = _read_json(spec_path, None)
    if not isinstance(spec, dict):
        return {"ok": False, "error": "Especificación de miniaturas inválida (JSON requerido)."}

    _validate_allowed_keys(
        spec,
        {
            "schema_version",
            "duration_label",
            "typography_mode",
            "default_candidate",
            "out_dir",
            "title",
            "episode_analysis",
            "variants",
            "concepts",
        },
        "thumbnails_spec.json",
    )
    variants = list(spec.get("variants") or spec.get("concepts") or [])
    if len(variants) < 1:
        return {"ok": False, "error": "Se requiere al menos 1 propuesta de miniatura en variants[]."}

    import thumbnail_engine_f13 as te
    import thumbnail_editorial_intelligence as tei
    import thumbnail_promise_alignment as tpa
    import thumbnail_semantic_art_director as tsad

    out_rel_dir = str(getattr(args, "out_dir", "") or spec.get("out_dir") or "miniaturas_seo").strip().replace("\\", "/").strip("/")
    out_dir = ep_dir / out_rel_dir
    raw_dir = out_dir / "_free_bases"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)

    state = _read_json(ep_dir / "episode_state.json", {}) or {}
    seo_arg = str(getattr(args, "seo", "") or "").strip()
    seo_path = _confine_path(seo_arg) if seo_arg else (ep_dir / "seo.json")
    seo_doc = _read_json(seo_path, {}) if seo_path.is_file() else {}
    ep_title = str(spec.get("title") or seo_doc.get("title") or state.get("title") or state.get("topic") or ep_dir.name)
    guion_txt = (ep_dir / "guion.txt").read_text(encoding="utf-8", errors="ignore") if (ep_dir / "guion.txt").is_file() else ""

    # Build real episode analysis + editorial brief + semantic art direction from actual script & SEO
    ep_analysis = dict(spec.get("episode_analysis") or {})
    if not ep_analysis:
        ep_analysis = {
            "tema": ep_title,
            "titulo_objetivo": ep_title,
            "title_alternatives": list(seo_doc.get("title_alternatives") or []),
            "emocion_dominante": "",
            "conflicto_central": "",
            "full_episode_tokens": sorted(te.extract_core_topic_tokens(f"{ep_title} {guion_txt}")),
            "numeric_facts": te.extract_numeric_claims(guion_txt) if guion_txt else [],
        }
    else:
        ep_analysis.setdefault("titulo_objetivo", ep_title)
        if guion_txt and not ep_analysis.get("full_episode_tokens"):
            ep_analysis["full_episode_tokens"] = sorted(te.extract_core_topic_tokens(f"{ep_title} {guion_txt}"))
        if guion_txt and not ep_analysis.get("numeric_facts"):
            ep_analysis["numeric_facts"] = te.extract_numeric_claims(guion_txt)

    editorial_brief: dict[str, Any] | None = None
    try:
        editorial_brief = tei.analyze_episode(str(ep_dir), title=ep_title, description=str(seo_doc.get("description") or ""))
    except Exception:
        editorial_brief = None

    semantic_art_dir: dict[str, Any] | None = None
    try:
        semantic_art_dir = tsad.resolve_semantic_art_direction(
            title=ep_title,
            tema=str(ep_analysis.get("tema") or ep_title),
            script_text=guion_txt,
        )
    except Exception:
        semantic_art_dir = None

    # Pre-check browser only if any variant provides html_file or html_code
    needs_browser = any(bool(v.get("html_file") or v.get("html_code")) for v in variants)
    browser = None
    pw_ctx = None
    try:
        if needs_browser:
            from playwright.sync_api import sync_playwright
            pw_ctx = sync_playwright().start()
            chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
            try:
                browser = pw_ctx.chromium.launch(channel="msedge", headless=True)
            except Exception:
                browser = pw_ctx.chromium.launch(executable_path=chrome_path if os.path.isfile(chrome_path) else None, headless=True)

        default_typo = str(getattr(args, "typography", "") or spec.get("typography_mode") or "editorial_flat").strip().lower()
        rendered_concepts: list[dict[str, Any]] = []

        for idx, raw_v in enumerate(variants, 1):
            v = te.normalize_thumbnail_concept_aliases(dict(raw_v))
            vid = str(v.get("id") or f"M{idx}")
            v["id"] = vid
            v.setdefault("origin", "f13_antigravity_free_art")
            v.setdefault("source_engine", "f13_thumbnails_free")
            v.setdefault("status", "free_mode_artwork")
            v.setdefault("titulo_complementario", ep_title)
            base_png = raw_dir / f"{vid}_base.png"

            if v.get("html_file") or v.get("html_code"):
                if v.get("html_file"):
                    html_file = _confine_path(str(v["html_file"]))
                    if not html_file.is_file():
                        return {"ok": False, "error": f"No existe html_file para {vid}: {html_file}"}
                else:
                    html_file = raw_dir / f"_{vid}_src.html"
                    html_file.write_text(str(v["html_code"]), encoding="utf-8")
                page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
                try:
                    page.goto(html_file.as_uri(), wait_until="networkidle")
                    if v.get("render_js"):
                        page.evaluate(str(v["render_js"]))
                    page.wait_for_timeout(120)
                    sel = str(v.get("selector") or "").strip()
                    if sel and page.locator(sel).count() > 0:
                        page.locator(sel).first.screenshot(path=str(base_png), type="png")
                    else:
                        page.screenshot(path=str(base_png), type="png")
                finally:
                    page.close()
            elif v.get("frame_mp4"):
                mp4_p = _confine_path(str(v["frame_mp4"]))
                if not mp4_p.is_file():
                    return {"ok": False, "error": f"No existe frame_mp4 para {vid}: {mp4_p}"}
                ts = max(0.0, float(v.get("frame_at_sec", 0.5)))
                vf = str(v.get("frame_vf") or "scale=1280:720:flags=lanczos").strip()
                media_tools.run_ffmpeg(["-y", "-ss", f"{ts:.3f}", "-i", str(mp4_p), "-frames:v", "1", "-vf", vf, str(base_png)])
            elif v.get("base_image"):
                src_img = _confine_path(str(v["base_image"]))
                if not src_img.is_file():
                    return {"ok": False, "error": f"No existe base_image para {vid}: {src_img}"}
                from PIL import Image, ImageOps
                with Image.open(src_img) as im:
                    ImageOps.fit(im.convert("RGB"), (1280, 720), method=Image.Resampling.LANCZOS).save(base_png, format="PNG")
            else:
                return {"ok": False, "error": f"La variante {vid} debe declarar html_file, html_code, frame_mp4 o base_image."}

            out_png = out_dir / f"miniatura_{vid}.png"
            compose_typo = bool(v.get("compose_typography", True)) and default_typo != "custom_only"
            if compose_typo:
                t_res = te.compose_editorial_thumbnail_png(
                    base_image_path=str(base_png),
                    concept=v,
                    output_path=str(out_png),
                    episode_analysis=ep_analysis,
                    typography_mode=str(v.get("typography_mode") or default_typo),
                )
                v["typography_res"] = t_res
            else:
                shutil.copy2(base_png, out_png)

            # Attach real editorial promise alignment (Title + Thumbnail as ONE commercial unit)
            if editorial_brief and editorial_brief.get("evidence"):
                pair_title = str(v.get("titulo_complementario") or ep_title)
                thumb_txt = "" if bool(v.get("sin_texto")) else str(v.get("texto_opcional") or "").strip()
                v["promise_alignment"] = tpa.evaluate_alignment(
                    pair_title,
                    thumb_txt,
                    editorial_brief,
                    source={"type": "manual", "concepto": v.get("concepto", ""), "accion": v.get("accion", "")},
                )
            if semantic_art_dir:
                v["semantic_art_direction"] = {
                    "universe_id": semantic_art_dir.get("universe_id"),
                    "universe_label": semantic_art_dir.get("universe_label"),
                    "selection_reason": semantic_art_dir.get("selection_reason"),
                }

            v["raw_base_file"] = str(base_png.relative_to(ep_dir)).replace("\\", "/")
            v["png_file"] = f"{out_rel_dir}/miniatura_{vid}.png"
            rendered_concepts.append(v)
    finally:
        if browser is not None:
            browser.close()
        if pw_ctx is not None:
            pw_ctx.stop()

    dur_lbl = str(getattr(args, "duration_label", "") or spec.get("duration_label") or "")
    if not dur_lbl:
        asm_dur = float((state.get("assembly") or {}).get("duration_sec") or 0.0)
        if asm_dur > 0:
            mm, ss = divmod(int(round(asm_dur)), 60)
            dur_lbl = f"{mm}:{ss:02d}"
        else:
            dur_lbl = "0:45"

    mobile_rel = te.build_mobile_legibility_sheet(
        rendered_concepts,
        str(ep_dir),
        output_rel=f"{out_rel_dir}/preview_legibilidad_movil.png",
        duration_label=dur_lbl,
        default_title=ep_title,
    )
    suite = te.evaluate_thumbnail_suite(rendered_concepts, ep_analysis, str(ep_dir))
    report = {
        "ok": bool(suite.get("ok")),
        "mode": "modo_libre",
        "out_dir": out_rel_dir,
        "episode_title": ep_title,
        "mobile_sheet": mobile_rel,
        "semantic_art_direction": {
            "universe_id": (semantic_art_dir or {}).get("universe_id"),
            "universe_label": (semantic_art_dir or {}).get("universe_label"),
            "selection_reason": (semantic_art_dir or {}).get("selection_reason"),
        } if semantic_art_dir else None,
        "editorial_evidence_blocks": len((editorial_brief or {}).get("evidence") or []),
        "suite": suite,
        "variants": rendered_concepts,
        "generated_at": _now_iso(),
    }
    report_path = out_dir / "thumbnails_report.json"
    _write_json(report_path, report)

    # Only stage into packaging/thumbnail_1280x720.png if default_candidate was EXPLICITLY requested (never auto-promote M1 blindly!)
    default_id = str(spec.get("default_candidate") or "").strip()
    if default_id:
        cand = next((x for x in rendered_concepts if x["id"] == default_id), None)
        if cand:
            pkg_dir = ep_dir / "packaging"
            pkg_dir.mkdir(parents=True, exist_ok=True)
            cand_abs = ep_dir / cand["png_file"]
            if cand_abs.is_file():
                shutil.copy2(cand_abs, pkg_dir / "thumbnail_1280x720.png")

    return {
        "ok": bool(suite.get("ok")),
        "report_json": str(report_path),
        "mobile_sheet": str(ep_dir / mobile_rel) if mobile_rel else "",
        "technical_hygiene_status": suite.get("technical_hygiene_status"),
        "min_pairwise_mad": suite.get("min_pairwise_mad"),
        "ctr_prediction": None,
        "auto_ctr_winner_allowed": False,
        "human_creative_selection_required": True,
        "suite_issues": suite.get("suite_issues"),
        "suite_advisories": suite.get("suite_advisories"),
        "variants": [
            {
                "id": v.get("id"),
                "png": str(ep_dir / v["png_file"]),
                "titulo_complementario": v.get("titulo_complementario"),
                "tesis_comercial": v.get("tesis_comercial") or v.get("enfoque"),
                "textless": sv.get("textless"),
                "hygiene_passed": sv.get("passed"),
                "blocking_issues": sv.get("issues"),
                "advisories": sv.get("creative_warnings"),
                "promise_complementary": (v.get("promise_alignment") or {}).get("complementary"),
            }
            for v, sv in zip(rendered_concepts, suite.get("variants") or [])
        ],
    }


def cmd_package(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    state = _read_json(ep_dir / "episode_state.json", {}) or {}
    pkg_dir = ep_dir / "packaging"
    pkg_dir.mkdir(parents=True, exist_ok=True)

    # Real YouTube chapters from rendered chapters or voice durations
    voice_info = _read_json(ep_dir / "audio" / "episode_words.json", {}) or {}
    state_chapters = state.get("chapters") or {}
    # Support both continuous single-composition mode (main/episode) and multi-chapter mode seamlessly
    continuous_cid = next(
        (k for k in ("main", "episode") if k in state_chapters and Path(state_chapters[k].get("video_mp4") or (ep_dir / "chapters" / f"{k}_video.mp4")).is_file()),
        None,
    )
    if continuous_cid and (state.get("composition_mode") == "continuous" or len(state_chapters) == 1):
        ch_order = [continuous_cid]
    else:
        ch_order = [c["chapter_id"] for c in (voice_info.get("chapters") or [])] or list(state_chapters.keys())
    story = _read_json(ep_dir / "storyboard.json", {}) or {}
    story_titles = {c.get("chapter_id"): c.get("title", c.get("chapter_id")) for c in (story.get("chapters") or []) if isinstance(c, dict)}
    yt_lines = []
    acc = 0.0
    for cid in ch_order:
        cinfo = (state.get("chapters") or {}).get(cid) or {}
        label = story_titles.get(cid) or cid
        yt_lines.append(f"{_fmt_yt_time(acc)} {label}")
        acc += float(cinfo.get("duration_sec") or 0.0)
    yt_chap_path = pkg_dir / "chapters_youtube.txt"
    yt_chap_path.write_text("\n".join(yt_lines) + "\n", encoding="utf-8")

    # Resolve selected thumbnail cleanly (explicit --thumbnail > --thumbnail-html > existing packaging PNG > default candidate)
    t_png = pkg_dir / "thumbnail_1280x720.png"
    thumb_out = ""
    explicit_thumb = str(getattr(args, "thumbnail", "") or "").strip()
    if explicit_thumb:
        src_t = _confine_path(explicit_thumb)
        if not src_t.is_file():
            return {"ok": False, "error": f"No existe miniatura indicada: {src_t}"}
        if src_t.resolve() != t_png.resolve():
            shutil.copy2(src_t, t_png)
        thumb_out = str(t_png)
    elif args.thumbnail_html:
        t_html = _confine_path(args.thumbnail_html)
        if not t_html.is_file():
            return {"ok": False, "error": f"No existe HTML de miniatura: {t_html}"}
        from playwright.sync_api import sync_playwright
        chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(channel="msedge", headless=True)
            except Exception:
                browser = p.chromium.launch(executable_path=chrome if os.path.isfile(chrome) else None, headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.goto(t_html.as_uri(), wait_until="networkidle")
            page.screenshot(path=str(t_png), type="png")
            browser.close()
        thumb_out = str(t_png)
    elif t_png.is_file():
        thumb_out = str(t_png)
    elif (pkg_dir / "thumbnail.png").is_file():
        shutil.copy2(pkg_dir / "thumbnail.png", t_png)
        thumb_out = str(t_png)

    # Preserve existing rich SEO (explicit --seo > packaging/seo.json > ep_dir/seo.json > fallback default)
    seo_path = pkg_dir / "seo.json"
    explicit_seo_arg = str(getattr(args, "seo", "") or "").strip()
    existing_pkg_seo = _read_json(seo_path, None)
    root_seo = _read_json(ep_dir / "seo.json", None)
    if explicit_seo_arg:
        seo_src = _confine_path(explicit_seo_arg)
        seo = _read_json(seo_src, None)
        if not isinstance(seo, dict):
            return {"ok": False, "error": f"Archivo --seo inválido: {seo_src}"}
    elif isinstance(existing_pkg_seo, dict) and existing_pkg_seo.get("title"):
        seo = dict(existing_pkg_seo)
    elif isinstance(root_seo, dict) and root_seo.get("title"):
        seo = dict(root_seo)
    else:
        seo = {
            "title": state.get("title", ep_dir.name),
            "description": f"{state.get('title', '')}\n\nCapítulos:\n" + "\n".join(yt_lines),
            "tags": ["psicologia", "habitos", "enfoque", "reinicia"],
        }

    if not thumb_out and seo.get("default_thumbnail_candidate"):
        cand_rel = ep_dir / str(seo["default_thumbnail_candidate"])
        if cand_rel.is_file():
            shutil.copy2(cand_rel, t_png)
            thumb_out = str(t_png)

    if thumb_out and not seo.get("thumbnail_png"):
        seo["thumbnail_png"] = str(Path(thumb_out).relative_to(ep_dir)).replace("\\", "/")
    seo["auto_publish"] = False
    seo["human_approval_required"] = True
    _write_json(seo_path, seo)

    return {
        "ok": True,
        "seo_json": str(seo_path),
        "chapters_youtube_txt": str(yt_chap_path),
        "subtitles_srt": str(pkg_dir / "subtitles.srt") if (pkg_dir / "subtitles.srt").is_file() else "",
        "thumbnail_png": thumb_out,
        "auto_publish": False,
    }


def cmd_rights_report(args: argparse.Namespace) -> dict[str, Any]:
    ep_dir = _confine_path(args.episode)
    voice_r = _read_json(ep_dir / "audio" / "voice_rights_report.json", {}) or {}
    mix_r = _read_json(ep_dir / "output" / "audio_mix_report.json", {}) or {}
    rights_cat = _load_rights_catalog()
    shared_assets = rights_cat.get("shared_assets") or {}

    blockers: list[str] = []
    voice_cleared = bool(voice_r.get("commercial_cleared", False))
    if not voice_cleared:
        blockers.append(f"Voz ({voice_r.get('provider', 'desconocido')}): {voice_r.get('commercial_status', 'NO_VERIFICADO')}")

    sfx_checked = []
    for ev in mix_r.get("sfx_events") or []:
        asset = str(ev.get("asset", ""))
        is_proc = asset.lower().startswith("procedural:") or ev.get("rights_status") == "PROCEDURAL_GENERATED_ZERO_RIGHTS"
        ok = bool(is_proc or asset in shared_assets)
        sfx_checked.append({"id": ev.get("id"), "asset": asset, "verified": ok})
        if not ok:
            blockers.append(f"SFX sin licencia comercial verificada: {asset}")

    music_enabled = bool(mix_r.get("music_enabled", False))
    music_checked = []
    if music_enabled:
        for track in mix_r.get("music_tracks") or []:
            asset = str(track.get("asset") or "")
            verified = bool(asset in shared_assets)
            music_checked.append({"asset": asset, "verified": verified})
            if not verified:
                blockers.append(f"Música sin licencia comercial verificada: {asset}")
        if not music_checked:
            blockers.append("El informe de mezcla no identifica las pistas musicales usadas.")
    report = {
        "ok": True,
        "episode_id": ep_dir.name,
        "voice": voice_r,
        "music_enabled": music_enabled,
        "music": music_checked,
        "sfx_count": len(sfx_checked),
        "sfx_all_verified": all(x["verified"] for x in sfx_checked),
        "sfx": sfx_checked,
        "fonts_policy": "Local @fontsource OFL-1.1 / system fallback (zero external CDN)",
        "commercial_publication_ready": len(blockers) == 0,
        "commercial_blockers": blockers,
        "generated_at": _now_iso(),
    }
    _write_json(ep_dir / "output" / "rights_report.json", report)
    return report


def _hardlink_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _export_chapter_subtitles_js(
    ep_dir: Path,
    cid: str,
    out_js: Path,
    max_chars: int = 38,
    max_words: int = 6,
    use_episode_words: bool = False,
) -> tuple[int, float]:
    """Convert audio/<cid>_words.json (or full episode_words.json in continuous mode) into window.__SUBS JS."""
    wpath = ep_dir / "audio" / f"{cid}_words.json"
    from_episode = False
    if use_episode_words or (not wpath.is_file() and cid in {"main", "episode"}):
        ep_wpath = ep_dir / "audio" / "episode_words.json"
        if ep_wpath.is_file():
            wpath = ep_wpath
            from_episode = True
    if not wpath.is_file():
        out_js.parent.mkdir(parents=True, exist_ok=True)
        out_js.write_text(f'window.__SUBS = {{"chapter": "{cid}", "duration": 0, "cues": []}};\n', encoding="utf-8")
        return 0, 0.0
    wdata = _read_json(wpath, {}) or {}
    raw_words = list(wdata.get("words") or [])
    words: list[dict[str, Any]] = []
    for w in raw_words:
        if from_episode and "episode_start_sec" in w:
            words.append({
                "text": w.get("text", ""),
                "start_sec": float(w["episode_start_sec"]),
                "end_sec": float(w["episode_end_sec"]),
            })
        else:
            words.append(w)
    cues: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []
    buf_len = 0
    for w in words:
        txt = str(w.get("text") or "").strip()
        if not txt:
            continue
        gap = (float(w["start_sec"]) - float(buf[-1]["end_sec"])) if buf else 0.0
        add = len(txt) + (1 if buf else 0)
        if buf and (buf_len + add > max_chars or len(buf) >= max_words or gap > 0.55):
            cues.append({
                "start": round(float(buf[0]["start_sec"]), 3),
                "end": round(float(buf[-1]["end_sec"]), 3),
                "words": [{"t": x["text"], "s": round(float(x["start_sec"]), 3), "e": round(float(x["end_sec"]), 3)} for x in buf],
            })
            buf, buf_len = [], 0
        buf.append(w)
        buf_len += len(txt) + (1 if len(buf) > 1 else 0)
        if txt.endswith((".", "?", "!", ":", ";")) and len(buf) >= 2:
            cues.append({
                "start": round(float(buf[0]["start_sec"]), 3),
                "end": round(float(buf[-1]["end_sec"]), 3),
                "words": [{"t": x["text"], "s": round(float(x["start_sec"]), 3), "e": round(float(x["end_sec"]), 3)} for x in buf],
            })
            buf, buf_len = [], 0
    if buf:
        cues.append({
            "start": round(float(buf[0]["start_sec"]), 3),
            "end": round(float(buf[-1]["end_sec"]), 3),
            "words": [{"t": x["text"], "s": round(float(x["start_sec"]), 3), "e": round(float(x["end_sec"]), 3)} for x in buf],
        })
    dur = float(
        wdata.get("total_duration_sec" if from_episode else "duration_sec")
        or wdata.get("duration_sec")
        or (words[-1]["end_sec"] if words else 0.0)
    )
    payload = {"chapter": cid, "duration": round(dur, 3), "cues": cues}
    out_js.parent.mkdir(parents=True, exist_ok=True)
    out_js.write_text("window.__SUBS = " + json.dumps(payload, ensure_ascii=False) + ";\n", encoding="utf-8")
    return len(cues), round(dur, 3)


def _discover_episode_flow_assets(ep_dir: Path) -> tuple[dict[str, list[Path]], list[Path]]:
    """Discover Flow assets from both flow_queue.json and direct Browser downloads inside flow_assets/."""
    fq = _read_json(ep_dir / "flow_assets" / "flow_queue.json", {}) or {}
    flow_by_ch: dict[str, list[Path]] = {}
    all_assets: list[Path] = []
    seen: set[Path] = set()
    for item in (fq.get("items") or []):
        dl = str(item.get("downloaded_file") or "").strip()
        ch_tag = str(item.get("chapter") or "").strip()
        if dl and Path(dl).is_file():
            p = Path(dl).resolve()
            flow_by_ch.setdefault(ch_tag or "_shared", []).append(p)
            if p not in seen:
                seen.add(p)
                all_assets.append(p)
    fdir = ep_dir / "flow_assets"
    if fdir.is_dir():
        for p in sorted(fdir.iterdir()):
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".webm"}:
                rp = p.resolve()
                if rp not in seen:
                    seen.add(rp)
                    all_assets.append(rp)
                    flow_by_ch.setdefault("_shared", []).append(rp)
    return flow_by_ch, all_assets


def cmd_scaffold_chapter(args: argparse.Namespace) -> dict[str, Any]:
    """Scaffold chapter(s) or a continuous modular composition with F13 kit, local libs, plan context & subtitles."""
    ep_dir = _confine_path(args.episode)
    kit_dir = ROOT / "assets" / "f13_kit"
    if not (kit_dir / "f13_cinema.js").is_file() or not (kit_dir / "f13_base.css").is_file():
        return {"ok": False, "error": f"Kit reutilizable F13 incompleto en {kit_dir}."}

    continuous = bool(getattr(args, "continuous", False))
    comp_name = str(getattr(args, "name", "") or "main").strip()
    if continuous:
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", comp_name):
            return {"ok": False, "error": f"Nombre de composición continuo inválido: {comp_name!r}"}
        chapters = [comp_name]
    else:
        chapters = []
        if getattr(args, "all", False):
            ep_words = _read_json(ep_dir / "audio" / "episode_words.json", {}) or {}
            for c in (ep_words.get("chapters") or []):
                cid = str(c.get("chapter_id") or "").strip()
                if cid and cid not in chapters:
                    chapters.append(cid)
            if not chapters:
                vs = _read_json(ep_dir / "voice_script.json", {}) or {}
                for c in (vs.get("chapters") or []):
                    cid = str(c.get("id") or c.get("chapter_id") or "").strip()
                    if cid and cid not in chapters:
                        chapters.append(cid)
        else:
            raw_chs = str(getattr(args, "chapters", "") or getattr(args, "chapter", "") or "").strip()
            chapters = [c.strip() for c in raw_chs.split(",") if c.strip()]
        if not chapters:
            return {"ok": False, "error": "Especificá --chapters ch01,ch02, --all o --continuous (o usá scaffold-composition)."}

    include_craft = not bool(getattr(args, "no_craft", False))
    motion_files: list[Path] = []
    if include_craft or getattr(args, "motion_kit", False):
        if (kit_dir / "f13_motion.js").is_file():
            motion_files.append(kit_dir / "f13_motion.js")
    if include_craft and (kit_dir / "f13_craft.js").is_file():
        motion_files.append(kit_dir / "f13_craft.js")
    for name in dict.fromkeys(getattr(args, "gsap_plugin", []) or []):
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]+", name):
            raise ValueError(f"Nombre de plugin GSAP inválido: {name}")
        plugin = ROOT / "node_modules" / "gsap" / "dist" / f"{name}.min.js"
        if not plugin.is_file():
            raise ValueError(f"Plugin GSAP no instalado: {name}")
        motion_files.append(plugin)

    extra_libs = f13_craft_qa.resolve_local_lib_files(ROOT, list(getattr(args, "lib", []) or []))
    motion_scripts = "".join(f'  <script src="./assets/{path.name}"></script>\n' for path in motion_files)
    lib_scripts = "".join(
        f'  <script src="./assets/libs/{src.name}"></script>\n'
        for src, add_tag in extra_libs
        if add_tag
    )

    nm = ROOT / "node_modules" / "@fontsource"
    font_files = [
        nm / "space-grotesk" / "files" / "space-grotesk-latin-500-normal.woff2",
        nm / "space-grotesk" / "files" / "space-grotesk-latin-700-normal.woff2",
        nm / "inter" / "files" / "inter-latin-400-normal.woff2",
        nm / "inter" / "files" / "inter-latin-600-normal.woff2",
        nm / "inter" / "files" / "inter-latin-700-normal.woff2",
        nm / "inter" / "files" / "inter-latin-800-normal.woff2",
        nm / "jetbrains-mono" / "files" / "jetbrains-mono-latin-500-normal.woff2",
        nm / "jetbrains-mono" / "files" / "jetbrains-mono-latin-700-normal.woff2",
        nm / "playfair-display" / "files" / "playfair-display-latin-700-normal.woff2",
        nm / "playfair-display" / "files" / "playfair-display-latin-700-italic.woff2",
    ]

    flow_by_ch, all_flow_assets = _discover_episode_flow_assets(ep_dir)
    plan_validation = f13_craft_qa.validate_episode_plan(ep_dir)
    story_data = _read_json(ep_dir / "storyboard.json", {}) or {}
    _, planned_scenes = f13_craft_qa.extract_storyboard_scenes(story_data)

    results: list[dict[str, Any]] = []
    tail_pad = float(getattr(args, "tail_pad", 0.5) or 0.5)
    for idx, cid in enumerate(chapters):
        ch_dir = ep_dir / "compositions" / cid
        assets_dir = ch_dir / "assets"
        fonts_dir = assets_dir / "fonts"
        fonts_dir.mkdir(parents=True, exist_ok=True)

        fonts_linked = 0
        for ff in font_files:
            if ff.is_file():
                _hardlink_or_copy(ff, fonts_dir / ff.name)
                fonts_linked += 1
        _ensure_local_gsap(ch_dir)
        if (ch_dir / "gsap.min.js").is_file():
            _hardlink_or_copy(ch_dir / "gsap.min.js", assets_dir / "gsap.min.js")
        _hardlink_or_copy(kit_dir / "f13_base.css", assets_dir / "f13_base.css")
        _hardlink_or_copy(kit_dir / "f13_cinema.js", assets_dir / "f13_cinema.js")
        for source in motion_files:
            _hardlink_or_copy(source, assets_dir / source.name)

        linked_libs: list[str] = []
        for lib_src, _ in extra_libs:
            dst_lib = assets_dir / "libs" / lib_src.name
            _hardlink_or_copy(lib_src, dst_lib)
            linked_libs.append(f"assets/libs/{lib_src.name}")

        linked_flow: list[str] = []
        cand_flow = all_flow_assets if continuous else (flow_by_ch.get(cid, []) + flow_by_ch.get("_shared", []))
        seen_flow_names: set[str] = set()
        for src_img in cand_flow:
            if src_img.name in seen_flow_names:
                continue
            seen_flow_names.add(src_img.name)
            dst_img = assets_dir / "flow" / src_img.name
            _hardlink_or_copy(src_img, dst_img)
            linked_flow.append(f"assets/flow/{src_img.name}")

        plan_ctx = f13_craft_qa.export_plan_context_js(ep_dir, assets_dir / "plan_context.js", chapter=None if continuous else cid)
        cue_count, voice_dur = _export_chapter_subtitles_js(
            ep_dir, cid, assets_dir / "subtitles_data.js", use_episode_words=continuous,
        )
        is_last = continuous or ((idx == len(chapters) - 1) and len(chapters) > 1)
        extra_tail = max(tail_pad, 1.0 if continuous else (3.5 if is_last else tail_pad))
        target_dur = round(max(10.0, voice_dur + extra_tail), 2) if voice_dur > 0 else 60.0

        # In continuous mode, scaffold modular scenes/*.js so long compositions stay clean & maintainable
        scene_scripts = ""
        scene_files_created: list[str] = []
        if continuous:
            scenes_dir = ch_dir / "scenes"
            scenes_dir.mkdir(parents=True, exist_ok=True)
            seed_scenes = planned_scenes if planned_scenes else [
                {"id": "s01_apertura", "start_sec": 0.0, "end_sec": round(target_dur, 2), "action": "Apertura in media res"}
            ]
            for s_idx, sc in enumerate(seed_scenes, 1):
                raw_sid = str(sc.get("id") or sc.get("scene_id") or f"s{s_idx:02d}")
                safe_sid = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw_sid).strip("_") or f"s{s_idx:02d}"
                s_start = float(sc.get("start_sec") if isinstance(sc.get("start_sec"), (int, float)) else 0.0)
                s_end = float(sc.get("end_sec") if isinstance(sc.get("end_sec"), (int, float)) else target_dur)
                s_act = str(sc.get("action") or sc.get("visible_action") or sc.get("summary") or "").replace('"', '\\"')
                s_file = scenes_dir / f"{safe_sid}.js"
                if args.force or not s_file.is_file():
                    s_file.write_text(
                        f'(function () {{\n  "use strict";\n'
                        f'  window.__F13_SCENES = window.__F13_SCENES || [];\n'
                        f'  window.__F13_SCENES.push({{\n'
                        f'    id: "{safe_sid}",\n'
                        f'    start: {s_start:.2f},\n'
                        f'    end: {s_end:.2f},\n'
                        f'    action: "{s_act}",\n'
                        f'    render: function (ctx, t, localT, p, shared) {{\n'
                        f'      const F = shared.F;\n'
                        f'      F.drawBackdropStage(ctx, {{ style: "warm_room", parallax: (p - 0.5) * 0.6 }});\n'
                        f'      // Implementar acción visible, capas, actuación o 3D para {safe_sid}\n'
                        f'    }},\n'
                        f'  }});\n'
                        f'}})();\n',
                        encoding="utf-8",
                    )
                scene_files_created.append(f"scenes/{safe_sid}.js")
                scene_scripts += f'  <script src="./scenes/{safe_sid}.js"></script>\n'

        idx_html = ch_dir / "index.html"
        if args.force or not idx_html.is_file():
            idx_html.write_text(
                f'<!DOCTYPE html>\n<html lang="es">\n<head>\n'
                f'  <meta charset="UTF-8" />\n  <title>{cid}</title>\n'
                f'  <link rel="stylesheet" href="./assets/f13_base.css" />\n</head>\n'
                f'<body>\n'
                f'  <div id="stage" data-composition-id="main" data-duration="{target_dur:.2f}" data-width="1920" data-height="1080" data-fps="30">\n'
                f'    <div id="media-layer"></div>\n'
                f'    <canvas id="scene-canvas" width="1920" height="1080"></canvas>\n'
                f'    <div id="overlay-layer"></div>\n'
                f'    <div id="sub-layer" aria-hidden="true"><div id="sub-box"></div></div>\n'
                f'  </div>\n'
                f'  <script src="./assets/gsap.min.js"></script>\n'
                f'  <script src="./assets/subtitles_data.js"></script>\n'
                f'  <script src="./assets/plan_context.js"></script>\n'
                f'  <script src="./assets/f13_cinema.js"></script>\n'
                f'{motion_scripts}'
                f'{lib_scripts}'
                f'{scene_scripts}'
                f'  <script src="./film.js"></script>\n</body>\n</html>\n',
                encoding="utf-8",
            )

        film_js = ch_dir / "film.js"
        if args.force or not film_js.is_file():
            flow_map_lines = ",\n".join(f'    "{Path(p).stem}": "./{p}"' for p in linked_flow)
            if continuous:
                film_js.write_text(
                    f'(function () {{\n  "use strict";\n\n'
                    f'  const DUR = {target_dur:.2f};\n'
                    f'  const C = window.F13Cinema;\n'
                    f'  const F = window.F13Craft;\n'
                    f'  const PLAN = window.__F13_PLAN || {{ palette: {{}}, scenes: [] }};\n'
                    f'  const SCENES = (window.__F13_SCENES || []).slice().sort((a, b) => a.start - b.start);\n'
                    f'  const canvas = document.getElementById("scene-canvas");\n'
                    f'  const ctx = canvas.getContext("2d", {{ alpha: false }});\n'
                    f'  const updateSubs = C.initSubtitles({{ daylight: false }});\n'
                    f'  const IMGS = C.loadImageMap({{\n{flow_map_lines}\n  }});\n'
                    f'  const shared = {{ C, F, M: window.F13Motion, PLAN, IMGS, DUR }};\n\n'
                    f'  function renderAtTime(t) {{\n'
                    f'    const active = F.resolveScene(t, SCENES);\n'
                    f'    if (active && typeof active.scene.render === "function") {{\n'
                    f'      active.scene.render(ctx, t, active.localT, active.progress, shared);\n'
                    f'    }} else {{\n'
                    f'      F.drawBackdropStage(ctx, {{ style: "dark_studio" }});\n'
                    f'    }}\n'
                    f'    C.drawFilmGrain(ctx, 0.10);\n'
                    f'    C.drawVignette(ctx, 0.34);\n'
                    f'    updateSubs(t);\n'
                    f'  }}\n\n'
                    f'  C.mountMasterTimeline({{ durationSec: DUR, renderFrame: renderAtTime }});\n'
                    f'}})();\n',
                    encoding="utf-8",
                )
            else:
                film_js.write_text(
                    f'(function () {{\n  "use strict";\n\n'
                    f'  const DUR = {target_dur:.2f};\n'
                    f'  const C = window.F13Cinema;\n'
                    f'  const F = window.F13Craft;\n'
                    f'  const PLAN = window.__F13_PLAN || {{ palette: {{}}, scenes: [] }};\n'
                    f'  const canvas = document.getElementById("scene-canvas");\n'
                    f'  const ctx = canvas.getContext("2d", {{ alpha: false }});\n'
                    f'  const updateSubs = C.initSubtitles({{ daylight: false }});\n'
                    f'  const IMGS = C.loadImageMap({{\n{flow_map_lines}\n  }});\n\n'
                    f'  function renderAtTime(t) {{\n'
                    f'    F.drawBackdropStage(ctx, {{ style: "dark_studio", parallax: Math.sin(t * 0.25) * 0.3 }});\n'
                    f'    // Program scenes with F13Craft (characters, layers, 2.5D) + F13Cinema + local libs\n'
                    f'    C.drawFilmGrain(ctx, 0.12);\n'
                    f'    C.drawVignette(ctx, 0.36);\n'
                    f'    updateSubs(t);\n'
                    f'  }}\n\n'
                    f'  C.mountMasterTimeline({{ durationSec: DUR, renderFrame: renderAtTime }});\n'
                    f'}})();\n',
                    encoding="utf-8",
                )

        results.append({
            "chapter": cid,
            "mode": "continuous" if continuous else "chapter",
            "dir": str(ch_dir),
            "voice_duration_sec": voice_dur,
            "target_duration_sec": target_dur,
            "subtitle_cues": cue_count,
            "fonts_linked": fonts_linked,
            "libs_linked": linked_libs,
            "flow_assets_linked": linked_flow,
            "scene_modules": scene_files_created,
            "plan_context": plan_ctx,
        })

    if continuous:
        st_path = ep_dir / "episode_state.json"
        st = _read_json(st_path, None)
        if isinstance(st, dict):
            st["composition_mode"] = "continuous"
            st["updated_at"] = _now_iso()
            _write_json(st_path, st)

    return {
        "ok": True,
        "episode": ep_dir.name,
        "composition_mode": "continuous" if continuous else "chapters",
        "kit": str(kit_dir),
        "plan_validation": {
            "ok": plan_validation["ok"],
            "blocking_issues": plan_validation["blocking_issues"],
            "warnings": plan_validation["warnings"],
        },
        "chapters": results,
    }


def cmd_scaffold_composition(args: argparse.Namespace) -> dict[str, Any]:
    """Alias for continuous modular composition scaffolding (compositions/main + scenes/*.js)."""
    args.continuous = True
    return cmd_scaffold_chapter(args)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="f13_tool.py", description="REINICIA Studio — Fábrica 13 Agentic Toolkit CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init-episode")
    s.add_argument("--slug", default="")
    s.add_argument("--title", required=True)
    s.add_argument("--duration-min", type=float, default=10.0)
    s.add_argument("--mode", default="auto", choices=["auto", "continuous", "chapters"])
    s.add_argument("--dir", default="")
    s.set_defaults(func=cmd_init_episode)

    s = sub.add_parser("episode-status")
    s.add_argument("--episode", required=True)
    s.set_defaults(func=cmd_episode_status)

    s = sub.add_parser("list-episodes")
    s.set_defaults(func=cmd_list_episodes)

    s = sub.add_parser("checkpoint")
    s.add_argument("--episode", required=True)
    s.add_argument("--chapter", required=True)
    s.add_argument("--status", required=True, choices=["pending", "draft", "qa_passed", "rendered", "approved", "failed"])
    s.add_argument("--engine", default="")
    s.add_argument("--source", default="")
    s.add_argument("--video", default="")
    s.add_argument("--notes", default="")
    s.set_defaults(func=cmd_checkpoint)

    s = sub.add_parser("resume")
    s.add_argument("--episode", required=True)
    s.set_defaults(func=cmd_resume)

    s = sub.add_parser("episode-inputs", help="Inventariar originales del episodio o referencias audiovisuales")
    s.add_argument("--episode", default="")
    s.add_argument("--query", default="")
    s.add_argument("--probe", action="store_true", help="Leer metadatos de los originales filtrados")
    s.set_defaults(func=cmd_episode_inputs)

    s = sub.add_parser("import-editorial", help="Archivar un insumo editorial externo sin cambiar su contenido")
    s.add_argument("--episode", required=True)
    s.add_argument("--source", required=True)
    s.add_argument("--kind", required=True, choices=["guion", "investigacion", "plan", "direccion", "paquete"])
    s.add_argument("--approved", action="store_true")
    s.set_defaults(func=cmd_import_editorial)

    s = sub.add_parser("resource-prompts", help="Preparar prompts y buscar posibles tomas por identificador")
    s.add_argument("--episode", required=True)
    s.set_defaults(func=cmd_resource_prompts)

    s = sub.add_parser("research")
    s.add_argument("--topic", required=True)
    s.add_argument("--mode", default="local", choices=["local", "radar"])
    s.add_argument("--limit", type=int, default=8)
    s.set_defaults(func=cmd_research)

    s = sub.add_parser("catalog")
    s.add_argument(
        "--kind",
        required=True,
        choices=["sfx", "music", "components", "references", "styles", "demos", "registry", "libs", "resources"],
    )
    s.add_argument("--query", default="")
    s.add_argument("--verified-only", action="store_true")
    s.add_argument("--runnable-only", action="store_true")
    s.add_argument("--limit", type=int, default=40)
    s.set_defaults(func=cmd_catalog)

    s = sub.add_parser("validate-plan", help="Validar que art_bible.json y storyboard.json tengan decisiones reales")
    s.add_argument("--episode", required=True)
    s.set_defaults(func=cmd_validate_plan)

    s = sub.add_parser("plan-brief", help="Compilar paquete de contexto visual, narrativo y técnico para subagentes")
    s.add_argument("--episode", required=True)
    s.add_argument("--chapter", default="")
    s.add_argument("--scenes", default="")
    s.add_argument("--no-md", action="store_true")
    s.set_defaults(func=cmd_plan_brief)

    s = sub.add_parser("flow-status")
    s.set_defaults(func=cmd_flow_status)

    s = sub.add_parser("flow-start")
    s.add_argument("--wait-extension", type=float, default=4.0)
    s.set_defaults(func=cmd_flow_start)

    s = sub.add_parser("flow-stop")
    s.set_defaults(func=cmd_flow_stop)

    s = sub.add_parser("flow-probe")
    s.add_argument("--open-panel", action="store_true")
    s.add_argument("--timeout", type=float, default=8.0)
    s.add_argument("--auto-start", action="store_true")
    s.set_defaults(func=cmd_flow_probe)

    s = sub.add_parser("flow-queue")
    s.add_argument("--episode", required=True)
    s.add_argument("--requests", required=True)
    s.add_argument("--max-batch", type=int, default=23)
    s.add_argument("--no-reuse", action="store_true")
    s.add_argument("--auto-start", action="store_true")
    s.add_argument("--all-batches", action="store_true")
    s.add_argument("--submit", action="store_true")
    s.set_defaults(func=cmd_flow_queue)

    s = sub.add_parser("flow-results")
    s.add_argument("--episode", required=True)
    s.add_argument("--recover", action="store_true")
    s.set_defaults(func=cmd_flow_results)

    s = sub.add_parser("voice-providers")
    s.set_defaults(func=cmd_voice_providers)

    s = sub.add_parser("voice")
    s.add_argument("--episode", required=True)
    s.add_argument("--script", required=True)
    s.add_argument("--chapter", default="ch01", help="Capítulo para guiones TXT separados por párrafos.")
    s.add_argument("--provider", default="")
    s.add_argument("--voice", default="")
    s.add_argument("--model", default="")
    s.add_argument("--aligner", default="", choices=["", "auto", "faster-whisper", "speech-intervals"])
    s.add_argument("--whisper-model", default="", choices=["", "tiny", "base", "small"])
    s.add_argument("--global-speed", type=float, default=None)
    s.add_argument("--no-multipart", action="store_true", help="Desactiva la síntesis multiparte de Gemini TTS (envía un fragmento por solicitud).")
    s.set_defaults(func=cmd_voice)

    s = sub.add_parser("align-audio")
    s.add_argument("--audio", required=True)
    s.add_argument("--text", default="")
    s.add_argument("--text-file", default="")
    s.add_argument("--language", default="es")
    s.add_argument("--aligner", default="auto", choices=["auto", "faster-whisper", "speech-intervals"])
    s.add_argument("--model", default="base", choices=["tiny", "base", "small"])
    s.add_argument("--max-chars", type=int, default=40)
    s.add_argument("--max-words", type=int, default=6)
    s.add_argument("--out", default="")
    s.add_argument("--srt-out", default="")
    s.set_defaults(func=cmd_align_audio)

    s = sub.add_parser("synth-sfx")
    s.add_argument("--kind", required=True, choices=list(f13_procedural_sfx.SUPPORTED_KINDS))
    s.add_argument("--out", required=True)
    s.add_argument("--pitch", type=float, default=1.0)
    s.add_argument("--duration", type=float, default=None)
    s.add_argument("--seed", type=int, default=7)
    s.set_defaults(func=cmd_synth_sfx)

    s = sub.add_parser("scaffold-chapter")
    s.add_argument("--episode", required=True)
    s.add_argument("--motion-kit", action="store_true")
    s.add_argument("--no-craft", action="store_true")
    s.add_argument("--gsap-plugin", action="append", default=[])
    s.add_argument("--lib", action="append", default=[], help="Librería local a enlazar (three, matter, rough, d3, p5, lemo-core)")
    s.add_argument("--continuous", action="store_true", help="Crear una composición continua modular en compositions/main/")
    s.add_argument("--name", default="main", help="Nombre de la composición continua (default: main)")
    s.add_argument("--chapter", default="")
    s.add_argument("--chapters", default="")
    s.add_argument("--all", action="store_true")
    s.add_argument("--tail-pad", type=float, default=0.5)
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_scaffold_chapter)

    s = sub.add_parser("scaffold-composition", help="Crear composición continua modular en compositions/main/ con scenes/*.js")
    s.add_argument("--episode", required=True)
    s.add_argument("--name", default="main")
    s.add_argument("--no-craft", action="store_true")
    s.add_argument("--gsap-plugin", action="append", default=[])
    s.add_argument("--lib", action="append", default=[])
    s.add_argument("--tail-pad", type=float, default=0.5)
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_scaffold_composition)

    s = sub.add_parser("check-chapter")
    s.add_argument("--episode", required=True)
    s.add_argument("--chapter", required=True)
    s.add_argument("--engine", required=True, choices=["hyperframes", "remotion"])
    s.add_argument("--source", required=True)
    s.add_argument("--at", default="")
    s.add_argument("--burst", default="", help="Ráfaga densa start:end:step en segundos (ej. 0:15:1.5)")
    s.add_argument("--transitions", default="")
    s.add_argument("--check-plan", action="store_true")
    s.set_defaults(func=cmd_check_chapter)

    s = sub.add_parser("qa-check", help="QA funcional ligero: plan, storyboard vs código, inmovilidad, continuidad y audibilidad musical")
    s.add_argument("--episode", required=True)
    s.add_argument("--video", default="")
    s.add_argument("--source", default="")
    s.add_argument("--sample-fps", type=float, default=2.0)
    s.add_argument("--still-min-sec", type=float, default=3.5)
    s.add_argument("--preview-mp4", action="store_true", help="Generar también qa/preview_480p.mp4 ligero")
    s.set_defaults(func=cmd_qa_check)

    s = sub.add_parser("render-chapter")
    s.add_argument("--episode", required=True)
    s.add_argument("--chapter", required=True)
    s.add_argument("--engine", required=True, choices=["hyperframes", "remotion"])
    s.add_argument("--source", required=True)
    s.add_argument("--composition", default="")
    s.add_argument("--props", default="")
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--width", type=int, default=1920)
    s.add_argument("--height", type=int, default=1080)
    s.add_argument("--quality", default="standard")
    s.add_argument("--crf", type=int, default=22)
    s.add_argument("--workers", type=int, default=2)
    s.add_argument("--browser-gpu", choices=["auto", "hardware", "software"], default="auto")
    s.add_argument("--duration", type=float)
    s.add_argument("--timeout", type=int)
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_render_chapter)

    s = sub.add_parser("render-preflight")
    s.add_argument("--duration", required=True, type=float)
    s.add_argument("--output-dir", default=".")
    s.add_argument("--engine", choices=["hyperframes", "remotion"], default="hyperframes")
    s.add_argument("--width", type=int, default=1920)
    s.add_argument("--height", type=int, default=1080)
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--workers", type=int, choices=[1, 2, 3, 4], default=2)
    s.set_defaults(func=cmd_render_preflight)

    s = sub.add_parser("mix-audio")
    s.add_argument("--episode", required=True)
    s.add_argument("--plan", required=True)
    s.add_argument("--target-duration", type=float, default=None)
    s.set_defaults(func=cmd_mix_audio)

    s = sub.add_parser("assemble")
    s.add_argument("--episode", required=True)
    s.add_argument("--output", default="")
    s.add_argument("--fps", type=int, default=30)
    s.set_defaults(func=cmd_assemble)

    s = sub.add_parser("thumbnails-free")
    s.add_argument("--episode", required=True)
    s.add_argument("--spec", required=True)
    s.add_argument("--duration-label", default="")
    s.add_argument("--out-dir", default="")
    s.add_argument("--seo", default="")
    s.add_argument("--typography", default="editorial_flat", choices=["editorial_flat", "cinematic", "legacy", "custom_only"])
    s.set_defaults(func=cmd_thumbnails_free)

    s = sub.add_parser("package")
    s.add_argument("--episode", required=True)
    s.add_argument("--thumbnail", default="")
    s.add_argument("--thumbnail-html", default="")
    s.add_argument("--seo", default="")
    s.set_defaults(func=cmd_package)

    s = sub.add_parser("rights-report")
    s.add_argument("--episode", required=True)
    s.set_defaults(func=cmd_rights_report)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        res = args.func(args)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc), "type": type(exc).__name__}, indent=2, ensure_ascii=False))
        return 1
    print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
