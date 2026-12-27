"""Eternal lightweight channel memory for Reinicia Studio.

Remembers every produced, downloaded, uploaded, or archived video (title, theme,
pilar, angle, YouTube draft ID) inside ``memoria_videos.json`` even if local
MP4s or project folders are deleted later to save disk space. Enforces the
``no_tocar`` lock so background automation never re-renders or duplicates work.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
from datetime import datetime

from media_tools import atomic_write_json
import security_utils

D = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_MEMORY_PATH = os.path.join(D, "memoria_videos.json")
_DEFAULT_HISTORIAL_PATH = os.path.join(D, "historial.json")
_DEFAULT_VIDEOS_DIR = os.path.join(D, "videos")
MEMORY_PATH = _DEFAULT_MEMORY_PATH
HISTORIAL_PATH = _DEFAULT_HISTORIAL_PATH
VIDEOS_DIR = _DEFAULT_VIDEOS_DIR

_MEM_LOCK = threading.RLock()


def _resolve_memory_path() -> str:
    if MEMORY_PATH != _DEFAULT_MEMORY_PATH:
        return os.path.abspath(MEMORY_PATH)
    env_path = os.environ.get("F13_MEMORY_PATH", "").strip()
    return os.path.abspath(env_path) if env_path else os.path.abspath(MEMORY_PATH)


def _resolve_historial_path() -> str:
    if HISTORIAL_PATH != _DEFAULT_HISTORIAL_PATH:
        return os.path.abspath(HISTORIAL_PATH)
    env_path = os.environ.get("F13_HISTORIAL_PATH", "").strip()
    return os.path.abspath(env_path) if env_path else os.path.abspath(HISTORIAL_PATH)


def _resolve_videos_dir(videos_dir: str | None = None) -> str:
    if videos_dir:
        return os.path.abspath(videos_dir)
    if VIDEOS_DIR != _DEFAULT_VIDEOS_DIR:
        return os.path.abspath(VIDEOS_DIR)
    env_path = os.environ.get("F13_VIDEOS_DIR", "").strip()
    return os.path.abspath(env_path) if env_path else os.path.abspath(VIDEOS_DIR)


def _now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _read_json(path: str, default):
    if not os.path.isfile(path) or os.path.getsize(path) <= 0:
        return default
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _proj_id(carpeta_or_id: str) -> str:
    s = str(carpeta_or_id or "").strip()
    if not s:
        return ""
    if os.path.sep in s or "/" in s or os.path.isdir(s):
        return os.path.basename(os.path.abspath(s))
    return s


def _load_db_unlocked() -> dict:
    data = _read_json(_resolve_memory_path(), {})
    if not isinstance(data, dict) or not isinstance(data.get("videos"), dict):
        return {
            "schema_version": 2,
            "videos": {},
            "editorial_memory": [],
            "learning_conclusions": [],
            "production_diagnostics": [],
            "updated_at": "",
        }
    data.setdefault("editorial_memory", [])
    data.setdefault("learning_conclusions", [])
    data.setdefault("production_diagnostics", [])
    return data


def _save_db_unlocked(db: dict) -> None:
    db["schema_version"] = 2
    db["updated_at"] = _now_str()
    mpath = _resolve_memory_path()
    os.makedirs(os.path.dirname(mpath), exist_ok=True)
    atomic_write_json(mpath, db, indent=2)


def _sync_historial_entry_unlocked(entry: dict) -> None:
    titulo = str(entry.get("titulo_ganador") or "").strip()
    tema = str(entry.get("tema") or "").strip()
    if not (titulo or tema):
        return
    hpath = _resolve_historial_path()
    hist = _read_json(hpath, [])
    if not isinstance(hist, list):
        hist = []
    marker = f"{titulo or tema} :: {tema}"
    norm = re.sub(r"\s+", " ", marker.lower())
    if not any(re.sub(r"\s+", " ", str(x).lower()) == norm for x in hist):
        if titulo and tema and titulo.lower() != tema.lower():
            hist.append(marker)
        else:
            hist.append(titulo or tema)
        os.makedirs(os.path.dirname(hpath), exist_ok=True)
        atomic_write_json(hpath, hist, indent=2)


def _extract_project_meta(carp_dir: str, existing: dict | None = None) -> dict:
    pj = _read_json(os.path.join(carp_dir, "proyecto.json"), {}) or {}
    emp = _read_json(os.path.join(carp_dir, "empaque_seo.json"), {}) or {}
    if isinstance(pj.get("empaque"), dict) and pj["empaque"]:
        emp = {**emp, **pj["empaque"]}
    idea = pj.get("idea") if isinstance(pj.get("idea"), dict) else {}
    ang = pj.get("aporte") if isinstance(pj.get("aporte"), dict) else {}

    vid_id = os.path.basename(os.path.abspath(carp_dir))
    titulo = str(emp.get("titulo_ganador") or (existing or {}).get("titulo_ganador") or "").strip()
    tema = str(idea.get("tema") or (existing or {}).get("tema") or "").strip()
    mp4_ok = os.path.isfile(os.path.join(carp_dir, "video_final_1080p.mp4"))

    base = dict(existing or {})
    base.update({
        "id": vid_id,
        "titulo_ganador": titulo or tema or vid_id,
        "tema": tema or titulo or vid_id,
        "pilar": str(idea.get("pilar") or base.get("pilar") or "-"),
        "angulo": str(ang.get("aporte_unico") or base.get("angulo") or "")[:300],
        "palabras": int(pj.get("palabras_totales") or base.get("palabras") or 0),
        "duracion_min": float(pj.get("duracion_estimada_min") or pj.get("minutos") or base.get("duracion_min") or 0),
        "completado": bool(base.get("completado") or mp4_ok or pj.get("video_listo")),
        "descargado": bool(base.get("descargado") or pj.get("descargado")),
        "archivado": bool(base.get("archivado") or pj.get("archivado")),
        "no_tocar": bool(base.get("no_tocar") or pj.get("no_tocar") or base.get("descargado") or base.get("archivado")),
        "youtube_draft": pj.get("youtube_draft") or base.get("youtube_draft") or None,
        "created_at": str(base.get("created_at") or _now_str()),
        "updated_at": _now_str(),
    })
    return base


def sync_from_workspace(videos_dir: str | None = None) -> dict:
    """Backfill eternal memory from existing projects and legacy historial.json."""
    videos_dir = _resolve_videos_dir(videos_dir)
    with _MEM_LOCK:
        db = _load_db_unlocked()
        vids = db["videos"]
        changed = False

        if os.path.isdir(videos_dir):
            for name in sorted(os.listdir(videos_dir)):
                p = os.path.join(videos_dir, name)
                if not os.path.isdir(p):
                    continue
                pj_path = os.path.join(p, "proyecto.json")
                mp4_path = os.path.join(p, "video_final_1080p.mp4")
                if not os.path.isfile(pj_path) and not os.path.isfile(mp4_path):
                    continue
                prev = vids.get(name)
                if prev is None and (os.path.isfile(mp4_path) or _read_json(pj_path, {}).get("no_tocar")):
                    vids[name] = _extract_project_meta(p, prev)
                    _sync_historial_entry_unlocked(vids[name])
                    changed = True
                elif isinstance(prev, dict):
                    merged = _extract_project_meta(p, prev)
                    if merged.get("titulo_ganador") != prev.get("titulo_ganador") or (
                        merged.get("completado") and not prev.get("completado")
                    ):
                        vids[name] = merged
                        _sync_historial_entry_unlocked(merged)
                        changed = True

        hist = _read_json(_resolve_historial_path(), [])
        if isinstance(hist, list):
            existing_norms = {
                re.sub(r"\s+", " ", str(v.get("tema", "")).lower()) for v in vids.values()
            } | {
                re.sub(r"\s+", " ", str(v.get("titulo_ganador", "")).lower()) for v in vids.values()
            }
            for idx, item in enumerate(hist):
                text = str(item or "").strip()
                if not text:
                    continue
                head = text.split("::", 1)[0].strip()
                norm = re.sub(r"\s+", " ", head.lower())
                if norm and norm not in existing_norms:
                    key = f"hist_{idx:04d}_{re.sub(r'[^a-z0-9]+', '_', norm)[:32].strip('_')}"
                    if key not in vids:
                        vids[key] = {
                            "id": key,
                            "titulo_ganador": head,
                            "tema": head,
                            "pilar": "-",
                            "angulo": text.split("::", 1)[1].strip()[:300] if "::" in text else "",
                            "completado": True,
                            "descargado": True,
                            "archivado": False,
                            "no_tocar": True,
                            "created_at": _now_str(),
                            "updated_at": _now_str(),
                        }
                        existing_norms.add(norm)
                        changed = True

        if changed or not os.path.isfile(_resolve_memory_path()):
            _save_db_unlocked(db)
        return db


def record_video_event(
    carpeta_or_id: str,
    event: str = "completado",
    extra: dict | None = None,
) -> dict:
    """Persist video creation/completion/download/upload/archive into eternal memory."""
    vid_id = _proj_id(carpeta_or_id)
    if not vid_id:
        raise ValueError("Identificador de proyecto inválido.")

    with _MEM_LOCK:
        db = sync_from_workspace()
        vids = db["videos"]
        carp_dir = carpeta_or_id if os.path.isdir(carpeta_or_id) else os.path.join(_resolve_videos_dir(), vid_id)
        entry = (
            _extract_project_meta(carp_dir, vids.get(vid_id))
            if os.path.isdir(carp_dir)
            else dict(vids.get(vid_id) or {"id": vid_id})
        )
        if extra and isinstance(extra, dict):
            for k, v in extra.items():
                if v is not None:
                    entry[k] = v

        ev = str(event or "").lower().strip()
        ts = _now_str()
        if ev == "completado":
            entry["completado"] = True
        elif ev == "descargado":
            entry["completado"] = True
            entry["descargado"] = True
            entry["no_tocar"] = True
            entry["descargado_en"] = ts
        elif ev == "subido_yt":
            entry["completado"] = True
            entry["no_tocar"] = True
            entry["subido_en"] = ts
        elif ev == "archivado":
            entry["completado"] = True
            entry["archivado"] = True
            entry["no_tocar"] = True
            entry["archivado_en"] = ts
        elif ev == "reabrir":
            entry["no_tocar"] = False
            entry["archivado"] = False
            entry["descargado"] = False

        entry["updated_at"] = ts
        vids[vid_id] = entry
        _sync_historial_entry_unlocked(entry)
        _save_db_unlocked(db)

        pj_path = os.path.join(carp_dir, "proyecto.json")
        if os.path.isfile(pj_path):
            pj = _read_json(pj_path, {}) or {}
            pj["no_tocar"] = bool(entry.get("no_tocar"))
            pj["descargado"] = bool(entry.get("descargado"))
            pj["archivado"] = bool(entry.get("archivado"))
            if entry.get("youtube_draft"):
                pj["youtube_draft"] = entry["youtube_draft"]
            if entry["no_tocar"]:
                pj["estado"] = "ARCHIVADO_NO_TOCAR" if entry.get("archivado") else "DESCARGADO_NO_TOCAR"
            atomic_write_json(pj_path, pj, indent=2)

        return dict(entry)


def is_locked_project(carpeta_or_id: str) -> bool:
    """Return True if *carpeta_or_id* was marked downloaded/archived/no_tocar."""
    vid_id = _proj_id(carpeta_or_id)
    if not vid_id:
        return False
    with _MEM_LOCK:
        db = _load_db_unlocked()
        entry = db["videos"].get(vid_id)
        if isinstance(entry, dict) and bool(entry.get("no_tocar")):
            return True
    carp_dir = carpeta_or_id if os.path.isdir(carpeta_or_id) else os.path.join(_resolve_videos_dir(), vid_id)
    pj = _read_json(os.path.join(carp_dir, "proyecto.json"), {}) or {}
    return bool(pj.get("no_tocar") or pj.get("descargado") or pj.get("archivado"))


def archive_project_keep_memory(carpeta_video: str, delete_media_files: bool = True) -> dict:
    """Save metadata permanently in memoria_videos.json and delete heavy local binaries."""
    if not os.path.isdir(carpeta_video):
        raise FileNotFoundError(f"No existe la carpeta: {carpeta_video}")

    entry = record_video_event(carpeta_video, event="archivado")
    reclaimed_bytes = 0

    if delete_media_files:
        heavy_files = ("video_final_1080p.mp4", "voz_completa.wav", "voz.mp3", "musica_drone.wav")
        for rel in heavy_files:
            p = os.path.join(carpeta_video, rel)
            if os.path.isfile(p):
                try:
                    reclaimed_bytes += os.path.getsize(p)
                    os.remove(p)
                except OSError:
                    pass
        heavy_dirs = ("media", "clips_render", "audio_partes")
        for rel_d in heavy_dirs:
            dp = os.path.join(carpeta_video, rel_d)
            if os.path.isdir(dp):
                for root, _, files in os.walk(dp):
                    for fn in files:
                        try:
                            reclaimed_bytes += os.path.getsize(os.path.join(root, fn))
                        except OSError:
                            pass
                shutil.rmtree(dp, ignore_errors=True)

    return {
        "ok": True,
        "entry": entry,
        "reclaimed_mb": round(reclaimed_bytes / 1048576.0, 2),
    }


def delete_project_memory(carpeta_or_id: str, tema_hint: str = "") -> dict:
    """Remove project entry and matching topic record from memoria_videos.json & historial.json."""
    pid = _proj_id(carpeta_or_id)
    with _MEM_LOCK:
        db = _load_db_unlocked()
        vids = db.get("videos", {})
        removed_entry = vids.pop(pid, None) if pid else None
        tema_norm = re.sub(r"\s+", " ", str(tema_hint or (removed_entry or {}).get("tema") or "").strip().lower())
        extra_removed = []
        if tema_norm:
            for k in list(vids.keys()):
                row = vids.get(k) or {}
                row_tema = re.sub(r"\s+", " ", str(row.get("tema") or "").strip().lower())
                if k.startswith("hist_") and row_tema == tema_norm:
                    vids.pop(k, None)
                    extra_removed.append(k)
        _save_db_unlocked(db)

        hpath = _resolve_historial_path()
        if tema_norm and os.path.isfile(hpath):
            hist = _read_json(hpath, [])
            if isinstance(hist, list):
                new_hist = []
                changed_h = False
                for item in hist:
                    head = str(item or "").split("::", 1)[0].strip()
                    head_norm = re.sub(r"\s+", " ", head.lower())
                    if head_norm == tema_norm:
                        changed_h = True
                        continue
                    new_hist.append(item)
                if changed_h:
                    atomic_write_json(hpath, new_hist, indent=2)

    return {"ok": True, "removed_id": pid, "extra_removed": extra_removed}


def list_memory_summary(limit: int = 100) -> list[dict]:
    """Return remembered videos sorted newest first."""
    with _MEM_LOCK:
        db = sync_from_workspace()
        rows = list(db["videos"].values())
        rows.sort(key=lambda r: (str(r.get("id") or ""), str(r.get("updated_at") or "")), reverse=True)
        return rows[: max(1, int(limit))]


def remembered_titles_and_topics(limit: int = 120) -> list[str]:
    """Return compact lines of already-produced/downloaded titles for AI deduplication."""
    rows = list_memory_summary(limit=limit)
    out = []
    seen = set()
    for r in rows:
        t = str(r.get("titulo_ganador") or "").strip()
        tm = str(r.get("tema") or "").strip()
        label = f"{t} ({tm})" if (t and tm and t.lower() != tm.lower()) else (t or tm)
        if not label:
            continue
        k = label.lower()
        if k not in seen:
            seen.add(k)
            out.append(label)
    return out


_PROVENANCE_ALLOWED = frozenset({
    "fuente_externa",
    "usuario",
    "hipotesis_ia",
    "decision_aprobada",
    "resultado_verificado",
})
_STOPWORDS_ES = frozenset({
    "como", "para", "sobre", "desde", "hasta", "porque", "cuando", "donde",
    "que", "con", "sin", "los", "las", "del", "una", "uno", "unos", "unas",
    "por", "tus", "sus", "este", "esta", "esto", "video", "youtube", "reinicia",
})


def _scrub_editorial_value(val):
    if isinstance(val, str):
        return security_utils.redact_secrets(val)
    if isinstance(val, list):
        return [_scrub_editorial_value(x) for x in val]
    if isinstance(val, dict):
        out = {}
        for k, v in val.items():
            kl = str(k).lower()
            if any(tok in kl for tok in ("api_key", "secret", "token", "password")):
                out[k] = "[REDACTED]"
            else:
                out[k] = _scrub_editorial_value(v)
        return out
    return val


def record_editorial_entry(
    kind: str,
    title: str,
    payload: dict | None = None,
    provenance: str = "hipotesis_ia",
    source: str = "",
    project_id: str = "",
) -> dict:
    """Persist structured, secret-free editorial memory with explicit provenance."""
    prov = provenance if provenance in _PROVENANCE_ALLOWED else "hipotesis_ia"
    entry = {
        "ts": _now_str(),
        "kind": str(kind or "nota").strip().lower(),
        "title": security_utils.redact_secrets(str(title or "").strip()[:240]),
        "provenance": prov,
        "source": str(source or "").strip()[:120],
        "project_id": str(project_id or "").strip()[:120],
        "payload": _scrub_editorial_value(payload or {}),
    }
    with _MEM_LOCK:
        db = _load_db_unlocked()
        bucket = "learning_conclusions" if entry["kind"] == "aprendizaje" else "editorial_memory"
        arr = db.setdefault(bucket, [])
        arr.append(entry)
        db[bucket] = arr[-300:]
        _save_db_unlocked(db)
    return entry


def get_editorial_memory(kind: str | None = None, limit: int = 80) -> list[dict]:
    """Query editorial & learning memory entries newest first."""
    with _MEM_LOCK:
        db = _load_db_unlocked()
        rows = list(db.get("editorial_memory") or []) + list(db.get("learning_conclusions") or [])
    if kind:
        k = str(kind).strip().lower()
        rows = [r for r in rows if str(r.get("kind", "")).lower() == k]
    rows.sort(key=lambda r: str(r.get("ts") or ""), reverse=True)
    return rows[: max(1, int(limit))]


def _topic_tokens(text: str) -> set[str]:
    norm = re.sub(r"[^a-z0-9áéíóúüñ]+", " ", str(text or "").lower())
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ü", "u")):
        norm = norm.replace(a, b)
    return {w for w in norm.split() if len(w) >= 3 and w not in _STOPWORDS_ES}


def check_topic_repetition(candidate_topic: str, threshold: float = 0.55) -> dict:
    """Detect whether *candidate_topic* duplicates an already produced or remembered idea."""
    cand_tokens = _topic_tokens(candidate_topic)
    if not cand_tokens:
        return {"is_duplicate": False, "max_similarity": 0.0, "matches": []}
    existing = remembered_titles_and_topics(limit=250)
    # Also include previously proposed/approved ideas in editorial memory
    for entry in get_editorial_memory(kind="idea", limit=150):
        t = str(entry.get("title") or "").strip()
        if t:
            existing.append(t)
    matches = []
    max_sim = 0.0
    for ref in existing:
        ref_tokens = _topic_tokens(ref)
        if not ref_tokens:
            continue
        inter = cand_tokens & ref_tokens
        union = cand_tokens | ref_tokens
        jaccard = len(inter) / max(1, len(union))
        overlap = len(inter) / max(1, min(len(cand_tokens), len(ref_tokens)))
        sim = round(max(jaccard, 0.75 * overlap), 3)
        if sim > max_sim:
            max_sim = sim
        if sim >= threshold:
            matches.append({"reference": ref, "similarity": sim, "shared_terms": sorted(inter)})
    matches.sort(key=lambda m: m["similarity"], reverse=True)
    return {
        "is_duplicate": len(matches) > 0,
        "max_similarity": max_sim,
        "threshold": threshold,
        "matches": matches[:5],
    }


def record_production_diagnostics(
    project_id: str,
    diagnostics: dict,
    *,
    provenance: str = "resultado_verificado",
) -> dict:
    """Sec. 17: Persist structured production defects, repairs, engine/style telemetry, and preferences.

    Captures narrative defects, unfulfilled promises, subtitle errors, composition failures,
    voice discontinuities, visual repetitions, render engine, style, timings, generative
    components, successful repairs, and user preferences — always scrubbed of secrets.
    """
    pid = _proj_id(project_id)
    prov = provenance if provenance in _PROVENANCE_ALLOWED else "resultado_verificado"
    clean = _scrub_editorial_value(diagnostics if isinstance(diagnostics, dict) else {})
    entry = {
        "ts": _now_str(),
        "project_id": pid,
        "provenance": prov,
        "render_engine": str(clean.get("render_engine") or "remotion"),
        "visual_style": str(clean.get("visual_style") or ""),
        "render_time_sec": clean.get("render_time_sec"),
        "narrative_defects": list(clean.get("narrative_defects") or [])[:20],
        "unfulfilled_promises": list(clean.get("unfulfilled_promises") or [])[:12],
        "subtitle_errors": list(clean.get("subtitle_errors") or [])[:20],
        "composition_failures": list(clean.get("composition_failures") or [])[:12],
        "voice_discontinuities": list(clean.get("voice_discontinuities") or [])[:12],
        "visual_repetitions": list(clean.get("visual_repetitions") or [])[:12],
        "generative_components": list(clean.get("generative_components") or [])[:12],
        'engine_fallback_triggered': bool(clean.get('engine_fallback_triggered')),
        'component_counts': dict(clean.get('component_counts') or {}),
        'visual_patterns': list(clean.get('visual_patterns') or [])[:24],
        "successful_repairs": list(clean.get("successful_repairs") or [])[:12],
        "user_preferences": dict(clean.get("user_preferences") or {}),
    }
    with _MEM_LOCK:
        db = _load_db_unlocked()
        arr = db.setdefault("production_diagnostics", [])
        arr.append(entry)
        db["production_diagnostics"] = arr[-200:]
        _save_db_unlocked(db)
    return entry


def get_known_error_avoidance_rules(limit: int = 12) -> list[dict]:
    """Sec. 17: Synthesize concrete recurring-defect avoidance rules from recorded production diagnostics."""
    with _MEM_LOCK:
        db = _load_db_unlocked()
        rows = list(db.get("production_diagnostics") or [])

    counts: dict[str, int] = {}
    samples: dict[str, str] = {}
    field_map = (
        ("unfulfilled_promises", "Cumplir explícitamente toda pregunta o herramienta anunciada en el guion."),
        ("narrative_defects", "Revisar coherencia de arco, voseo y progresión sin relleno."),
        ("subtitle_errors", "Mantener estilo uniforme, 0 duplicados en bordes y alineación sin absorber silencios."),
        ("composition_failures", "Validar tarjetas semánticas sin truncamiento y respetar fallback de catálogo."),
        ("voice_discontinuities", "Aplicar Hoja de Continuidad Vocal y nivelación RMS por bloque entre lotes."),
        ("visual_repetitions", "Evitar planos estáticos >7.5s y diversificar componentes Motion Graphics por episodio."),
    )
    for row in rows[-50:]:
        for field, guidance in field_map:
            items = row.get(field) or []
            if items:
                counts[field] = counts.get(field, 0) + len(items)
                if field not in samples:
                    samples[field] = str(items[0])[:160]
    rules = [
        {
            "category": field,
            "occurrences": counts[field],
            "avoidance_rule": guidance,
            "latest_example": samples.get(field, ""),
        }
        for field, guidance in field_map
        if counts.get(field, 0) > 0
    ]
    rules.sort(key=lambda r: r["occurrences"], reverse=True)
    return rules[: max(1, int(limit))]
