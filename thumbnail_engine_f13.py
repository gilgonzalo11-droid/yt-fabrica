"""Fábrica 13 — Professional Art-Directed YouTube Thumbnail Engine (Isolated from Classic Factory).

Designs, validates, and composites 3 genuinely distinct 1280x720 (16:9 PNG) YouTube
thumbnails per episode grounded strictly in the active project's script, conflict,
promise, and canonical Trio identity — with zero cross-project metadata leakage and
strict human-authorized gating before any external Nano Banana 2.1 generation.

Protection invariants:
- Never modifies or writes into classic ``work/seo_thumbnails`` or ``work/seo_last_research.json``.
- Never uses Veo or video models (Nano Banana 2.1 static 16:9 images ONLY).
- Never spends external credits unless ``authorize_external=True`` is explicitly passed.
"""

from __future__ import annotations

import base64
from datetime import datetime
import hashlib
import io
import json
import math
import os
import re
import shutil
import time
import unicodedata
from typing import Any

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

import artifact_integrity
import media_tools
import reference_assets

D = os.path.dirname(os.path.abspath(__file__))

THUMB_WIDTH = 1280
THUMB_HEIGHT = 720
THUMB_FORMAT = "PNG"
NANO_BANANA_MODEL = "Nano Banana 2.1"

# Strictly banned generic interchangeable phrases unless grounded explicitly in the episode's own script numbers
BANNED_GENERIC_THUMB_PHRASES: frozenset[str] = frozenset({
    "NO ES FLOJERA",
    "NO ES PEREZA",
    "LA TRAMPA",
    "EL SECRETO",
    "MIRA ESTO",
    "CAMBIA TU VIDA",
    "NADIE TE DICE",
    "HAZ ESTO",
    "TE SABOTEA",
    "EL ERROR REAL",
    "LA GRAN MENTIRA",
})

FORBIDDEN_PROMPT_TERMS: tuple[str, ...] = (
    "pixar",
    "disney",
    "watermark",
    "shirtless",
    "bare chest",
    "underwear",
    "boxers",
    "veo",
    "video clip",
    "EL_AHORA",
    "EL_MANANA",
    "EL_HOY",
    "PLANO_CONJUNTO",
)

# Canonical Trio visual bible for thumbnails (ALWAYS dressed in canonical dark wardrobe, NEVER bare-chested)
CANONICAL_TRIO_SPECS: dict[str, dict[str, Any]] = {
    "EL_AHORA": {
        "role": "EL_AHORA",
        "label": "El Ahora",
        "hex": "#FFD400",
        "rgb": (255, 212, 0),
        "shade_rgb": (196, 152, 0),
        "highlight_rgb": (255, 240, 145),
        "wardrobe_es": "Buzo/hoodie oscuro gris carbón con capucha caída (nunca sin remera)",
        "wardrobe_rgb": (36, 40, 48),
        "wardrobe_trim_rgb": (56, 62, 74),
        "prompt_en": (
            "stylized 3D animated bald humanoid character with smooth matte warm yellow skin (#FFD400), "
            "lean proportions, rounded expressive face, thick dark eyebrows, large expressive dark eyes, "
            "fully dressed in a clean matte dark charcoal-gray pullover hoodie"
        ),
    },
    "EL_MANANA": {
        "role": "EL_MANANA",
        "label": "El Mañana",
        "hex": "#9D4EDD",
        "rgb": (157, 78, 221),
        "shade_rgb": (102, 42, 160),
        "highlight_rgb": (208, 160, 255),
        "wardrobe_es": "Remera oscura gris pizarra de cuello redondo, calce relajado (nunca sin remera)",
        "wardrobe_rgb": (34, 30, 46),
        "wardrobe_trim_rgb": (64, 52, 86),
        "prompt_en": (
            "stylized 3D animated bald humanoid character with smooth matte vibrant violet-purple skin (#9D4EDD), "
            "toned athletic proportions, expressive dark eyebrows, confident persuasive half-smile, large dark eyes, "
            "fully dressed in a relaxed matte dark slate-black crew-neck shirt"
        ),
    },
    "EL_HOY": {
        "role": "EL_HOY",
        "label": "El Hoy",
        "hex": "#00F5D4",
        "rgb": (0, 245, 212),
        "shade_rgb": (0, 168, 148),
        "highlight_rgb": (150, 255, 240),
        "wardrobe_es": "Remera negra mate de cuello redondo, calce atlético limpio (nunca sin remera)",
        "wardrobe_rgb": (20, 26, 32),
        "wardrobe_trim_rgb": (42, 54, 62),
        "prompt_en": (
            "stylized 3D animated bald humanoid character with smooth matte mint-turquoise skin (#00F5D4), "
            "upright athletic proportions, focused dark eyebrows, calm determined eyes, subtle composed smile, "
            "fully dressed in a fitted matte-black crew-neck shirt"
        ),
    },
}

_STOPWORDS_ES: frozenset[str] = frozenset({
    "como", "para", "porque", "cuando", "donde", "sobre", "entre", "hacia", "desde",
    "todo", "toda", "todos", "todas", "este", "esta", "estos", "estas", "esto", "eso",
    "pero", "sino", "mas", "muy", "cada", "solo", "sola", "puede", "podes", "puedes",
    "hacer", "hace", "haces", "tiene", "tenes", "tienes", "estan", "estar", "eres",
    "quien", "cual", "video", "youtube", "episodio", "reinicia", "hoy", "vez", "dia",
    "dias", "anos", "sin", "con", "por", "que", "los", "las", "una", "uno", "unos",
    "unas", "del", "tus", "sus", "nos", "les", "ese", "esa", "aqui", "aca", "alli",
    "ahora", "antes", "despues", "mientras", "contra", "siempre", "nunca", "casi",
    "real", "exacto", "exacta", "mejor", "forma", "manera", "sistema", "metodo",
    "ajuste", "frenarlo", "cambia", "cambiar", "deja", "dejar", "sentis", "queres",
})

_SPANISH_NUMBER_WORDS: dict[str, int] = {
    "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
    "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
    "trece": 13, "catorce": 14, "quince": 15, "veinte": 20, "veintiuno": 21,
    "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "cien": 100,
}

_UNIT_NORMALIZATION: dict[str, str] = {
    "minuto": "minuto", "minutos": "minuto", "min": "minuto",
    "segundo": "segundo", "segundos": "segundo", "seg": "segundo",
    "hora": "hora", "horas": "hora", "hr": "hora", "hrs": "hora",
    "dia": "dia", "dias": "dia",
    "paso": "paso", "pasos": "paso",
    "regla": "regla", "reglas": "regla",
    "bloque": "bloque", "bloques": "bloque",
    "am": "am", "pm": "pm",
}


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


def _sha256_file(path: str) -> str:
    if not path or not os.path.isfile(path):
        return ""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def extract_core_topic_tokens(text: str) -> set[str]:
    """Extract normalized meaningful Spanish/alphanumeric tokens for topic coherence & anti-contamination."""
    clean = _strip_accents(str(text or "").lower())
    out: set[str] = set()
    for w in re.findall(r"[a-z0-9]+", clean):
        if len(w) >= 4 and w not in _STOPWORDS_ES and not w.isdigit():
            out.add(w)
    return out


def _tokens_semantically_overlap(tokens_a: set[str], tokens_b: set[str]) -> tuple[bool, list[str]]:
    """Return True if two token sets overlap directly or via >=5-char Spanish stems."""
    if not tokens_a or not tokens_b:
        return False, []
    direct = sorted(tokens_a & tokens_b)
    if direct:
        return True, direct
    stem_hits: list[str] = []
    for a in tokens_a:
        if len(a) < 5:
            continue
        pref = a[:5]
        for b in tokens_b:
            if len(b) >= 5 and b[:5] == pref:
                stem_hits.append(f"{a}~{b}")
                break
    return bool(stem_hits), sorted(set(stem_hits))


def extract_numeric_claims(text: str) -> list[dict[str, Any]]:
    """Extract all (unit, value) numeric claims from Spanish text, including spelled numbers ('diez minutos' -> 10)."""
    clean = _strip_accents(str(text or "").lower())
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    unit_pat = "|".join(sorted(_UNIT_NORMALIZATION.keys(), key=len, reverse=True))
    word_num_pat = "|".join(sorted(_SPANISH_NUMBER_WORDS.keys(), key=len, reverse=True))

    # Pattern 1: "<num> <unit>" (e.g. "10 minutos", "diez minutos", "3 am")
    p1 = re.compile(rf"\b(\d{{1,3}}|{word_num_pat})\s+({unit_pat})\b")
    for m in p1.finditer(clean):
        raw_n, raw_u = m.group(1), m.group(2)
        val = int(raw_n) if raw_n.isdigit() else _SPANISH_NUMBER_WORDS.get(raw_n, 0)
        unit = _UNIT_NORMALIZATION.get(raw_u, raw_u)
        if val > 0 and (unit, val) not in seen:
            seen.add((unit, val))
            found.append({"value": val, "unit": unit, "label": f"{val} {raw_u}"})

    # Pattern 2: "<unit> <num>" (e.g. "dia 1", "paso 3")
    p2 = re.compile(rf"\b({unit_pat})\s+(\d{{1,3}}|{word_num_pat})\b")
    for m in p2.finditer(clean):
        raw_u, raw_n = m.group(1), m.group(2)
        val = int(raw_n) if raw_n.isdigit() else _SPANISH_NUMBER_WORDS.get(raw_n, 0)
        unit = _UNIT_NORMALIZATION.get(raw_u, raw_u)
        if val > 0 and (unit, val) not in seen:
            seen.add((unit, val))
            found.append({"value": val, "unit": unit, "label": f"{raw_u} {val}"})

    return found


def get_canonical_references_map() -> dict[str, dict[str, Any]]:
    """Return verified master reference metadata per canonical Trio role (read-only)."""
    out: dict[str, dict[str, Any]] = {}
    for ref in reference_assets.list_references():
        role = str(ref.get("role") or "").upper()
        if role not in CANONICAL_TRIO_SPECS:
            continue
        fname = os.path.basename(str(ref.get("file") or ""))
        abs_path = os.path.join(reference_assets.REFERENCE_DIR, fname) if fname else ""
        exists = bool(abs_path and os.path.isfile(abs_path))
        out[role] = {
            "role": role,
            "label": CANONICAL_TRIO_SPECS[role]["label"],
            "file": fname,
            "rel_path": f"assets/references/{fname}" if fname else "",
            "abs_path": abs_path,
            "exists": exists,
            "sha256": _sha256_file(abs_path) if exists else "",
            "width": int(ref.get("width") or 0),
            "height": int(ref.get("height") or 0),
            "canonical_hex": CANONICAL_TRIO_SPECS[role]["hex"],
            "wardrobe_es": CANONICAL_TRIO_SPECS[role]["wardrobe_es"],
        }
    return out


# -------------------- 1. Cross-Project Metadata Isolation & Anti-Contamination --------------------

def audit_project_metadata_isolation(project_dir: str) -> dict[str, Any]:
    """Verify strict isolation: dossier, script, SEO title, proyecto.json, and thumbnails belong to ONE episode."""
    abs_dir = os.path.abspath(project_dir)
    real_dir = os.path.realpath(abs_dir)
    folder_id = os.path.basename(abs_dir)
    issues: list[str] = []
    checks: dict[str, Any] = {}

    dossier = _read_json(os.path.join(abs_dir, "expediente.json"), {}) or {}
    guion = _read_json(os.path.join(abs_dir, "guion_estructurado.json"), {}) or {}
    ideas = _read_json(os.path.join(abs_dir, "ideas_editorial.json"), {}) or {}
    emp = _read_json(os.path.join(abs_dir, "empaque_seo.json"), {}) or {}
    pj = _read_json(os.path.join(abs_dir, "proyecto.json"), {}) or {}

    cur_sh, cur_sv = artifact_integrity.compute_project_script_hash(abs_dir)

    # 1) project_id alignment
    dos_pid = str(dossier.get("project_id") or "").strip()
    emp_pid = str(emp.get("project_id") or "").strip()
    pid_ok = True
    if dos_pid and dos_pid != folder_id:
        pid_ok = False
        issues.append(f"project_id en expediente.json ('{dos_pid}') no coincide con la carpeta ('{folder_id}').")
    if emp and emp_pid and emp_pid != folder_id:
        pid_ok = False
        issues.append(f"Contaminación: project_id en empaque_seo.json ('{emp_pid}') != carpeta ('{folder_id}').")
    checks["project_id_aligned"] = pid_ok

    # 2) script_hash alignment
    sh_ok = True
    if cur_sh and emp:
        emp_sh = str(emp.get("script_hash") or emp.get("source_script_hash") or "").strip()
        if emp_sh and emp_sh != cur_sh:
            sh_ok = False
            issues.append(
                f"Contaminación/obsolescencia: script_hash en empaque_seo.json ({emp_sh[:12]}) "
                f"difiere del guion actual ({cur_sh[:12]})."
            )
    checks["script_hash_aligned"] = sh_ok

    # 3) Semantic topic alignment (expediente + guion vs empaque_seo + proyecto.json)
    script_blob_parts = [
        str(dossier.get("tema") or ""),
        str((ideas.get("selected") or {}).get("tema") or ""),
        str((ideas.get("selected") or {}).get("promesa") or ""),
        str((guion.get("idea") or {}).get("tema") or ""),
    ]
    for b in (guion.get("blocks") or [])[:12]:
        script_blob_parts.append(str(b.get("texto_pantalla") or ""))
        script_blob_parts.append(str(b.get("narracion_exacta") or ""))
    episode_tokens = extract_core_topic_tokens(" ".join(script_blob_parts))

    topic_ok = True
    matched_tokens: list[str] = []
    if emp and episode_tokens:
        seo_title = str(emp.get("titulo_ganador") or "").strip()
        seo_tema = str(emp.get("tema") or "").strip()
        if seo_title:
            ok_t, hits_t = _tokens_semantically_overlap(extract_core_topic_tokens(seo_title), episode_tokens)
            matched_tokens = hits_t
            if not ok_t:
                topic_ok = False
                issues.append(
                    f"Contaminación temática: titulo_ganador ('{seo_title}') no corresponde al guion/tema del episodio."
                )
        if seo_tema:
            ok_tm, _ = _tokens_semantically_overlap(extract_core_topic_tokens(seo_tema), episode_tokens)
            if not ok_tm:
                topic_ok = False
                issues.append(
                    f"Contaminación temática: empaque_seo.tema ('{seo_tema}') no coincide con el expediente."
                )
    pj_title = str((pj.get("empaque") or {}).get("titulo_ganador") or "").strip()
    if pj_title and episode_tokens:
        ok_pj, _ = _tokens_semantically_overlap(extract_core_topic_tokens(pj_title), episode_tokens)
        if not ok_pj:
            topic_ok = False
            issues.append(
                f"Contaminación en proyecto.json: titulo_ganador ('{pj_title}') no corresponde a este episodio."
            )
    checks["topic_coherent"] = topic_ok
    checks["matched_topic_tokens"] = matched_tokens[:10]

    # 4) Thumbnail path containment (strictly inside project_dir, NEVER classic work/seo_thumbnails or foreign folder)
    thumbs_ok = True
    for mv in (emp.get("variantes_miniatura") or []):
        rel_p = str(mv.get("png_file") or "").strip()
        if not rel_p:
            continue
        if os.path.isabs(rel_p) or "seo_thumbnails" in rel_p.replace("\\", "/"):
            thumbs_ok = False
            issues.append(f"Miniatura {mv.get('id')} apunta fuera del aislamiento F13: '{rel_p}'.")
            continue
        cand = os.path.realpath(os.path.join(real_dir, rel_p))
        try:
            inside = os.path.commonpath([real_dir, cand]) == real_dir
        except ValueError:
            inside = False
        if not inside:
            thumbs_ok = False
            issues.append(f"Miniatura {mv.get('id')} escapa de la carpeta del proyecto: '{rel_p}'.")
        elif mv.get("png_exists") and not os.path.isfile(cand):
            thumbs_ok = False
            issues.append(f"Miniatura {mv.get('id')} marcada como existente pero falta en disco: '{rel_p}'.")
    checks["thumbnails_contained"] = thumbs_ok

    # 5) Classic global cache bleed check (work/seo_last_research.json)
    classic_bleed = False
    classic_cache = _read_json(os.path.join(D, "work", "seo_last_research.json"), {}) or {}
    classic_title = str(classic_cache.get("active_title") or "").strip()
    seo_title = str(emp.get("titulo_ganador") or "").strip()
    if classic_title and seo_title and classic_title.lower() == seo_title.lower() and not topic_ok:
        classic_bleed = True
        issues.append(
            f"Fuga desde caché clásico work/seo_last_research.json: '{classic_title}' contaminó este episodio F13."
        )
    checks["no_classic_cache_bleed"] = not classic_bleed

    return {
        "ok": len(issues) == 0,
        "isolated": len(issues) == 0,
        "project_id": folder_id,
        "script_version": cur_sv,
        "script_hash": cur_sh,
        "issues": issues,
        "checks": checks,
    }


def validate_seo_update_isolation(
    project_dir: str,
    selected_title: str = "",
    description: str = "",
) -> dict[str, Any]:
    """Guard called before persisting human/UI SEO edits to block cross-project or classic-tab title contamination."""
    abs_dir = os.path.abspath(project_dir)
    clean_title = str(selected_title or "").strip()
    if not clean_title:
        return {"ok": True, "checked": False, "matched_tokens": []}

    dossier = _read_json(os.path.join(abs_dir, "expediente.json"), {}) or {}
    guion = _read_json(os.path.join(abs_dir, "guion_estructurado.json"), {}) or {}
    ideas = _read_json(os.path.join(abs_dir, "ideas_editorial.json"), {}) or {}

    source_parts = [
        str(dossier.get("tema") or ""),
        str((ideas.get("selected") or {}).get("tema") or ""),
        str((ideas.get("selected") or {}).get("promesa") or ""),
        str((guion.get("idea") or {}).get("tema") or ""),
    ]
    for b in (guion.get("blocks") or [])[:12]:
        source_parts.append(str(b.get("texto_pantalla") or ""))
        source_parts.append(str(b.get("narracion_exacta") or ""))

    episode_tokens = extract_core_topic_tokens(" ".join(source_parts))
    title_tokens = extract_core_topic_tokens(clean_title)
    if not episode_tokens or not title_tokens:
        return {"ok": True, "checked": False, "matched_tokens": []}

    coherent, hits = _tokens_semantically_overlap(title_tokens, episode_tokens)
    if not coherent:
        tema_ref = str(dossier.get("tema") or os.path.basename(abs_dir)).strip()
        raise ValueError(
            f"Bloqueado por aislamiento F13: el título '{clean_title}' no tiene relación semántica con "
            f"el episodio activo ('{tema_ref}'). Posible contaminación de metadatos desde otro proyecto o vista clásica."
        )
    return {"ok": True, "checked": True, "matched_tokens": hits}


# -------------------- 2. Script & Episode Conflict Analyzer --------------------

def _detect_conflict_archetype(blob_low: str) -> str:
    scores = {
        "atencion_foco": sum(1 for k in ("concentr", "enfoq", "atenci", "residuo", "distrac", "bloque limpio", "pestana", "carril", "fragment") if k in blob_low),
        "entusiasmo_nocturno": sum(1 for k in ("noche", "noches", "madrugada", "3 am", "3:00", "manana desaparece", "nocturn") if k in blob_low),
        "dopamina_pantallas": sum(1 for k in ("dopamina", "scroll", "redes", "tiktok", "pantalla", "adicc", "estimulo") if k in blob_low),
        "procrastinacion_accion": sum(1 for k in ("procrastin", "posterg", "empezar", "friccion", "excusa", "paralisis") if k in blob_low),
        "ansiedad_sobrepensar": sum(1 for k in ("ansied", "sobrepens", "mente acelerada", "paralisis", "rumiac", "estres") if k in blob_low),
        "habitos_disciplina": sum(1 for k in ("habito", "disciplin", "constanc", "rutina", "identidad", "voluntad") if k in blob_low),
    }
    best_k, best_v = max(scores.items(), key=lambda kv: kv[1])
    if best_v <= 0:
        return "psicologia_general"
    return best_k


def analyze_episode_for_thumbnails(project_dir: str, title_override: str = "") -> dict[str, Any]:
    """Read strictly the active project's script, dossier & idea to extract psychological conflict, promise, numbers & symbols."""
    abs_dir = os.path.abspath(project_dir)
    dossier = _read_json(os.path.join(abs_dir, "expediente.json"), {}) or {}
    ideas = _read_json(os.path.join(abs_dir, "ideas_editorial.json"), {}) or {}
    guion = _read_json(os.path.join(abs_dir, "guion_estructurado.json"), {}) or {}
    emp = _read_json(os.path.join(abs_dir, "empaque_seo.json"), {}) or {}
    storyboard = _read_json(os.path.join(abs_dir, "storyboard_continuidad.json"), {}) or {}

    idea = ideas.get("selected") or guion.get("idea") or {}
    tema = str(idea.get("tema") or dossier.get("tema") or os.path.basename(abs_dir)).strip()
    titulo_objetivo = str(title_override or emp.get("titulo_ganador") or tema).strip()
    promesa = str(
        idea.get("promesa")
        or emp.get("promesa_principal")
        or f"Entender la causa psicológica real detrás de {tema} y aplicar un ajuste concreto hoy."
    ).strip()

    blocks = list(guion.get("blocks") or [])
    by_beat: dict[str, dict[str, Any]] = {}
    full_script_parts: list[str] = [tema, titulo_objetivo, promesa]
    on_screen_texts: list[str] = []
    block_chars: list[str] = []

    for b in blocks:
        bt = str(b.get("beat_type") or "").strip().lower()
        if bt and bt not in by_beat:
            by_beat[bt] = b
        nar = str(b.get("narracion_exacta") or "").strip()
        txt_p = str(b.get("texto_pantalla") or "").strip()
        ch = str(b.get("personaje") or "").strip().upper()
        if nar:
            full_script_parts.append(nar)
        if txt_p:
            on_screen_texts.append(txt_p)
            full_script_parts.append(txt_p)
        if ch:
            block_chars.append(ch)

    full_blob = " ".join(full_script_parts)
    blob_norm = _strip_accents(full_blob.lower())

    archetype = _detect_conflict_archetype(blob_norm)
    numeric_facts = extract_numeric_claims(full_blob)
    title_numbers = extract_numeric_claims(f"{tema} {titulo_objetivo}")

    conflict_block = by_beat.get("conflicto") or by_beat.get("hook") or (blocks[0] if blocks else {})
    explain_block = by_beat.get("explicacion") or by_beat.get("desarrollo") or {}
    contrast_block = by_beat.get("contraste") or {}
    protocol_block = by_beat.get("protocolo") or by_beat.get("payoff") or by_beat.get("cierre") or {}
    closing_block = by_beat.get("cierre") or (blocks[-1] if blocks else {})
    protocol_numbers = extract_numeric_claims(
        f"{protocol_block.get('texto_pantalla', '')} {protocol_block.get('narracion_exacta', '')} "
        f"{closing_block.get('texto_pantalla', '')} {closing_block.get('narracion_exacta', '')}"
    )

    # Detect concrete narrative symbols actually present in the script
    symbol_catalog = [
        ("celular", ("celular", "telefono", "smartphone", "pantalla", "mensaje", "notificacion")),
        ("laptop_escritorio", ("computadora", "laptop", "escritorio", "mesa", "taller", "pestana")),
        ("residuo_atencion", ("residuo de atencion", "residuo", "fragment", "pestana", "abiertas")),
        ("bloque_limpio", ("bloque limpio", "un solo carril", "cuaderno", "papel", "objetivo")),
        ("reloj_tiempo", ("minuto", "minutos", "segundo", "segundos", "reloj", "noche", "madrugada", "3 am")),
        ("dopamina_estimulo", ("dopamina", "estimulo", "scroll", "app", "redes")),
        ("excusa_manana", ("treinta segundos", "despues", "manana", "excusa", "negociar")),
    ]
    visual_symbols = [
        sym for sym, keys in symbol_catalog
        if any(k in blob_norm for k in keys)
    ]

    conflict_summary = str(conflict_block.get("narracion_exacta") or "").strip()
    if len(conflict_summary) > 220:
        conflict_summary = conflict_summary[:217].rsplit(" ", 1)[0] + "..."
    if not conflict_summary:
        conflict_summary = f"Fricción psicológica central del episodio: {tema}."

    cur_sh, cur_sv = artifact_integrity.compute_project_script_hash(abs_dir)

    return {
        "project_id": os.path.basename(abs_dir),
        "script_version": cur_sv,
        "script_hash": cur_sh,
        "tema": tema,
        "titulo_objetivo": titulo_objetivo,
        "promesa_central": promesa,
        "conflict_archetype": archetype,
        "core_conflict_summary": conflict_summary,
        "numeric_facts": numeric_facts,
        "title_numbers": title_numbers,
        "protocol_numbers": protocol_numbers,
        "visual_symbols": visual_symbols,
        "on_screen_texts": on_screen_texts,
        "blocks_count": len(blocks),
        "storyboard_scenes_count": len(storyboard.get("scenes") or []),
        "characters_in_script": list(dict.fromkeys(block_chars)),
        "key_beats": {
            "hook": str((by_beat.get("hook") or {}).get("texto_pantalla") or ""),
            "conflicto": str(conflict_block.get("texto_pantalla") or ""),
            "explicacion": str(explain_block.get("texto_pantalla") or ""),
            "contraste": str(contrast_block.get("texto_pantalla") or ""),
            "protocolo": str(protocol_block.get("texto_pantalla") or ""),
            "cierre": str(closing_block.get("texto_pantalla") or ""),
        },
        "full_episode_tokens": sorted(extract_core_topic_tokens(full_blob)),
    }


# -------------------- 3. Art-Director 3-Concept Generator --------------------

def _format_num_claim(pick: dict[str, Any]) -> str:
    val = int(pick["value"])
    u = str(pick["unit"])
    unit_disp = {
        "minuto": "MINUTOS" if val != 1 else "MINUTO",
        "segundo": "SEGUNDOS" if val != 1 else "SEGUNDO",
        "hora": "HORAS" if val != 1 else "HORA",
        "dia": "DÍAS" if val != 1 else "DÍA",
        "paso": "PASOS" if val != 1 else "PASO",
        "am": "AM",
        "pm": "PM",
    }.get(u, u.upper())
    return f"{val} {unit_disp}"


def _pick_script_number_phrase(
    analysis: dict[str, Any],
    preferred_unit: str = "minuto",
    prefer_protocol: bool = False,
) -> str:
    """Pick a real verified number+unit from the script (NEVER invents numbers!)."""
    if prefer_protocol:
        p_facts = analysis.get("protocol_numbers") or []
        p_matches = [f for f in p_facts if f.get("unit") == preferred_unit]
        if p_matches:
            return _format_num_claim(p_matches[0])
    facts = analysis.get("numeric_facts") or []
    matches = [f for f in facts if f.get("unit") == preferred_unit]
    if not matches:
        matches = list(facts)
    if not matches:
        return ""
    return _format_num_claim(matches[-1] if (prefer_protocol and len(matches) > 1) else matches[0])


def _build_nano_banana_prompt(
    personajes: list[str],
    scene_action_en: str,
    background_en: str,
    composition_en: str,
    lighting_en: str,
    negative_space_en: str,
) -> str:
    """Construct a complete, un-truncated canonical, dressed, text-free 16:9 Nano Banana 2.1 prompt (<=880 chars)."""
    short_descs = {
        "EL_AHORA": "3D matte warm-yellow bald character (#FFD400), lean build, large dark eyes, wearing a dark charcoal hoodie",
        "EL_MANANA": "3D matte violet-purple bald character (#9D4EDD), toned build, expressive brows, wearing a dark slate crew-neck shirt",
        "EL_HOY": "3D matte mint-turquoise bald character (#00F5D4), athletic build, calm eyes, wearing a fitted black crew-neck shirt",
    }
    char_descs = [short_descs[r] for r in personajes if r in short_descs]
    subject_str = " and ".join(char_descs) if char_descs else short_descs["EL_HOY"]

    tail = (
        "Full head inside frame, never cropped. "
        "Fully dressed dark clothes, matte 3D CGI, ZERO text, ZERO letters, ZERO words, ZERO logos, 16:9."
    )

    _en_dangling = {"the", "a", "an", "in", "on", "with", "of", "for", "to", "and", "or", "from", "across", "by", "at"}

    def _trim(s: str, lim: int) -> str:
        c = re.sub(r"\s+", " ", str(s or "").strip()).rstrip(".;, ")
        if len(c) <= lim:
            return c
        words = c[:lim].rsplit(" ", 1)[0].rstrip(".;, ").split()
        while len(words) > 2 and words[-1].lower().strip(".,;:") in _en_dangling:
            words.pop()
        return " ".join(words).rstrip(".;, ")

    max_body = 895 - len(tail) - 1
    body = ""
    for scale in (1.0, 0.88, 0.76, 0.62):
        body = (
            f"High-CTR 16:9 YouTube thumbnail. Subject: {subject_str}. "
            f"Action: {_trim(scene_action_en, int(210 * scale))}. "
            f"Composition: {_trim(composition_en, int(130 * scale))}. "
            f"Environment: {_trim(background_en, int(120 * scale))}. "
            f"Lighting: {_trim(lighting_en, int(120 * scale))}. "
            f"Negative space: {_trim(negative_space_en, int(105 * scale))}."
        )
        if len(body) <= max_body:
            break
    prompt = f"{body} {tail}"
    for bad in FORBIDDEN_PROMPT_TERMS:
        prompt = re.sub(rf"\b{re.escape(bad)}\b", "", prompt, flags=re.I)
    prompt = re.sub(r"\s+", " ", prompt).strip()
    return prompt


def _extract_dynamic_short_phrase(analysis: dict[str, Any], fallback: str) -> str:
    """Extract a clean 2-3 word non-generic phrase from the episode's own script beats if novel topic."""
    title_toks = extract_core_topic_tokens(analysis.get("titulo_objetivo") or "")
    for key in ("explicacion", "contraste", "conflicto", "protocolo"):
        raw = str((analysis.get("key_beats") or {}).get(key) or "").strip().upper()
        if not raw:
            continue
        words = [w for w in re.split(r"\s+", raw) if w and w not in ("VS", "DE", "EL", "LA", "LOS", "LAS")]
        cand = " ".join(raw.split()[:3]).strip(" .,:;¡!¿?-")
        if 2 <= len(cand.split()) <= 4 and cand not in BANNED_GENERIC_THUMB_PHRASES:
            c_toks = extract_core_topic_tokens(cand)
            overlap = len(c_toks & title_toks) / max(1, len(c_toks))
            if overlap < 0.65:
                return cand
    return fallback


def generate_thumbnail_concepts(
    project_dir: str,
    title_override: str = "",
    record_copy_registry: bool = True,
    editorial: bool = True,
    editorial_direction: dict | None = None,
) -> dict[str, Any]:
    """Generate 3 genuinely distinct, art-directed thumbnail concepts (M1, M2, M3) with automatic Copywriting Director."""
    import thumbnail_copy_director as tcd

    abs_dir = os.path.abspath(project_dir)
    analysis = analyze_episode_for_thumbnails(abs_dir, title_override=title_override)
    if editorial and not analysis.get("blocks_count"):
        raise ValueError("Falta el guion del episodio: no se inventan promesas editoriales.")
    refs_map = get_canonical_references_map()
    archetype = analysis["conflict_archetype"]
    symbols = set(analysis["visual_symbols"])
    has_phone = "celular" in symbols or "dopamina_estimulo" in symbols
    has_residue = "residuo_atencion" in symbols
    num_primary = _pick_script_number_phrase(analysis, "minuto", prefer_protocol=False)
    num_secondary = _pick_script_number_phrase(analysis, "minuto", prefer_protocol=True)

    # ---- Visual scene architectures (3 distinct cameras, lighting, compositions, text zones) ----
    if archetype == "atencion_foco":
        m2_right_label = num_secondary if (num_secondary and num_secondary != num_primary) else (num_primary or "UN SOLO CARRIL")
        m1_text = "TE ROBA EL FOCO" if has_phone else (f"SE ROMPE EN {num_primary}" if num_primary else "FOCO ROTO")
        m2_text = f"CAOS | {m2_right_label}"
        m3_text = "RESIDUO MENTAL" if has_residue else "MENTE SATURADA"

        raw_specs = [
            {
                "id": "M1",
                "enfoque": "CONFLICTO",
                "nombre": "Conflicto · Secuestro del Impulso",
                "arquitectura_visual": "focal_left_object_right",
                "zona_texto": "top_right",
                "accent_hex": "#FFD400",
                "secondary_hex": "#00F5D4",
                "concepto": (
                    "Dramatiza el momento exacto del bloque B01–B03: intentás sostener una tarea importante "
                    "y el impulso hacia el celular secuestra tu atención antes de cumplir diez minutos."
                ),
                "emocion": "Tensión inmediata, frustración contenida y pérdida de control ante el impulso digital.",
                "personajes": ["EL_AHORA"],
                "accion": (
                    "El Ahora (hoodie gris carbón) inclinado frente a su escritorio nocturno intenta mirar su tarea, "
                    "pero su mano es atraída hacia un smartphone luminoso en primer plano derecho que emite destellos "
                    "eléctricos violeta-cian cortando su línea de foco."
                ),
                "fondo": (
                    "Escritorio nocturno cinematográfico en penumbra azul-obsidiana (#070B14) con laptop desenfocada "
                    "al fondo y estelas luminosas sutiles de notificaciones que tiran hacia la derecha."
                ),
                "composicion": (
                    "Plano medio-corto 3/4 con El Ahora en el tercio izquierdo (cabeza y rostro 100% íntegros con aire "
                    "superior), smartphone inclinado en primer plano inferior-derecho creando diagonal visual activa y "
                    "espacio negativo oscuro limpio en tercio superior derecho para el titular."
                ),
                "iluminacion": (
                    "Luz principal cálida dorada sobre el rostro de El Ahora contrastada contra un contraluz eléctrico "
                    "violeta-cian proyectado desde la pantalla del celular; separación nítida sujeto/fondo."
                ),
                "texto_opcional": m1_text,
                "razon_ctr": (
                    "Activa reconocimiento instantáneo en 1 segundo: cualquiera que haya agarrado el celular sin pensar "
                    "al trabajar siente la fricción física del conflicto y quiere saber por qué le pasa y cómo frenarlo."
                ),
                "prompt_parts": {
                    "action": (
                        "leaning over a dark desk with tense furrowed brows as his hand reaches involuntarily "
                        "for a glowing tilted smartphone emitting violet-cyan light streaks"
                    ),
                    "bg": "dark obsidian study (#070B14) with softly blurred laptop screen glow and deep depth of field",
                    "comp": "dynamic 3/4 medium close-up, yellow character on left third, glowing smartphone on lower-right foreground",
                    "light": "warm golden key light on yellow face opposing sharp electric cyan-violet smartphone glow",
                    "neg": "clean dark obsidian negative space in upper-right 38% and dark bottom-right corner",
                },
            },
            {
                "id": "M2",
                "enfoque": "CONTRASTE",
                "nombre": "Contraste · Mesa Llena vs Bloque Limpio",
                "arquitectura_visual": "diagonal_split_duel",
                "zona_texto": "split_top",
                "accent_hex": "#00F5D4",
                "secondary_hex": "#9D4EDD",
                "concepto": (
                    "Contrasta visualmente los dos estados de los bloques B05–B08: la mente fragmentada bajo la excusa "
                    "de El Mañana frente al Bloque Limpio de un solo carril de doce minutos ejecutado por El Hoy."
                ),
                "emocion": "Contraste aspiracional de alta claridad: agobio caótico frente a calma y dominio absoluto.",
                "personajes": ["EL_MANANA", "EL_HOY"],
                "accion": (
                    "A la izquierda, El Mañana (remera oscura pizarra) con sonrisa cómplice rodeado de pantallas y "
                    "burbujas de distracción encendidas; a la derecha, El Hoy (remera negra mate) erguido, sereno y "
                    "enfocado en un único carril luminoso limpio."
                ),
                "fondo": (
                    "Escenario partido por una diagonal lumínica: lado izquierdo saturado en violeta oscuro con caos "
                    "visual desenfocado; lado derecho arquitectónico minimalista en negro-teal profundo con un solo foco."
                ),
                "composicion": (
                    "Pantalla partida diagonal 50/50 con ambos personajes de pecho hacia arriba perfectamente encuadrados "
                    "a cada lado, aire superior limpio en toda la franja alta para el contraste dual y separación física nítida."
                ),
                "iluminacion": (
                    "Bicolor de alto impacto: neón violeta-ámbar turbulento a la izquierda contra luz direccional turquesa "
                    "(#00F5D4) cristalina y fría a la derecha."
                ),
                "texto_opcional": m2_text,
                "razon_ctr": (
                    f"El contraste antes/después con cifra real del guion ('{m2_right_label}') promete una salida tangible y "
                    "medible sin repetir el título ni caer en frases vacías."
                ),
                "prompt_parts": {
                    "action": (
                        "left half violet character smirks amid chaotic floating notification panes; "
                        "right half mint-turquoise character stands calm and focused in one clean workspace lane"
                    ),
                    "bg": "sharp luminous diagonal divider splitting dark violet chaos left from minimalist obsidian-teal calm right",
                    "comp": "50/50 diagonal split chest-up dual portrait, both heads centered in middle-lower two-thirds",
                    "light": "saturated violet-amber glow left opposing crisp clean turquoise rim light (#00F5D4) right",
                    "neg": "clean dark band across upper 26% of both halves and uncluttered bottom-right corner",
                },
            },
            {
                "id": "M3",
                "enfoque": "METAFORA",
                "nombre": "Metáfora · Residuo de Atención",
                "arquitectura_visual": "centered_hero_metaphor",
                "zona_texto": "top_left",
                "accent_hex": "#FFD400",
                "secondary_hex": "#FFFFFF",
                "concepto": (
                    "Traduce a imagen cinematográfica el concepto central del bloque B04 («residuo de atención»): "
                    "aunque cierres la app, decenas de pestañas mentales siguen orbitando tu cabeza y secuestrando tu RAM."
                ),
                "emocion": "Curiosidad psicológica intensa y sensación visceral de saturación mental silenciosa.",
                "personajes": ["EL_AHORA"],
                "accion": (
                    "El Ahora (hoodie gris carbón) de frente hacia cámara con mirada exhausta pero lúcida mientras "
                    "fragmentos translúcidos de vidrio/pestañas brillantes orbitan en remolino alrededor de su cabeza "
                    "sin tapar sus ojos."
                ),
                "fondo": (
                    "Estudio oscuro profundo de estética cinematográfica (#050810) con halo radial volumétrico detrás "
                    "del personaje que recorta cada fragmento flotante con máxima profundidad de campo."
                ),
                "composicion": (
                    "Plano heroico centrado-derecho ligeramente contrapicado con el rostro entero de El Ahora como punto "
                    "focal dominante, órbita de fragmentos luminosos en profundidad y espacio negativo limpio arriba-izquierda."
                ),
                "iluminacion": (
                    "Claroscuro dramático de cine: fuerte contraluz dorado y azul hielo que delinea la silueta del hoodie "
                    "y hace brillar los bordes de las pestañas translúcidas flotantes."
                ),
                "texto_opcional": m3_text,
                "razon_ctr": (
                    "Usa una metáfora visual única y memorable que no compite con plantillas genéricas; el término 'RESIDUO MENTAL' "
                    "abre un bucle de curiosidad intelectual que el título resuelve al hacer clic."
                ),
                "prompt_parts": {
                    "action": (
                        "facing camera with mentally drained intense eyes while translucent glowing dark-glass "
                        "browser tabs and light shards orbit his head without covering his face"
                    ),
                    "bg": "deep cinematic obsidian void (#050810) with volumetric cool-blue backlight haze and crisp depth",
                    "comp": "heroic chest-up portrait slightly right of center (58% x-axis) with full orbiting glass halo",
                    "light": "chiaroscuro warm amber rim light on yellow face and hoodie plus cold cyan glass highlights",
                    "neg": "clean dark negative space across upper-left 40% and clean dark bottom-right corner",
                },
            },
        ]
    else:
        # Dynamic multi-archetype art direction for ALL other REINICIA future topics
        dyn_label_1 = _extract_dynamic_short_phrase(analysis, "EL BLOQUEO REAL")
        num_any = _pick_script_number_phrase(analysis, "minuto") or _pick_script_number_phrase(analysis, "dia") or _pick_script_number_phrase(analysis, "hora")
        dyn_label_2 = f"EXCUSAS | {num_any}" if num_any else "IMPULSO | ACCIÓN"
        dyn_label_3 = _extract_dynamic_short_phrase(analysis, "MENTE EN BUCLE")
        if dyn_label_3 == dyn_label_1:
            dyn_label_3 = "BATERÍA MENTAL"

        arch_map = {
            "entusiasmo_nocturno": (
                "3 AM VS 7 AM", "MOTIVACIÓN FALSA", "CICLO NOCTURNO",
                "sitting upright on desk edge late at night energized by midnight plans while a dim morning alarm casts a cold shadow",
                "left side midnight warm electric glow with violet character daydreaming grand plans; right side crisp cold dawn sunlight with mint-turquoise character executing one real task",
                "standing in front of glowing fading neon blueprint sketches dissolving into morning mist around his head",
            ),
            "dopamina_pantallas": (
                "DOPAMINA BARATA", "SCROLL | CONTROL", "CIRCUITO ROTO",
                "staring at a hypnotically glowing smartphone in a dark room while electric purple light threads pull his posture forward",
                "left side violet character trapped in glowing endless scrolling feed; right side mint-turquoise character calm in clean daylight with a closed phone",
                "standing in spotlight while translucent glowing social notification rings orbit and cloud his head",
            ),
            "procrastinacion_accion": (
                "FRICCIÓN INICIAL", "MAÑANA | HOY", "PARÁLISIS MENTAL",
                "facing a clean blank desk with heavy tension as his hand hesitates millimeters above starting the first action",
                "left side violet character leaning back offering comfortable distractions; right side mint-turquoise character striding forward into crisp teal light",
                "standing under dramatic spotlight surrounded by heavy floating translucent stone blocks representing mental friction",
            ),
            "ansiedad_sobrepensar": (
                "SOBREPENSAR", "RUIDO | CALMA", "BUCLE MENTAL",
                "sitting in dark dramatic room with furrowed brow as countless luminous intersecting thought lines cross in front of him",
                "left side violet character tangled in chaotic glowing red-violet thought loops; right side mint-turquoise character breathing steadily in crisp open silence",
                "heroic portrait surrounded by an orbiting labyrinth of glowing glass spirals reflecting mental overload",
            ),
        }
        a_m1, a_m2, a_m3, act1, act2, act3 = arch_map.get(
            archetype,
            (
                dyn_label_1,
                dyn_label_2,
                dyn_label_3,
                f"facing a tense everyday moment symbolizing '{analysis['tema'][:70]}' with expressive determined frustration",
                "left side violet character relaxed in chaotic distraction glow; right side mint-turquoise character composed and decisive in clean focused teal light",
                "heroic portrait under dramatic chiaroscuro rim light while translucent glowing geometric fragments orbit his head visualizing internal tension",
            ),
        )
        raw_specs = [
            {
                "id": "M1",
                "enfoque": "CONFLICTO",
                "nombre": f"Conflicto · {a_m1.title()}",
                "arquitectura_visual": "focal_left_object_right",
                "zona_texto": "top_right",
                "accent_hex": "#FFD400",
                "secondary_hex": "#00F5D4",
                "concepto": f"Representa el conflicto central del episodio: {analysis['core_conflict_summary']}",
                "emocion": "Tensión psicológica reconocible e incomodidad honesta.",
                "personajes": ["EL_AHORA"],
                "accion": f"El Ahora (hoodie gris carbón) atrapado en la fricción exacta del episodio ({analysis['tema'][:80]}).",
                "fondo": "Escenario cotidiano nocturno en profundidad oscura cinematográfica con objeto focal derecho.",
                "composicion": "Plano medio-corto 3/4 a la izquierda con cabeza 100% íntegra, objeto de tensión a la derecha y espacio negativo arriba-derecha.",
                "iluminacion": "Luz principal cálida sobre el rostro contra contraluz frío de alto contraste.",
                "texto_opcional": a_m1,
                "razon_ctr": "Dramatiza la fricción emocional real del guion sin repetir el título completo.",
                "prompt_parts": {
                    "action": act1,
                    "bg": "cinematic dark obsidian environment (#070B14) with rich depth of field and relatable props",
                    "comp": "dynamic 3/4 medium close-up with yellow character cleanly on the left third and active tension prop on the right",
                    "light": "dramatic dual-key chiaroscuro lighting with warm golden rim and contrasting cool accent glow",
                    "neg": "clean dark negative space across the upper-right 38% for high-contrast typography",
                },
            },
            {
                "id": "M2",
                "enfoque": "CONTRASTE",
                "nombre": f"Contraste · {a_m2.title()}",
                "arquitectura_visual": "diagonal_split_duel",
                "zona_texto": "split_top",
                "accent_hex": "#00F5D4",
                "secondary_hex": "#9D4EDD",
                "concepto": f"Enfrenta visualmente el patrón que sabotea ({analysis['tema'][:65]}) frente al sistema claro de ejecución.",
                "emocion": "Contraste nítido entre autoengaño cómodo y control sereno.",
                "personajes": ["EL_MANANA", "EL_HOY"],
                "accion": "El Mañana (remera pizarra) en la zona de excusa/caos a la izquierda contra El Hoy (remera negra) ejecutando con calma a la derecha.",
                "fondo": "Pantalla partida diagonal: izquierda saturada violeta-ámbar contra derecha minimalista obsidiana-teal.",
                "composicion": "Duelo en pantalla partida diagonal 50/50 con ambos personajes íntegros y franja superior limpia.",
                "iluminacion": "Contraste bicolor saturado violeta a la izquierda vs turquesa limpio #00F5D4 a la derecha.",
                "texto_opcional": a_m2,
                "razon_ctr": "Promete transformación concreta en 1 vistazo mediante oposición visual directa.",
                "prompt_parts": {
                    "action": act2,
                    "bg": "sharp luminous diagonal split separating chaotic dark violet left side from minimalist obsidian-teal right side",
                    "comp": "balanced 50/50 diagonal split chest-up dual portrait with both heads cleanly framed in middle-lower two-thirds",
                    "light": "saturated violet-amber left glow opposing crisp turquoise rim light on the right",
                    "neg": "clean dark band across the top 26% on both halves for dual split labels",
                },
            },
            {
                "id": "M3",
                "enfoque": "METAFORA",
                "nombre": f"Metáfora · {a_m3.title()}",
                "arquitectura_visual": "centered_hero_metaphor",
                "zona_texto": "top_left",
                "accent_hex": "#FFD400",
                "secondary_hex": "#FFFFFF",
                "concepto": f"Metáfora visual cinematográfica del mecanismo psicológico interno detrás de '{analysis['tema'][:70]}'.",
                "emocion": "Curiosidad profunda e impacto conceptual inmediato.",
                "personajes": ["EL_AHORA"],
                "accion": "El Ahora (hoodie gris carbón) mirando a cámara rodeado por una metáfora física flotante que materializa el bloqueo mental.",
                "fondo": "Estudio cinematográfico obsidiana con haz volumétrico trasero y profundidad radial.",
                "composicion": "Plano heroico centrado-derecho con cabeza completa, órbita visual nítida y espacio negativo arriba-izquierda.",
                "iluminacion": "Claroscuro dramático de cine con fuerte rim light dorado y reflejos fríos en los elementos flotantes.",
                "texto_opcional": a_m3,
                "razon_ctr": "Diferenciación total frente al feed de YouTube mediante un símbolo visual único y memorable.",
                "prompt_parts": {
                    "action": act3,
                    "bg": "deep cinematic obsidian studio (#050810) with volumetric backlight haze and crisp depth of field",
                    "comp": "heroic chest-up portrait slightly off-center right with full head inside frame and clear single focal point",
                    "light": "sculpted rim light on face and dark hoodie contrasting with cool specular glints on floating elements",
                    "neg": "clean dark negative space across the upper-left 40% for minimal bold typography",
                },
            },
        ]

    # ---- Run the automatic Copywriting Director over the full active script (replaces static/archetype text!) ----
    copy_report: dict[str, Any] | None = None
    copy_by_slot: dict[str, dict[str, Any]] = {}
    if editorial_direction:
        decisions = {c["id"]: c for c in editorial_direction["candidates"]}
        for spec in raw_specs:
            decision = decisions[spec["id"]]
            spec.update(texto_opcional=decision["text"], concepto=decision["concept"],
                        accion=decision["action"], composicion=decision["composition"],
                        personajes=decision["characters"], emocion=decision["emotion"],
                        razon_ctr=decision["reason"])
    elif int(analysis.get("blocks_count") or 0) > 0:
        try:
            slot_defs = [
                {
                    "id": sp["id"],
                    "architecture": sp["arquitectura_visual"],
                    "personajes": list(sp["personajes"]),
                    "zona_texto": sp["zona_texto"],
                }
                for sp in raw_specs
            ]
            copy_report = tcd.generate_copy_proposals(
                project_dir=abs_dir,
                slots=slot_defs,
                analysis=analysis,
                title_override=title_override,
                record=record_copy_registry,
                editorial=editorial,
            )
            for sel in (copy_report.get("selected") or []):
                copy_by_slot[str(sel["slot_id"])] = sel
        except Exception as exc:
            if editorial:
                raise ValueError(f"Revisión editorial necesaria; no se generan promesas de fallback: {exc}") from exc
            copy_report = None
            copy_by_slot = {}

    semantic_art = (copy_report or {}).get("semantic_art_direction")
    if not isinstance(semantic_art, dict):
        import thumbnail_semantic_art_director as tsad
        semantic_art = tsad.resolve_semantic_art_direction(
            title=str(analysis.get("titulo_objetivo") or ""),
            tema=str(analysis.get("tema") or ""),
            script_text=str(analysis.get("promesa_central") or ""),
            objects=list(analysis.get("visual_symbols") or []),
            characters=["EL_AHORA", "EL_MANANA", "EL_HOY"],
        )

    variants: list[dict[str, Any]] = []
    for sp in raw_specs:
        roles = list(sp["personajes"])
        pp = sp["prompt_parts"]
        sem_pal = list(semantic_art.get("palette_hex") or ["#070B14", sp["accent_hex"], sp["secondary_hex"]])
        sem_world = str(semantic_art.get("scene_world") or "focus_desk_timer")
        sem_props_str = ", ".join(list(semantic_art.get("scene_props") or [])[:3])
        sem_light = str(semantic_art.get("lighting_summary") or sp["iluminacion"])
        prompt_en = _build_nano_banana_prompt(
            personajes=roles,
            scene_action_en=pp["action"],
            background_en=f"{pp['bg']}; semantic theme world: {sem_world} ({sem_props_str})" if sem_world != "focus_desk_timer" else pp["bg"],
            composition_en=pp["comp"],
            lighting_en=pp["light"],
            negative_space_en=pp["neg"],
        )
        char_refs = [refs_map[r] for r in roles if r in refs_map]
        wardrobe_list = [f"{CANONICAL_TRIO_SPECS[r]['label']}: {CANONICAL_TRIO_SPECS[r]['wardrobe_es']}" for r in roles if r in CANONICAL_TRIO_SPECS]
        paleta = sem_pal[:3] if len(sem_pal) >= 3 else ["#070B14", sp["accent_hex"], sp["secondary_hex"]]

        sel_copy = copy_by_slot.get(str(sp["id"]))
        if sel_copy:
            text_opt = str(sel_copy["text"]).strip().upper()
            razon_ctr = str(sel_copy.get("rationale") or sp["razon_ctr"])
            enfoque_copy = str(sel_copy.get("approach") or sp["enfoque"])
            copy_directive = sel_copy.get("typography_directive")
            copy_score = sel_copy.get("heuristic_score_0_100")
            copy_axes = sel_copy.get("axes")
            copy_why = sel_copy.get("why_click")
            copy_evidence = sel_copy.get("evidence")
            copy_low_conf = bool(sel_copy.get("low_confidence"))
        else:
            text_opt = str(sp["texto_opcional"]).strip().upper()
            razon_ctr = sp["razon_ctr"]
            enfoque_copy = sp["enfoque"]
            copy_directive = None
            copy_score = None
            copy_axes = None
            copy_why = ""
            copy_evidence = None
            copy_low_conf = False

        v_entry: dict[str, Any] = {
            "id": sp["id"],
            "enfoque": sp["enfoque"],
            "enfoque_copy": enfoque_copy,
            "nombre": sp["nombre"],
            "arquitectura_visual": sp["arquitectura_visual"],
            "zona_texto": sp["zona_texto"],
            "semantic_universe_id": semantic_art.get("universe_id"),
            "semantic_universe_label": semantic_art.get("universe_label"),
            "scene_world": sem_world,
            "semantic_art_direction": semantic_art,
            "concepto": sp["concepto"],
            "concepto_visual": f"{sp['concepto']} {sp['composicion']}",
            "emocion": sp["emocion"],
            "personajes": roles,
            "personaje_principal": roles[0],
            "vestimenta_canonica": wardrobe_list,
            "referencias_canonicas": [
                {
                    "role": cr["role"],
                    "label": cr["label"],
                    "rel_path": cr["rel_path"],
                    "exists": cr["exists"],
                    "sha256": cr["sha256"],
                    "canonical_hex": cr["canonical_hex"],
                }
                for cr in char_refs
            ],
            "accion": sp["accion"],
            "fondo": sp["fondo"] if sem_world == "focus_desk_timer" else f"{semantic_art.get('universe_label')}: {sem_props_str}.",
            "composicion": sp["composicion"],
            "iluminacion": sp["iluminacion"] if sem_world == "focus_desk_timer" else sem_light,
            "texto_opcional": text_opt,
            "texto_corto": text_opt,
            "razon_ctr": razon_ctr,
            "paleta": paleta,
            "accent_hex": paleta[1] if len(paleta) > 1 else sp["accent_hex"],
            "secondary_hex": paleta[2] if len(paleta) > 2 else sp["secondary_hex"],
            "promesa_comunicada": analysis["promesa_central"],
            "nano_banana_prompt_en": prompt_en,
            "model_policy": {
                "engine": NANO_BANANA_MODEL,
                "aspect_ratio": "16:9",
                "output_format": "PNG",
                "resolution": f"{THUMB_WIDTH}x{THUMB_HEIGHT}",
                "text_inside_ai_image": False,
                "typography_layer": "cinematic_typography_director_v2_semantic",
                "copy_director": tcd.ENGINE_VERSION if sel_copy else "fallback_static",
                "semantic_art_director": semantic_art.get("engine_version", "f13_semantic_art_director_v1"),
                "veo_forbidden": True,
                "video_forbidden": True,
                "reuses_episode_frame": False,
            },
            "winner_status": "hipotesis_sin_prueba_ab",
        }
        if sel_copy:
            v_entry["copy_heuristic_score_0_100"] = copy_score
            v_entry["copy_score_kind"] = "heuristic_internal"
            v_entry["copy_axes"] = copy_axes
            v_entry["copy_why_click"] = copy_why
            v_entry["copy_evidence"] = copy_evidence
            v_entry["copy_low_confidence"] = copy_low_conf
            v_entry["copy_typography_directive"] = copy_directive
            if sel_copy.get("promise_alignment"):
                v_entry["promise_alignment"] = sel_copy["promise_alignment"]
                v_entry["click_potential"] = sel_copy["click_potential"]
                v_entry["editorial_art_handoff"] = sel_copy["art_handoff"]
                v_entry["editorial_concept"] = sel_copy["editorial_concept"]
                v_entry["concepto"] = sel_copy["art_handoff"]["central_idea"]
                v_entry["promesa_comunicada"] = sel_copy["text"]
                v_entry["approval_status"] = "awaiting_human_approval"
        variants.append(v_entry)

    return {
        "ok": True,
        "engine_version": "f13_thumbnail_director_v3_semantic_art",
        "project_id": analysis["project_id"],
        "script_version": analysis["script_version"],
        "script_hash": analysis["script_hash"],
        "semantic_art_direction": semantic_art,
        "episode_analysis": analysis,
        "copy_director_report": copy_report,
        "editorial_intelligence": (copy_report or {}).get("editorial_intelligence"),
        "variantes": variants,
    }


# -------------------- 4. Typography & Studio Compositing Engine (1280x720 PNG) --------------------

def _load_display_font(size_px: int, heavy: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load crisp bold condensed display typography installed on Windows (zero external downloads)."""
    win_fonts = r"C:\Windows\Fonts"
    candidates = (
        ["impact.ttf", "ariblk.ttf", "seguibl.ttf", "bahnschrift.ttf", "arialbd.ttf"]
        if heavy
        else ["bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf", "impact.ttf"]
    )
    for fname in candidates:
        fp = os.path.join(win_fonts, fname)
        if os.path.isfile(fp):
            try:
                return ImageFont.truetype(fp, int(size_px))
            except Exception:
                continue
    return ImageFont.load_default()


def _hex_to_rgb(hx: str, default: tuple[int, int, int] = (255, 212, 0)) -> tuple[int, int, int]:
    s = str(hx or "").strip().lstrip("#")
    if len(s) == 6:
        try:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except ValueError:
            pass
    return default


def _apply_cinematic_finish(img_rgb: Image.Image, grain_sigma: float = 3.8, vignette: float = 0.22) -> Image.Image:
    """Subtle 35mm monochrome grain + gentle radial vignette for cohesive YouTube studio finish."""
    arr = np.asarray(img_rgb.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    rng = np.random.default_rng(seed=int(arr.mean() * 1000) % 99991 + 41)
    noise = rng.normal(0.0, float(grain_sigma), size=(h, w, 1)).astype(np.float32)
    yy, xx = np.ogrid[:h, :w]
    ny = (yy - h * 0.5) / max(1.0, h * 0.5)
    nx = (xx - w * 0.5) / max(1.0, w * 0.5)
    dist2 = np.clip(nx * nx + ny * ny, 0.0, 2.0)
    vig = (1.0 - float(vignette) * np.clip((dist2 - 0.40) / 1.35, 0.0, 1.0))[:, :, None]
    out = np.clip(arr * vig + noise, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")


def _draw_supersampled_typography(
    base_rgba: Image.Image,
    text: str,
    zone: str,
    accent_rgb: tuple[int, int, int],
    secondary_rgb: tuple[int, int, int] = (255, 255, 255),
) -> Image.Image:
    """Composite crisp 2x-supersampled editorial typography strictly into the concept's negative space."""
    clean = re.sub(r"\s+", " ", str(text or "").strip()).upper()
    if not clean or zone == "none":
        return base_rgba

    S = 2  # 2x supersampling (2560x1440 -> 1280x720 LANCZOS) for razor-sharp strokes & anti-aliasing
    W, H = THUMB_WIDTH * S, THUMB_HEIGHT * S
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sc_d = ImageDraw.Draw(scrim)
    sh_d = ImageDraw.Draw(shadow)
    tx_d = ImageDraw.Draw(txt)

    def _draw_line(pos: tuple[int, int], line_s: str, font_obj, fg_rgba: tuple[int, int, int, int], stroke_w: int = 12):
        # Soft directional drop shadow + dark crisp outline
        sh_d.text(
            (pos[0] + 6, pos[1] + 14),
            line_s,
            font=font_obj,
            fill=(0, 0, 0, 230),
            stroke_width=stroke_w + 6,
            stroke_fill=(0, 0, 0, 220),
        )
        tx_d.text(
            pos,
            line_s,
            font=font_obj,
            fill=fg_rgba,
            stroke_width=stroke_w,
            stroke_fill=(7, 10, 16, 255),
        )

    def _split_two_lines(s: str) -> list[str]:
        words = s.split()
        if len(words) <= 1:
            return [s]
        if len(words) == 2:
            return [words[0], words[1]]
        # Balanced split keeping visual weight on line 2
        best_idx = 1
        best_diff = 999
        for i in range(1, len(words)):
            l1 = " ".join(words[:i])
            l2 = " ".join(words[i:])
            diff = abs(len(l1) - len(l2))
            if diff < best_diff:
                best_diff = diff
                best_idx = i
        return [" ".join(words[:best_idx]), " ".join(words[best_idx:])]

    if zone == "split_top" and ("|" in clean or " VS " in clean):
        parts = [p.strip() for p in re.split(r"\||\bVS\.?\b", clean) if p.strip()]
        left_s = parts[0][:14] if parts else clean[:12]
        right_s = parts[1][:14] if len(parts) > 1 else ""
        # Soft top atmospheric feather (only top 27%, leaves both characters 100% visible)
        for gy in range(0, int(H * 0.28)):
            a = int(175 * ((1.0 - gy / (H * 0.28)) ** 1.5))
            sc_d.line([(0, gy), (W, gy)], fill=(5, 8, 14, a))
        max_len = max(len(left_s), len(right_s), 4)
        f_sz = 196 if max_len <= 7 else (168 if max_len <= 10 else 142)
        font_sp = _load_display_font(f_sz, heavy=True)
        lb = tx_d.textbbox((0, 0), left_s, font=font_sp)
        lw = lb[2] - lb[0]
        lx = max(72, (W // 4) - lw // 2)
        _draw_line((lx, 52), left_s, font_sp, (255, 255, 255, 255), stroke_w=12)
        # Crisp separated accent underline cleanly below text baseline (never overlaps letters!)
        l_bot = 52 + lb[3] + 24
        tx_d.rounded_rectangle([lx, l_bot, lx + lw, l_bot + 12], radius=6, fill=(*secondary_rgb, 240))
        if right_s:
            rb = tx_d.textbbox((0, 0), right_s, font=font_sp)
            rw = rb[2] - rb[0]
            rx = min(W - rw - 72, (3 * W // 4) - rw // 2)
            _draw_line((rx, 52), right_s, font_sp, (*accent_rgb, 255), stroke_w=12)
            r_bot = 52 + rb[3] + 24
            tx_d.rounded_rectangle([rx, r_bot, rx + rw, r_bot + 12], radius=6, fill=(*accent_rgb, 245))

    elif zone == "top_right":
        # Localized soft dark scrim ONLY in upper-right quadrant (preserves subject on left & phone below-right)
        sc_d.ellipse([int(W * 0.42), -int(H * 0.16), int(W * 1.12), int(H * 0.62)], fill=(5, 8, 14, 178))
        scrim = scrim.filter(ImageFilter.GaussianBlur(85))
        lines = _split_two_lines(clean)
        max_chars = max(len(ln) for ln in lines)
        f_sz = 236 if max_chars <= 7 else (204 if max_chars <= 10 else 174)
        font_big = _load_display_font(f_sz, heavy=True)
        right_margin = W - 110
        y_cur = 90
        last_bot = y_cur
        for idx, ln in enumerate(lines[:2]):
            bb = tx_d.textbbox((0, 0), ln, font=font_big)
            tw, th = bb[2] - bb[0], bb[3] - bb[1]
            x_pos = max(int(W * 0.46), right_margin - tw)
            fg = (*accent_rgb, 255) if (idx == len(lines) - 1 and len(lines) >= 2) else (255, 255, 255, 255)
            _draw_line((x_pos, y_cur), ln, font_big, fg, stroke_w=13)
            last_bot = y_cur + bb[3]
            y_cur += th + 32
        # Crisp separated accent bar well below bottom stroke of line 2
        tx_d.rounded_rectangle([right_margin - 260, last_bot + 26, right_margin, last_bot + 40], radius=7, fill=(*accent_rgb, 245))

    else:
        # top_left (M3 default) or clean left editorial stack with generous margins
        sc_d.ellipse([-int(W * 0.14), -int(H * 0.14), int(W * 0.56), int(H * 0.68)], fill=(5, 8, 14, 178))
        scrim = scrim.filter(ImageFilter.GaussianBlur(85))
        lines = _split_two_lines(clean)
        max_chars = max(len(ln) for ln in lines)
        f_sz = 236 if max_chars <= 7 else (204 if max_chars <= 10 else 174)
        font_big = _load_display_font(f_sz, heavy=True)
        x_left = 108
        y_cur = 96
        last_bot = y_cur
        for idx, ln in enumerate(lines[:2]):
            bb = tx_d.textbbox((0, 0), ln, font=font_big)
            th = bb[3] - bb[1]
            fg = (*accent_rgb, 255) if (idx == len(lines) - 1 and len(lines) >= 2) else (255, 255, 255, 255)
            _draw_line((x_left, y_cur), ln, font_big, fg, stroke_w=13)
            last_bot = y_cur + bb[3]
            y_cur += th + 32
        tx_d.rounded_rectangle([x_left, last_bot + 26, x_left + 250, last_bot + 40], radius=7, fill=(*accent_rgb, 245))

    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    overlay_hi = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    overlay_hi.alpha_composite(scrim)
    overlay_hi.alpha_composite(shadow)
    overlay_hi.alpha_composite(txt)
    overlay_1x = overlay_hi.resize((THUMB_WIDTH, THUMB_HEIGHT), Image.Resampling.LANCZOS)

    out = base_rgba.convert("RGBA").copy()
    out.alpha_composite(overlay_1x)
    return out


def _draw_canonical_dressed_bust(
    canvas: Image.Image,
    role: str,
    cx: int,
    head_cy: int,
    head_r: int,
    emotion: str = "tense",
    gaze_dx: int = 0,
    gaze_dy: int = 0,
    rim_rgb: tuple[int, int, int] = (255, 212, 0),
) -> None:
    """Render a clean 3D-shaded canonical Reinicia character bust wearing canonical dark clothing (ZERO cropped heads)."""
    spec = CANONICAL_TRIO_SPECS.get(role, CANONICAL_TRIO_SPECS["EL_HOY"])
    skin = spec["rgb"]
    shade = spec["shade_rgb"]
    hi = spec["highlight_rgb"]
    cloth = spec["wardrobe_rgb"]
    cloth_trim = spec["wardrobe_trim_rgb"]

    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)

    # 1) Soft volumetric rim glow behind head & shoulders
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(
        [cx - int(head_r * 2.2), head_cy - int(head_r * 1.6), cx + int(head_r * 2.2), head_cy + int(head_r * 3.0)],
        fill=(*rim_rgb, 95),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(46))
    canvas.alpha_composite(glow)

    # 2) Dressed torso (dark charcoal hoodie for EL_AHORA, dark crew-neck for EL_MANANA/EL_HOY — NEVER bare-chested!)
    sh_w = int(head_r * 2.15)
    sh_top = head_cy + int(head_r * 1.05)
    sh_bot = canvas.height + 40
    # Outer rim highlight on shoulders
    dr.rounded_rectangle(
        [cx - sh_w - 5, sh_top - 4, cx + sh_w + 5, sh_bot],
        radius=int(head_r * 0.95),
        fill=(*rim_rgb, 150),
    )
    # Main garment fill
    dr.rounded_rectangle(
        [cx - sh_w, sh_top, cx + sh_w, sh_bot],
        radius=int(head_r * 0.92),
        fill=(*cloth, 255),
    )
    # Subtle garment chest fold/shading
    dr.ellipse(
        [cx - int(sh_w * 0.72), sh_top + int(head_r * 0.25), cx + int(sh_w * 0.72), sh_top + int(head_r * 2.2)],
        fill=(*cloth_trim, 120),
    )
    if role == "EL_AHORA":
        # Hoodie collar & drawstrings
        dr.arc(
            [cx - int(head_r * 0.95), sh_top - int(head_r * 0.25), cx + int(head_r * 0.95), sh_top + int(head_r * 0.95)],
            start=10, end=170, fill=(78, 86, 102, 255), width=max(5, head_r // 12),
        )
        dr.line([(cx - head_r // 3, sh_top + head_r // 2), (cx - head_r // 3, sh_top + int(head_r * 1.65))], fill=(140, 148, 165, 220), width=max(3, head_r // 22))
        dr.line([(cx + head_r // 3, sh_top + head_r // 2), (cx + head_r // 3, sh_top + int(head_r * 1.65))], fill=(140, 148, 165, 220), width=max(3, head_r // 22))
    else:
        # Clean crew-neck collar ring
        dr.arc(
            [cx - int(head_r * 0.72), sh_top - int(head_r * 0.15), cx + int(head_r * 0.72), sh_top + int(head_r * 0.62)],
            start=5, end=175, fill=(72, 80, 96, 255), width=max(5, head_r // 14),
        )

    # 3) Neck
    nw = int(head_r * 0.36)
    dr.rounded_rectangle(
        [cx - nw, head_cy + int(head_r * 0.72), cx + nw, sh_top + int(head_r * 0.32)],
        radius=nw // 2,
        fill=(*shade, 255),
    )

    # 4) Ears
    er = max(10, int(head_r * 0.20))
    dr.ellipse([cx - head_r - er // 2, head_cy - er // 2, cx - head_r + er, head_cy + er], fill=(*shade, 255))
    dr.ellipse([cx + head_r - er, head_cy - er // 2, cx + head_r + er // 2, head_cy + er], fill=(*shade, 255))

    # 5) 3D-shaded head (full oval strictly inside frame with headroom!)
    hw, hh = head_r, int(head_r * 1.12)
    # Rim edge around cranium
    dr.ellipse([cx - hw - 4, head_cy - hh - 4, cx + hw + 4, head_cy + hh + 4], fill=(*rim_rgb, 185))
    # Base shadow volume
    dr.ellipse([cx - hw, head_cy - hh, cx + hw, head_cy + hh], fill=(*shade, 255))
    # Main lit face volume
    dr.ellipse([cx - int(hw * 0.94), head_cy - int(hh * 0.96), cx + int(hw * 0.88), head_cy + int(hh * 0.88)], fill=(*skin, 255))
    # Soft specular forehead highlight
    hi_layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi_layer)
    hd.ellipse(
        [cx - int(hw * 0.52), head_cy - int(hh * 0.78), cx + int(hw * 0.30), head_cy - int(hh * 0.16)],
        fill=(*hi, 125),
    )
    hi_layer = hi_layer.filter(ImageFilter.GaussianBlur(max(8, head_r // 6)))
    layer.alpha_composite(hi_layer)

    # 6) Large expressive canonical eyes + brows + mouth
    eye_dx = int(head_r * 0.36)
    eye_y = head_cy - int(head_r * 0.04)
    eye_r = max(9, int(head_r * 0.18))
    dr = ImageDraw.Draw(layer)
    for side in (-1, 1):
        ex = cx + side * eye_dx + gaze_dx
        ey = eye_y + gaze_dy
        dr.ellipse([ex - eye_r, ey - int(eye_r * 1.15), ex + eye_r, ey + int(eye_r * 1.15)], fill=(14, 16, 22, 255))
        # Eye specular catchlight
        cr = max(3, eye_r // 3)
        dr.ellipse([ex - eye_r // 2, ey - int(eye_r * 0.62), ex - eye_r // 2 + cr, ey - int(eye_r * 0.62) + cr], fill=(255, 255, 255, 235))

    brow_w = max(5, head_r // 11)
    by = eye_y - int(eye_r * 1.85)
    if emotion == "tense":
        dr.line([(cx - eye_dx - eye_r, by - 5), (cx - eye_dx + eye_r, by + 11)], fill=(20, 22, 28, 255), width=brow_w)
        dr.line([(cx + eye_dx - eye_r, by + 11), (cx + eye_dx + eye_r, by - 5)], fill=(20, 22, 28, 255), width=brow_w)
        # Tense mouth
        dr.arc([cx - int(head_r * 0.28), head_cy + int(head_r * 0.42), cx + int(head_r * 0.28), head_cy + int(head_r * 0.72)], start=195, end=345, fill=(32, 28, 24, 240), width=max(4, head_r // 18))
    elif emotion == "smirk":
        dr.line([(cx - eye_dx - eye_r, by + 4), (cx - eye_dx + eye_r, by - 4)], fill=(24, 14, 38, 255), width=brow_w)
        dr.line([(cx + eye_dx - eye_r, by - 8), (cx + eye_dx + eye_r, by + 2)], fill=(24, 14, 38, 255), width=brow_w)
        # Persuasive confident half-smile
        dr.arc([cx - int(head_r * 0.30), head_cy + int(head_r * 0.24), cx + int(head_r * 0.34), head_cy + int(head_r * 0.66)], start=12, end=155, fill=(28, 16, 44, 245), width=max(5, head_r // 16))
    elif emotion == "calm":
        dr.line([(cx - eye_dx - eye_r, by), (cx - eye_dx + eye_r, by - 2)], fill=(8, 32, 30, 255), width=brow_w)
        dr.line([(cx + eye_dx - eye_r, by - 2), (cx + eye_dx + eye_r, by)], fill=(8, 32, 30, 255), width=brow_w)
        # Calm composed subtle smile
        dr.arc([cx - int(head_r * 0.26), head_cy + int(head_r * 0.28), cx + int(head_r * 0.26), head_cy + int(head_r * 0.60)], start=18, end=162, fill=(8, 36, 34, 240), width=max(4, head_r // 18))
    elif emotion == "scared":
        # Wide-eyed startled horror brows & shocked open mouth
        dr.arc([cx - eye_dx - eye_r, by - 16, cx - eye_dx + eye_r, by + 10], start=200, end=340, fill=(22, 12, 16, 255), width=brow_w)
        dr.arc([cx + eye_dx - eye_r, by - 16, cx + eye_dx + eye_r, by + 10], start=200, end=340, fill=(22, 12, 16, 255), width=brow_w)
        dr.ellipse(
            [cx - int(head_r * 0.16), head_cy + int(head_r * 0.36), cx + int(head_r * 0.16), head_cy + int(head_r * 0.64)],
            fill=(22, 8, 12, 245),
            outline=(180, 140, 130, 160),
            width=3,
        )
    else:  # drained / overwhelmed
        dr.line([(cx - eye_dx - eye_r, by + 9), (cx - eye_dx + eye_r, by - 6)], fill=(22, 22, 28, 255), width=brow_w)
        dr.line([(cx + eye_dx - eye_r, by - 6), (cx + eye_dx + eye_r, by + 9)], fill=(22, 22, 28, 255), width=brow_w)
        dr.line([(cx - int(head_r * 0.22), head_cy + int(head_r * 0.50)), (cx + int(head_r * 0.22), head_cy + int(head_r * 0.46))], fill=(30, 26, 22, 235), width=max(4, head_r // 18))

    canvas.alpha_composite(layer)


def _draw_7seg_digit(dr: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, digit: str, fill: tuple[int, int, int, int], t: int = 10) -> None:
    """Draw a clean crisp 7-segment LED clock digit (zero text dependency, iconic at 168x94)."""
    segs_map = {
        "0": "abcedf", "1": "bc", "2": "abged", "3": "abgcd",
        "4": "fgbc", "5": "afgcd", "6": "afgecd", "7": "abc", "8": "abcdefg", "9": "abfgcd",
    }
    active = segs_map.get(digit, "")
    hm = h // 2
    coords = {
        "a": [x + t, y, x + w - t, y + t],
        "b": [x + w - t, y + t, x + w, y + hm - t // 2],
        "c": [x + w - t, y + hm + t // 2, x + w, y + h - t],
        "d": [x + t, y + h - t, x + w - t, y + h],
        "e": [x, y + hm + t // 2, x + t, y + h - t],
        "f": [x, y + t, x + t, y + hm - t // 2],
        "g": [x + t, y + hm - t // 2, x + w - t, y + hm + t // 2],
    }
    for k, box in coords.items():
        if k in active:
            dr.rounded_rectangle(box, radius=max(2, t // 3), fill=fill)


def _render_semantic_base_scene(concept: dict[str, Any]) -> Image.Image:
    """Render a semantic, theme-faithful 1280x720 base scene (NO text) adapted to `scene_world` & visual architecture."""
    W, H = THUMB_WIDTH, THUMB_HEIGHT
    arch = str(concept.get("arquitectura_visual") or "focal_left_object_right")
    sem = concept.get("semantic_art_direction") or {}
    world = str(concept.get("scene_world") or sem.get("scene_world") or "focus_desk_timer")
    accent_rgb = _hex_to_rgb(concept.get("accent_hex") or "#FFD400")
    sec_rgb = _hex_to_rgb(concept.get("secondary_hex") or "#00F5D4")
    bg_rgb = tuple(sem.get("bg_rgb") or (7, 11, 20))
    atm_rgb = tuple(sem.get("atmosphere_rgb") or (22, 42, 68))
    roles = list(concept.get("personajes") or ["EL_HOY"])

    canvas = Image.new("RGBA", (W, H), (*bg_rgb[:3], 255))

    # ==================== WORLD 1: TERROR / HALLOWEEN ====================
    if world == "haunted_mist_corridor":
        if arch == "focal_left_object_right":
            bg = Image.new("RGBA", (W, H), (8, 6, 10, 255))
            bd = ImageDraw.Draw(bg)
            # Cold eerie moonlit doorway shaft on right + ominous blood-crimson lower glow
            bd.polygon([(700, 120), (1140, 120), (1240, 720), (580, 720)], fill=(38, 52, 58, 120))
            bd.ellipse([640, 180, 1180, 680], fill=(168, 22, 34, 96))
            bd.ellipse([-80, 120, 560, 680], fill=(56, 72, 82, 72))
            bg = bg.filter(ImageFilter.GaussianBlur(54))
            canvas.alpha_composite(bg)

            # Ajar ominous doorway / shadowy corridor threshold on right-lower foreground
            door = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dd = ImageDraw.Draw(door)
            # Door frame & glowing foggy crack
            dd.rectangle([760, 210, 1075, 685], fill=(14, 10, 14, 240), outline=(62, 46, 52, 220), width=5)
            dd.polygon([(835, 225), (1055, 225), (1055, 675), (795, 675)], fill=(36, 48, 54, 190))
            # Creeping elongated shadow silhouette & faint glowing eyes inside the ajar door!
            dd.ellipse([898, 330, 982, 422], fill=(8, 6, 10, 245))
            dd.polygon([(855, 675), (892, 412), (988, 412), (1030, 675)], fill=(8, 6, 10, 245))
            dd.ellipse([918, 368, 932, 378], fill=(246, 62, 54, 240))
            dd.ellipse([948, 368, 962, 378], fill=(246, 62, 54, 240))
            # Half-opened wooden door leaf with harsh red/moon edge
            dd.polygon([(760, 210), (848, 240), (848, 650), (760, 685)], fill=(26, 18, 20, 255), outline=(140, 38, 42, 180), width=3)
            canvas.alpha_composite(door)

            # Ground-hugging volumetric horror fog tendrils
            fog = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fog)
            for fx, fy, rx, ry, a in (
                (180, 640, 340, 110, 92), (560, 660, 420, 130, 110),
                (920, 635, 340, 120, 125), (780, 540, 260, 80, 68),
            ):
                fd.ellipse([fx - rx, fy - ry, fx + rx, fy + ry], fill=(166, 184, 180, a))
            canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(38)))

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=310, head_cy=285, head_r=118,
                emotion="scared", gaze_dx=14, gaze_dy=4, rim_rgb=(216, 42, 48),
            )

        elif arch == "diagonal_split_duel":
            # Left: Crimson haunted darkness vs Right: Pale eerie moonlit silence
            left_bg = Image.new("RGBA", (W, H), (16, 6, 10, 255))
            ld = ImageDraw.Draw(left_bg)
            ld.ellipse([-60, 160, 620, 720], fill=(184, 22, 34, 145))
            ld.ellipse([80, 520, 640, 760], fill=(232, 92, 24, 90))
            left_bg = left_bg.filter(ImageFilter.GaussianBlur(48))
            # Creepy claw scratch streaks in dark crimson background
            sc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            scd = ImageDraw.Draw(sc)
            for off in (-38, 0, 38):
                scd.line([(90 + off, 195), (210 + off, 430)], fill=(232, 54, 48, 135), width=6)
            left_bg.alpha_composite(sc.filter(ImageFilter.GaussianBlur(2)))

            right_bg = Image.new("RGBA", (W, H), (10, 16, 20, 255))
            rd = ImageDraw.Draw(right_bg)
            rd.ellipse([720, 120, 1260, 640], fill=(154, 188, 186, 98))
            rd.ellipse([860, 150, 1060, 350], fill=(232, 242, 238, 110))
            right_bg = right_bg.filter(ImageFilter.GaussianBlur(46))

            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).polygon([(680, 0), (W, 0), (W, H), (595, H)], fill=255)
            canvas = Image.composite(right_bg, left_bg, mask)

            slash = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(slash).line([(680, 0), (595, H)], fill=(224, 52, 44, 190), width=16)
            canvas.alpha_composite(slash.filter(ImageFilter.GaussianBlur(12)))
            ImageDraw.Draw(canvas).line([(680, 0), (595, H)], fill=(246, 226, 210, 220), width=4)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=315, head_cy=332, head_r=102,
                emotion="scared", gaze_dx=10, gaze_dy=0, rim_rgb=(220, 44, 48),
            )
            _draw_canonical_dressed_bust(
                canvas, role=roles[1] if len(roles) > 1 else "EL_HOY", cx=955, head_cy=332, head_r=102,
                emotion="tense", gaze_dx=-8, gaze_dy=0, rim_rgb=(184, 214, 208),
            )

        else:  # M3 Haunted Threshold & Jack-o-Lantern / Antique Amber Lantern Mist
            bg = Image.new("RGBA", (W, H), (8, 6, 10, 255))
            bd = ImageDraw.Draw(bg)
            bd.ellipse([480, 40, 1180, 680], fill=(224, 86, 22, 92))
            bd.ellipse([660, 140, 1140, 600], fill=(178, 24, 34, 88))
            bg = bg.filter(ImageFilter.GaussianBlur(58))
            canvas.alpha_composite(bg)

            hero_cx, hero_cy = 810, 320
            # Ghostly twisted branch / spectral moon halo behind hero
            halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            hd = ImageDraw.Draw(halo)
            hd.ellipse([hero_cx - 210, hero_cy - 210, hero_cx + 210, hero_cy + 210], fill=(238, 222, 196, 46))
            hd.ellipse([hero_cx - 250, hero_cy - 180, hero_cx + 250, hero_cy + 180], outline=(232, 106, 28, 120), width=4)
            canvas.alpha_composite(halo.filter(ImageFilter.GaussianBlur(8)))

            # Glowing carved Halloween jack-o-lantern silhouette in lower-mid right-center (away from clock!)
            pump = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            pd = ImageDraw.Draw(pump)
            px, py = 1045, 450
            pd.ellipse([px - 75, py - 58, px + 75, py + 58], fill=(192, 74, 14, 235), outline=(255, 166, 48, 220), width=3)
            pd.polygon([(px - 34, py - 18), (px - 10, py - 6), (px - 30, py + 4)], fill=(255, 228, 96, 245))
            pd.polygon([(px + 34, py - 18), (px + 10, py - 6), (px + 30, py + 4)], fill=(255, 228, 96, 245))
            pd.arc([px - 38, py + 4, px + 38, py + 38], start=10, end=170, fill=(255, 228, 96, 245), width=7)
            canvas.alpha_composite(pump)

            # Low spectral fog across bottom
            fog = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(fog).ellipse([-100, 560, 1380, 820], fill=(132, 148, 146, 95))
            canvas.alpha_composite(fog.filter(ImageFilter.GaussianBlur(42)))

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=hero_cx, head_cy=hero_cy, head_r=112,
                emotion="scared", gaze_dx=-8, gaze_dy=2, rim_rgb=(242, 108, 32),
            )

    # ==================== WORLD 2: DINERO / FINANZAS ====================
    elif world == "finance_vault_receipt":
        if arch == "focal_left_object_right":
            bg = Image.new("RGBA", (W, H), (6, 18, 14, 255))
            bd = ImageDraw.Draw(bg)
            bd.ellipse([-100, 120, 580, 700], fill=(20, 96, 68, 115))
            bd.ellipse([660, 220, 1220, 700], fill=(230, 180, 34, 96))
            bd.ellipse([780, 360, 1160, 680], fill=(217, 56, 58, 86))
            bg = bg.filter(ImageFilter.GaussianBlur(56))
            canvas.alpha_composite(bg)

            # Crisp illuminated thermal receipt + metallic credit card + gold coin stack on right!
            rec = Image.new("RGBA", (225, 340), (0, 0, 0, 0))
            rd = ImageDraw.Draw(rec)
            rd.rounded_rectangle([8, 8, 216, 330], radius=10, fill=(248, 244, 234, 248), outline=(218, 206, 184, 255), width=3)
            # Red alert header band & itemized bars (zero text!)
            rd.rectangle([26, 30, 198, 56], fill=(217, 56, 58, 235))
            for idx_r in range(5):
                yy_r = 82 + idx_r * 34
                rd.rounded_rectangle([26, yy_r, 132, yy_r + 14], radius=4, fill=(72, 82, 78, 195))
                rd.rounded_rectangle([148, yy_r, 198, yy_r + 14], radius=4, fill=(217, 56, 58, 225) if idx_r == 4 else (42, 52, 48, 210))
            # Barcode strip at bottom
            for bx_i in range(28, 196, 9):
                bw_i = 4 if (bx_i % 18 == 0) else 2
                rd.rectangle([bx_i, 266, bx_i + bw_i, 308], fill=(30, 36, 34, 230))
            rec_rot = rec.rotate(-8, resample=Image.Resampling.BICUBIC, expand=True)
            canvas.alpha_composite(rec_rot, (790, 295))

            # Floating gold credit card intersecting receipt
            card = Image.new("RGBA", (220, 136), (0, 0, 0, 0))
            cd = ImageDraw.Draw(card)
            cd.rounded_rectangle([0, 0, 219, 135], radius=16, fill=(24, 34, 30, 252), outline=(236, 188, 52, 245), width=4)
            cd.rounded_rectangle([24, 34, 62, 64], radius=6, fill=(240, 192, 58, 245))
            cd.rounded_rectangle([24, 86, 190, 98], radius=4, fill=(236, 188, 52, 165))
            cd.ellipse([156, 26, 188, 58], fill=(217, 56, 58, 220))
            cd.ellipse([174, 26, 206, 58], fill=(242, 180, 40, 220))
            card_rot = card.rotate(14, resample=Image.Resampling.BICUBIC, expand=True)
            canvas.alpha_composite(card_rot, (675, 425))

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=315, head_cy=276, head_r=118,
                emotion="tense", gaze_dx=14, gaze_dy=6, rim_rgb=(236, 188, 52),
            )

        elif arch == "diagonal_split_duel":
            # Left: Red impulse spending deficit vs Right: Deep emerald & bullion gold control
            left_bg = Image.new("RGBA", (W, H), (28, 8, 12, 255))
            ld = ImageDraw.Draw(left_bg)
            ld.ellipse([-80, 140, 620, 720], fill=(217, 46, 54, 135))
            left_bg = left_bg.filter(ImageFilter.GaussianBlur(48))
            tags = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(tags)
            for rx, ry, rw, rh in ((52, 215, 138, 66), (420, 240, 148, 70), (74, 365, 126, 58)):
                td.rounded_rectangle([rx, ry, rx + rw, ry + rh], radius=10, fill=(248, 240, 232, 165), outline=(232, 64, 64, 210), width=3)
                td.rectangle([rx + 14, ry + 18, rx + rw - 18, ry + 30], fill=(217, 56, 58, 205))
            left_bg.alpha_composite(tags.filter(ImageFilter.GaussianBlur(1)))

            right_bg = Image.new("RGBA", (W, H), (6, 24, 18, 255))
            rd = ImageDraw.Draw(right_bg)
            rd.ellipse([680, 140, 1280, 700], fill=(230, 180, 34, 108))
            right_bg = right_bg.filter(ImageFilter.GaussianBlur(52))
            # Architectural ascending golden ledger lines
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gld = ImageDraw.Draw(gl)
            for gy_l in range(220, 680, 68):
                gld.line([(720, gy_l), (1240, gy_l)], fill=(236, 188, 52, 48), width=2)
            gld.line([(740, 610), (910, 490), (1040, 520), (1210, 290)], fill=(242, 196, 62, 180), width=6)
            right_bg.alpha_composite(gl)

            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).polygon([(685, 0), (W, 0), (W, H), (595, H)], fill=255)
            canvas = Image.composite(right_bg, left_bg, mask)

            slash = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(slash).line([(685, 0), (595, H)], fill=(236, 188, 52, 200), width=16)
            canvas.alpha_composite(slash.filter(ImageFilter.GaussianBlur(10)))
            ImageDraw.Draw(canvas).line([(685, 0), (595, H)], fill=(255, 248, 224, 240), width=5)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=315, head_cy=330, head_r=102,
                emotion="smirk", gaze_dx=8, gaze_dy=0, rim_rgb=(232, 64, 64),
            )
            _draw_canonical_dressed_bust(
                canvas, role=roles[1] if len(roles) > 1 else "EL_HOY", cx=955, head_cy=330, head_r=102,
                emotion="calm", gaze_dx=0, gaze_dy=0, rim_rgb=(236, 188, 52),
            )

        else:  # M3 Orbiting thermal receipts & red price tags around hero in emerald vault
            bg = Image.new("RGBA", (W, H), (6, 18, 14, 255))
            bd = ImageDraw.Draw(bg)
            bd.ellipse([480, 60, 1180, 680], fill=(22, 96, 68, 110))
            bd.ellipse([600, 120, 1080, 560], fill=(230, 180, 34, 88))
            bg = bg.filter(ImageFilter.GaussianBlur(58))
            canvas.alpha_composite(bg)

            hero_cx, hero_cy = 815, 315
            # Orbiting paper receipts & gold rings
            sl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for sx, sy, sw, sh, ang, accent in (
                (545, 130, 108, 142, -16, (217, 56, 58)),
                (985, 110, 112, 146, 14, (230, 180, 34)),
                (995, 340, 118, 76, -12, (230, 180, 34)),
                (530, 375, 112, 74, 10, (217, 56, 58)),
            ):
                rc = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
                rcd = ImageDraw.Draw(rc)
                rcd.rounded_rectangle([0, 0, sw - 1, sh - 1], radius=8, fill=(246, 240, 228, 215), outline=(*accent, 235), width=3)
                rcd.rectangle([12, 16, sw - 14, 30], fill=(*accent, 220))
                rcd.rectangle([12, 44, sw - 26, 54], fill=(60, 68, 64, 175))
                if sh > 100:
                    rcd.rectangle([12, 68, sw - 20, 78], fill=(60, 68, 64, 155))
                    rcd.rectangle([12, 92, sw - 34, 102], fill=(*accent, 195))
                sl.alpha_composite(rc.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True), (sx, sy))
            canvas.alpha_composite(sl)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=hero_cx, head_cy=hero_cy, head_r=112,
                emotion="drained", gaze_dx=0, gaze_dy=2, rim_rgb=(236, 188, 52),
            )

    # ==================== WORLD 3: MADRUGADA / INSOMNIO / 3 AM ====================
    elif world == "midnight_clock_vs_dawn":
        if arch == "focal_left_object_right":
            bg = Image.new("RGBA", (W, H), (6, 9, 24, 255))
            bd = ImageDraw.Draw(bg)
            bd.ellipse([-80, 100, 580, 680], fill=(38, 66, 148, 120))
            bd.ellipse([660, 260, 1220, 720], fill=(255, 69, 58, 108))
            bg = bg.filter(ImageFilter.GaussianBlur(56))
            canvas.alpha_composite(bg)

            # Iconic bedside red LED digital alarm clock showing "03:00" on right!
            clk = Image.new("RGBA", (360, 175), (0, 0, 0, 0))
            cd = ImageDraw.Draw(clk)
            cd.rounded_rectangle([8, 8, 352, 167], radius=24, fill=(14, 14, 24, 250), outline=(88, 96, 134, 220), width=4)
            cd.rounded_rectangle([22, 22, 338, 153], radius=14, fill=(8, 8, 14, 255))
            led_glow = Image.new("RGBA", (360, 175), (0, 0, 0, 0))
            lgd = ImageDraw.Draw(led_glow)
            for digit, dx in (("0", 42), ("3", 112), ("0", 202), ("0", 272)):
                _draw_7seg_digit(lgd, dx, 42, 54, 92, digit, (255, 76, 58, 255), t=10)
            lgd.ellipse([178, 66, 190, 78], fill=(255, 92, 68, 255))
            lgd.ellipse([178, 102, 190, 114], fill=(255, 92, 68, 255))
            clk.alpha_composite(led_glow.filter(ImageFilter.GaussianBlur(10)))
            clk.alpha_composite(led_glow)
            clk_rot = clk.rotate(-6, resample=Image.Resampling.BICUBIC, expand=True)
            canvas.alpha_composite(clk_rot, (695, 370))

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=315, head_cy=276, head_r=118,
                emotion="smirk", gaze_dx=14, gaze_dy=6, rim_rgb=(255, 86, 62),
            )

        elif arch == "diagonal_split_duel":
            # Left: 3 AM warm-red-indigo midnight euphoria vs Right: 7 AM cold ice-blue window blinds reality!
            left_bg = Image.new("RGBA", (W, H), (8, 10, 30, 255))
            ld = ImageDraw.Draw(left_bg)
            ld.ellipse([-60, 160, 620, 720], fill=(255, 82, 56, 118))
            ld.ellipse([120, 120, 560, 480], fill=(74, 88, 210, 96))
            left_bg = left_bg.filter(ImageFilter.GaussianBlur(48))
            # Faint 03:00 LED glow in upper-left background
            led_bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            lbd = ImageDraw.Draw(led_bg)
            _draw_7seg_digit(lbd, 84, 215, 44, 72, "0", (255, 88, 64, 145), t=8)
            _draw_7seg_digit(lbd, 142, 215, 44, 72, "3", (255, 88, 64, 145), t=8)
            left_bg.alpha_composite(led_bg.filter(ImageFilter.GaussianBlur(3)))

            right_bg = Image.new("RGBA", (W, H), (22, 42, 64, 255))
            rd = ImageDraw.Draw(right_bg)
            rd.ellipse([700, 110, 1260, 660], fill=(168, 216, 248, 128))
            right_bg = right_bg.filter(ImageFilter.GaussianBlur(48))
            # Cold 7 AM horizontal Venetian blind daylight slats across right background
            slats = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            sld = ImageDraw.Draw(slats)
            for sy_b in range(180, 690, 44):
                sld.rectangle([620, sy_b, W, sy_b + 18], fill=(196, 232, 255, 48))
            right_bg.alpha_composite(slats.filter(ImageFilter.GaussianBlur(2)))

            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).polygon([(685, 0), (W, 0), (W, H), (595, H)], fill=255)
            canvas = Image.composite(right_bg, left_bg, mask)

            slash = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(slash).line([(685, 0), (595, H)], fill=(125, 211, 252, 210), width=16)
            canvas.alpha_composite(slash.filter(ImageFilter.GaussianBlur(10)))
            ImageDraw.Draw(canvas).line([(685, 0), (595, H)], fill=(244, 252, 255, 240), width=5)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=315, head_cy=330, head_r=102,
                emotion="smirk", gaze_dx=8, gaze_dy=0, rim_rgb=(255, 102, 58),
            )
            _draw_canonical_dressed_bust(
                canvas, role=roles[1] if len(roles) > 1 else "EL_HOY", cx=955, head_cy=330, head_r=102,
                emotion="drained", gaze_dx=0, gaze_dy=2, rim_rgb=(142, 214, 255),
            )

        else:  # M3 Midnight Insomnia Orbiting Clock Dial
            bg = Image.new("RGBA", (W, H), (6, 9, 24, 255))
            bd = ImageDraw.Draw(bg)
            bd.ellipse([480, 60, 1180, 680], fill=(42, 74, 168, 106))
            bd.ellipse([660, 140, 1100, 560], fill=(255, 78, 58, 72))
            bg = bg.filter(ImageFilter.GaussianBlur(60))
            canvas.alpha_composite(bg)

            hero_cx, hero_cy = 810, 315
            # Giant luminous clock face arcs & ticks behind hero
            dial = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            dd = ImageDraw.Draw(dial)
            dd.ellipse([hero_cx - 245, hero_cy - 245, hero_cx + 245, hero_cy + 245], outline=(125, 186, 255, 130), width=5)
            dd.ellipse([hero_cx - 210, hero_cy - 210, hero_cx + 210, hero_cy + 210], outline=(255, 92, 68, 105), width=3)
            for h_i in range(12):
                ang_r = math.radians(h_i * 30 - 90)
                x0 = int(hero_cx + math.cos(ang_r) * 218)
                y0 = int(hero_cy + math.sin(ang_r) * 218)
                x1 = int(hero_cx + math.cos(ang_r) * 242)
                y1 = int(hero_cy + math.sin(ang_r) * 242)
                dd.line([(x0, y0), (x1, y1)], fill=(255, 92, 68, 220) if h_i in (0, 3) else (168, 212, 255, 165), width=6 if h_i in (0, 3) else 3)
            canvas.alpha_composite(dial)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=hero_cx, head_cy=hero_cy, head_r=112,
                emotion="drained", gaze_dx=0, gaze_dy=2, rim_rgb=(125, 211, 252),
            )

    # ==================== WORLD 4: PSICOLOGÍA / PERFECCIONISMO ====================
    elif world == "editorial_blank_page_tension":
        if arch == "focal_left_object_right":
            # Crisp editorial charcoal gallery with overhead white spotlight + glaring blank paper with red-ink X!
            bg = Image.new("RGBA", (W, H), (18, 20, 26, 255))
            bd = ImageDraw.Draw(bg)
            # Overhead museum spotlight cone
            bd.polygon([(200, 0), (500, 0), (620, 720), (40, 720)], fill=(228, 232, 240, 44))
            bd.ellipse([660, 210, 1220, 690], fill=(230, 57, 70, 72))
            bg = bg.filter(ImageFilter.GaussianBlur(52))
            canvas.alpha_composite(bg)

            # Tilted brightly illuminated white blank page with surgical red-ink X cross-outs!
            page = Image.new("RGBA", (250, 325), (0, 0, 0, 0))
            pd = ImageDraw.Draw(page)
            pd.rounded_rectangle([8, 8, 240, 316], radius=6, fill=(248, 246, 240, 252), outline=(196, 192, 184, 255), width=3)
            # Faint draft lines + bold red editorial strike-through & red X
            for ly_p in range(62, 250, 34):
                pd.line([(34, ly_p), (212, ly_p)], fill=(182, 186, 194, 180), width=5)
            pd.line([(42, 76), (204, 242)], fill=(230, 57, 70, 235), width=14)
            pd.line([(204, 76), (42, 242)], fill=(230, 57, 70, 235), width=14)
            pd.ellipse([28, 256, 76, 294], outline=(230, 57, 70, 225), width=6)
            page_rot = page.rotate(-9, resample=Image.Resampling.BICUBIC, expand=True)
            canvas.alpha_composite(page_rot, (755, 310))

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=315, head_cy=276, head_r=118,
                emotion="tense", gaze_dx=14, gaze_dy=6, rim_rgb=(230, 57, 70),
            )

        elif arch == "diagonal_split_duel":
            # Left: Rigid crimson-charcoal red-ink paralysis vs Right: Clean calm ivory-slate action!
            left_bg = Image.new("RGBA", (W, H), (24, 16, 20, 255))
            ld = ImageDraw.Draw(left_bg)
            ld.ellipse([-60, 160, 620, 720], fill=(230, 57, 70, 108))
            left_bg = left_bg.filter(ImageFilter.GaussianBlur(48))
            # Crossed-out editorial red marks in left backdrop
            xm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            xmd = ImageDraw.Draw(xm)
            for bx, by in ((84, 225), (435, 250), (96, 385)):
                xmd.rectangle([bx, by, bx + 98, by + 116], fill=(242, 238, 232, 110), outline=(230, 57, 70, 190), width=3)
                xmd.line([(bx + 16, by + 18), (bx + 82, by + 98)], fill=(230, 57, 70, 215), width=6)
                xmd.line([(bx + 82, by + 18), (bx + 16, by + 98)], fill=(230, 57, 70, 215), width=6)
            left_bg.alpha_composite(xm.filter(ImageFilter.GaussianBlur(1)))

            right_bg = Image.new("RGBA", (W, H), (20, 28, 32, 255))
            rd = ImageDraw.Draw(right_bg)
            rd.ellipse([700, 140, 1260, 680], fill=(224, 238, 234, 86))
            right_bg = right_bg.filter(ImageFilter.GaussianBlur(52))
            # Single clean started white page on right
            sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            spd = ImageDraw.Draw(sp)
            spd.rounded_rectangle([1070, 235, 1215, 415], radius=8, fill=(248, 246, 240, 185), outline=(0, 224, 198, 215), width=3)
            for ly_s in (272, 302, 332):
                spd.line([(1094, ly_s), (1188, ly_s)], fill=(22, 36, 38, 185), width=5)
            spd.line([(1098, 368), (1120, 390), (1166, 344)], fill=(0, 214, 184, 235), width=7)
            right_bg.alpha_composite(sp)

            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).polygon([(685, 0), (W, 0), (W, H), (595, H)], fill=255)
            canvas = Image.composite(right_bg, left_bg, mask)

            ImageDraw.Draw(canvas).line([(685, 0), (595, H)], fill=(244, 241, 234, 235), width=5)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=315, head_cy=330, head_r=102,
                emotion="tense", gaze_dx=8, gaze_dy=0, rim_rgb=(230, 57, 70),
            )
            _draw_canonical_dressed_bust(
                canvas, role=roles[1] if len(roles) > 1 else "EL_HOY", cx=955, head_cy=330, head_r=102,
                emotion="calm", gaze_dx=0, gaze_dy=0, rim_rgb=(244, 241, 234),
            )

        else:  # M3 Gallery overhead spotlight + crisp paper sheets & red editorial brackets
            bg = Image.new("RGBA", (W, H), (16, 18, 24, 255))
            bd = ImageDraw.Draw(bg)
            bd.polygon([(620, 0), (1020, 0), (1180, 720), (460, 720)], fill=(238, 236, 230, 48))
            bd.ellipse([600, 140, 1080, 560], fill=(230, 57, 70, 52))
            bg = bg.filter(ImageFilter.GaussianBlur(54))
            canvas.alpha_composite(bg)

            hero_cx, hero_cy = 815, 315
            # Crisp red-ink editorial framing brackets + floating white draft pages around hero (ZERO neon tabs!)
            ed = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            edd = ImageDraw.Draw(ed)
            # Corner crop brackets framing hero's head
            for bx, by, dx, dy in (
                (hero_cx - 210, hero_cy - 175, 42, 42),
                (hero_cx + 210, hero_cy - 175, -42, 42),
                (hero_cx - 210, hero_cy + 175, 42, -42),
                (hero_cx + 210, hero_cy + 175, -42, -42),
            ):
                edd.line([(bx, by), (bx + dx, by)], fill=(230, 57, 70, 225), width=6)
                edd.line([(bx, by), (bx, by + dy)], fill=(230, 57, 70, 225), width=6)
            for sx, sy, ang in ((555, 130, -14), (1010, 150, 15), (995, 355, -10)):
                pg = Image.new("RGBA", (96, 124), (0, 0, 0, 0))
                pgd = ImageDraw.Draw(pg)
                pgd.rounded_rectangle([0, 0, 95, 123], radius=5, fill=(246, 243, 236, 200), outline=(180, 178, 174, 210), width=2)
                pgd.line([(16, 26), (78, 96)], fill=(230, 57, 70, 215), width=6)
                pgd.line([(78, 26), (16, 96)], fill=(230, 57, 70, 215), width=6)
                ed.alpha_composite(pg.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True), (sx, sy))
            canvas.alpha_composite(ed)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=hero_cx, head_cy=hero_cy, head_r=112,
                emotion="drained", gaze_dx=0, gaze_dy=2, rim_rgb=(244, 241, 234),
            )

    # ==================== WORLD 5: CIENCIA / BLUEPRINT LAB ====================
    elif world == "science_blueprint_lab":
        bg = Image.new("RGBA", (W, H), (6, 17, 29, 255))
        bd = ImageDraw.Draw(bg)
        bd.ellipse([540, 120, 1220, 680], fill=(34, 211, 238, 86))
        bd.ellipse([-80, 120, 580, 680], fill=(251, 191, 36, 62))
        bg = bg.filter(ImageFilter.GaussianBlur(54))
        canvas.alpha_composite(bg)
        # Technical drafting grid
        grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(grid)
        for gx in range(40, W, 64):
            gd.line([(gx, 0), (gx, H)], fill=(34, 211, 238, 26), width=1)
        for gy in range(40, H, 64):
            gd.line([(0, gy), (W, gy)], fill=(34, 211, 238, 26), width=1)
        canvas.alpha_composite(grid)

        if arch == "diagonal_split_duel":
            ImageDraw.Draw(canvas).line([(685, 0), (595, H)], fill=(34, 211, 238, 225), width=5)
            _draw_canonical_dressed_bust(canvas, role=roles[0], cx=315, head_cy=330, head_r=102, emotion="tense", gaze_dx=8, gaze_dy=0, rim_rgb=(251, 191, 36))
            _draw_canonical_dressed_bust(canvas, role=roles[1] if len(roles) > 1 else "EL_HOY", cx=955, head_cy=330, head_r=102, emotion="calm", gaze_dx=0, gaze_dy=0, rim_rgb=(34, 211, 238))
        elif arch == "center_hero_orbit":
            hero_cx, hero_cy = 815, 315
            orb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(orb)
            od.ellipse([hero_cx - 240, hero_cy - 240, hero_cx + 240, hero_cy + 240], outline=(34, 211, 238, 130), width=3)
            od.ellipse([hero_cx - 180, hero_cy - 180, hero_cx + 180, hero_cy + 180], outline=(251, 191, 36, 110), width=2)
            canvas.alpha_composite(orb)
            _draw_canonical_dressed_bust(canvas, role=roles[0], cx=hero_cx, head_cy=hero_cy, head_r=112, emotion="calm", gaze_dx=0, gaze_dy=0, rim_rgb=(34, 211, 238))
        else:
            # Optical prism + cyan beam on right
            pr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            prd = ImageDraw.Draw(pr)
            prd.polygon([(890, 290), (1055, 560), (725, 560)], fill=(34, 211, 238, 65), outline=(170, 245, 255, 225), width=5)
            prd.line([(610, 440), (815, 440)], fill=(255, 255, 255, 215), width=7)
            prd.line([(965, 425), (1220, 355)], fill=(34, 211, 238, 210), width=7)
            prd.line([(965, 445), (1220, 480)], fill=(251, 191, 36, 200), width=7)
            canvas.alpha_composite(pr)
            _draw_canonical_dressed_bust(canvas, role=roles[0], cx=315, head_cy=276, head_r=118, emotion="tense", gaze_dx=14, gaze_dy=4, rim_rgb=(34, 211, 238))

    # ==================== WORLD 6: MOTIVACIÓN / MONOLITH FORGE OR CUSTOM ====================
    elif world in ("monolith_forge_discipline", "custom_editorial_stage"):
        bg = Image.new("RGBA", (W, H), (*bg_rgb[:3], 255))
        bd = ImageDraw.Draw(bg)
        bd.polygon([(520, 0), (1040, 0), (1260, 720), (340, 720)], fill=(*accent_rgb[:3], 64))
        bd.ellipse([-80, 140, 580, 700], fill=(*atm_rgb[:3], 125))
        bg = bg.filter(ImageFilter.GaussianBlur(54))
        canvas.alpha_composite(bg)

        if arch == "diagonal_split_duel":
            ImageDraw.Draw(canvas).line([(685, 0), (595, H)], fill=(*accent_rgb[:3], 235), width=6)
            _draw_canonical_dressed_bust(canvas, role=roles[0], cx=315, head_cy=330, head_r=102, emotion="drained", gaze_dx=8, gaze_dy=0, rim_rgb=sec_rgb)
            _draw_canonical_dressed_bust(canvas, role=roles[1] if len(roles) > 1 else "EL_HOY", cx=955, head_cy=330, head_r=102, emotion="calm", gaze_dx=0, gaze_dy=0, rim_rgb=accent_rgb)
        elif arch == "center_hero_orbit":
            hero_cx, hero_cy = 815, 315
            _draw_canonical_dressed_bust(canvas, role=roles[0], cx=hero_cx, head_cy=hero_cy, head_r=112, emotion="calm", gaze_dx=0, gaze_dy=0, rim_rgb=accent_rgb)
        else:
            # Architectural monolith steps on right
            mono = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            md = ImageDraw.Draw(mono)
            md.rectangle([760, 495, 920, 680], fill=(32, 36, 44, 240), outline=(*accent_rgb[:3], 185), width=3)
            md.rectangle([865, 415, 1025, 680], fill=(38, 42, 52, 245), outline=(*accent_rgb[:3], 215), width=3)
            md.rectangle([970, 335, 1130, 680], fill=(44, 48, 60, 250), outline=(*accent_rgb[:3], 240), width=4)
            canvas.alpha_composite(mono)
            _draw_canonical_dressed_bust(canvas, role=roles[0], cx=315, head_cy=276, head_r=118, emotion="tense", gaze_dx=14, gaze_dy=4, rim_rgb=accent_rgb)

    # ==================== WORLD 7: HÁBITOS / PRODUCTIVIDAD (FOCUS DESK TIMER) ====================
    else:
        if arch == "focal_left_object_right":
            bg = Image.new("RGBA", (W, H), (7, 11, 20, 255))
            bd = ImageDraw.Draw(bg)
            bd.rectangle([0, 560, W, H], fill=(12, 18, 30, 255))
            bd.ellipse([-140, 80, 620, 740], fill=(255, 180, 30, 58))
            bd.ellipse([660, 240, 1240, 740], fill=(157, 78, 221, 95))
            bd.ellipse([760, 320, 1180, 690], fill=(0, 245, 212, 72))
            bg = bg.filter(ImageFilter.GaussianBlur(58))
            canvas.alpha_composite(bg)

            arcs = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ad = ImageDraw.Draw(arcs)
            for offset, col in ((-30, (157, 78, 221, 175)), (0, (0, 245, 212, 195)), (34, (255, 212, 0, 140))):
                ad.arc([340, 270 + offset, 960, 640 + offset], start=198, end=338, fill=col, width=7)
            canvas.alpha_composite(arcs.filter(ImageFilter.GaussianBlur(8)))
            canvas.alpha_composite(arcs)

            phone = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(phone).ellipse([725, 310, 1055, 680], fill=(157, 78, 221, 105))
            canvas.alpha_composite(phone.filter(ImageFilter.GaussianBlur(40)))

            ph_card = Image.new("RGBA", (220, 355), (0, 0, 0, 0))
            cd = ImageDraw.Draw(ph_card)
            cd.rounded_rectangle([0, 0, 219, 354], radius=30, fill=(24, 30, 44, 255), outline=(140, 190, 255, 235), width=5)
            cd.rounded_rectangle([14, 18, 205, 336], radius=20, fill=(20, 28, 56, 255))
            for ny, bar_col in ((44, (239, 68, 68, 235)), (108, (157, 78, 221, 235)), (172, (0, 245, 212, 235)), (236, (255, 212, 0, 220))):
                cd.rounded_rectangle([28, ny, 190, ny + 44], radius=12, fill=(38, 48, 78, 240))
                cd.ellipse([38, ny + 10, 62, ny + 34], fill=bar_col)
                cd.rounded_rectangle([74, ny + 14, 176, ny + 28], radius=6, fill=(195, 215, 255, 210))
            canvas.alpha_composite(ph_card.rotate(-12, resample=Image.Resampling.BICUBIC, expand=True), (760, 320))

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=315, head_cy=272, head_r=118,
                emotion="tense", gaze_dx=14, gaze_dy=6, rim_rgb=accent_rgb,
            )

        elif arch == "diagonal_split_duel":
            left_bg = Image.new("RGBA", (W, H), (24, 10, 42, 255))
            ld = ImageDraw.Draw(left_bg)
            ld.ellipse([-80, 140, 640, 740], fill=(157, 78, 221, 140))
            ld.ellipse([120, 240, 560, 640], fill=(239, 68, 68, 70))
            left_bg = left_bg.filter(ImageFilter.GaussianBlur(50))

            chaos = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            cd = ImageDraw.Draw(chaos)
            for rx, ry, rw, rh, col in (
                (46, 210, 150, 72, (190, 90, 255, 120)),
                (410, 225, 160, 76, (255, 110, 140, 110)),
                (72, 330, 130, 64, (255, 190, 60, 95)),
                (430, 355, 145, 68, (157, 78, 221, 130)),
            ):
                cd.rounded_rectangle([rx, ry, rx + rw, ry + rh], radius=14, fill=col, outline=(235, 195, 255, 160), width=2)
            left_bg.alpha_composite(chaos.filter(ImageFilter.GaussianBlur(2)))

            right_bg = Image.new("RGBA", (W, H), (5, 20, 26, 255))
            ImageDraw.Draw(right_bg).ellipse([660, 120, 1300, 720], fill=(0, 245, 212, 110))
            right_bg = right_bg.filter(ImageFilter.GaussianBlur(56))
            rl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            rld = ImageDraw.Draw(rl)
            rld.polygon([(830, 720), (1090, 720), (995, 185), (925, 185)], fill=(0, 245, 212, 36))
            rld.line([(960, 180), (960, 720)], fill=(0, 245, 212, 90), width=4)
            right_bg.alpha_composite(rl)

            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).polygon([(685, 0), (W, 0), (W, H), (595, H)], fill=255)
            canvas = Image.composite(right_bg, left_bg, mask)

            slash = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(slash).line([(685, 0), (595, H)], fill=(0, 245, 212, 190), width=18)
            canvas.alpha_composite(slash.filter(ImageFilter.GaussianBlur(12)))
            ImageDraw.Draw(canvas).line([(685, 0), (595, H)], fill=(235, 255, 252, 235), width=5)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0] if len(roles) >= 1 else "EL_MANANA", cx=315, head_cy=330, head_r=102,
                emotion="smirk", gaze_dx=8, gaze_dy=0, rim_rgb=(157, 78, 221),
            )
            _draw_canonical_dressed_bust(
                canvas, role=roles[1] if len(roles) >= 2 else "EL_HOY", cx=955, head_cy=330, head_r=102,
                emotion="calm", gaze_dx=0, gaze_dy=0, rim_rgb=(0, 245, 212),
            )

        else:
            bg = Image.new("RGBA", (W, H), (5, 8, 16, 255))
            bd = ImageDraw.Draw(bg)
            bd.ellipse([360, 30, 1180, 700], fill=(0, 140, 215, 78))
            bd.ellipse([540, 110, 1020, 560], fill=(255, 212, 0, 82))
            bg = bg.filter(ImageFilter.GaussianBlur(62))
            canvas.alpha_composite(bg)

            hero_cx, hero_cy = 805, 310
            orbit = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(orbit)
            for rx, ry, col in ((285, 190, (0, 245, 212, 115)), (340, 235, (157, 78, 221, 105)), (225, 148, (255, 212, 0, 110))):
                od.ellipse([hero_cx - rx, hero_cy - ry, hero_cx + rx, hero_cy + ry], outline=col, width=4)
            canvas.alpha_composite(orbit.filter(ImageFilter.GaussianBlur(3)))

            shards_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            for sx, sy, sw, sh, ang, col in (
                (525, 145, 130, 76, -16, (0, 245, 212)),
                (955, 112, 142, 80, 14, (157, 78, 221)),
                (998, 265, 136, 76, 18, (0, 245, 212)),
                (565, 365, 128, 72, -10, (255, 212, 0)),
                (965, 420, 124, 68, 11, (255, 130, 90)),
            ):
                card = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
                cd = ImageDraw.Draw(card)
                cd.rounded_rectangle([0, 0, sw - 1, sh - 1], radius=12, fill=(18, 28, 46, 178), outline=(*col, 225), width=3)
                cd.rectangle([3, 3, sw - 4, 20], fill=(*col, 75))
                for di in range(3):
                    cd.ellipse([10 + di * 11, 8, 17 + di * 11, 15], fill=(*col, 230))
                cd.rounded_rectangle([14, 30, sw - 22, 42], radius=4, fill=(210, 230, 255, 130))
                cd.rounded_rectangle([14, 50, sw - 44, 60], radius=4, fill=(*col, 140))
                shards_layer.alpha_composite(card.rotate(ang, resample=Image.Resampling.BICUBIC, expand=True), (sx, sy))
            canvas.alpha_composite(shards_layer)

            _draw_canonical_dressed_bust(
                canvas, role=roles[0], cx=hero_cx, head_cy=hero_cy, head_r=112,
                emotion="drained", gaze_dx=0, gaze_dy=2, rim_rgb=accent_rgb,
            )

    return _apply_cinematic_finish(canvas.convert("RGB"), grain_sigma=3.5, vignette=0.18)


def render_local_concept_preview_png(
    concept: dict[str, Any],
    output_path: str,
    episode_analysis: dict[str, Any] | None = None,
    typography_mode: str = "cinematic",
) -> dict[str, Any]:
    """Render a zero-credit 1280x720 studio art-direction preview adapted to semantic world & cinematic typography (NO watermarks)."""
    import tempfile

    base_rgb = _render_semantic_base_scene(concept)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    mode = str(typography_mode or "cinematic").strip().lower()
    if mode != "legacy":
        tmp_path = ""
        try:
            import thumbnail_typography_director as ttd

            with tempfile.NamedTemporaryFile(suffix="_f13_base.png", delete=False) as tf:
                tmp_path = tf.name
            base_rgb.save(tmp_path, format=THUMB_FORMAT)
            ep_ctx = dict(episode_analysis or {})
            if not ep_ctx:
                ep_ctx = {
                    "tema": str(concept.get("concepto") or concept.get("texto_opcional") or ""),
                    "emocion_dominante": str(concept.get("emocion") or ""),
                    "conflicto_central": str(concept.get("accion") or ""),
                }
            res = ttd.render_cinematic_thumbnail_png(
                base_image_path=tmp_path,
                concept=concept,
                episode_analysis=ep_ctx,
                output_path=output_path,
            )
            res["source_engine"] = "local_semantic_art_direction_preview"
            res["scene_world"] = str(concept.get("scene_world") or (concept.get("semantic_art_direction") or {}).get("scene_world") or "focus_desk_timer")
            res["typography_mode"] = "cinematic"
            res["pending_nano_banana"] = True
            return res
        except Exception:
            pass
        finally:
            if tmp_path and os.path.isfile(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    zone = str(concept.get("zona_texto") or "top_right")
    accent_rgb = _hex_to_rgb(concept.get("accent_hex") or "#FFD400")
    sec_rgb = _hex_to_rgb(concept.get("secondary_hex") or "#00F5D4")
    composed = _draw_supersampled_typography(
        base_rgb.convert("RGBA"),
        text=str(concept.get("texto_opcional") or ""),
        zone=zone,
        accent_rgb=accent_rgb,
        secondary_rgb=sec_rgb,
    )
    final_rgb = composed.convert("RGB")
    final_rgb.save(output_path, format=THUMB_FORMAT, optimize=True)
    return {
        "ok": True,
        "path": output_path,
        "width": final_rgb.width,
        "height": final_rgb.height,
        "format": THUMB_FORMAT,
        "size_bytes": os.path.getsize(output_path),
        "source_engine": "local_art_direction_preview",
        "typography_mode": "legacy",
        "pending_nano_banana": True,
    }


def compose_editorial_thumbnail_legacy_png(
    base_image_path: str,
    concept: dict[str, Any],
    output_path: str,
) -> dict[str, Any]:
    """Legacy fallback compositor: renders 1280x720 PNG using the original flat supersampled typography."""
    if not base_image_path or not os.path.isfile(base_image_path):
        raise FileNotFoundError(f"Imagen base no encontrada: {base_image_path}")
    zone = str(concept.get("zona_texto") or "top_right")
    accent_rgb = _hex_to_rgb(concept.get("accent_hex") or "#FFD400")
    sec_rgb = _hex_to_rgb(concept.get("secondary_hex") or "#00F5D4")

    with Image.open(base_image_path) as raw:
        im = ImageOps.exif_transpose(raw).convert("RGB")
        fitted = ImageOps.fit(im, (THUMB_WIDTH, THUMB_HEIGHT), method=Image.Resampling.LANCZOS, centering=(0.5, 0.22))
        fitted = ImageEnhance.Contrast(fitted).enhance(1.08)
        fitted = ImageEnhance.Color(fitted).enhance(1.06)
        fitted = _apply_cinematic_finish(fitted, grain_sigma=4.0, vignette=0.20)

    composed = _draw_supersampled_typography(
        fitted.convert("RGBA"),
        text=str(concept.get("texto_opcional") or ""),
        zone=zone,
        accent_rgb=accent_rgb,
        secondary_rgb=sec_rgb,
    )
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    final_rgb = composed.convert("RGB")
    final_rgb.save(output_path, format=THUMB_FORMAT, optimize=True)
    return {
        "ok": True,
        "path": output_path,
        "width": final_rgb.width,
        "height": final_rgb.height,
        "format": THUMB_FORMAT,
        "size_bytes": os.path.getsize(output_path),
        "source_engine": "nano_banana_2_1_editorial_legacy",
        "typography_mode": "legacy",
        "pending_nano_banana": False,
    }


def normalize_thumbnail_concept_aliases(concept: dict[str, Any]) -> dict[str, Any]:
    """Normalize JSON key aliases so art-direction & prompt instructions are never silently dropped."""
    c = dict(concept or {})
    style = str(c.get("style_profile") or c.get("estilo") or c.get("estilo_tipografico") or "").strip()
    if style:
        c["style_profile"] = style
        c.setdefault("estilo", style)
    prompt_en = str(c.get("nano_banana_prompt_en") or c.get("prompt_nano_banana") or c.get("prompt") or "").strip()
    if prompt_en:
        c["nano_banana_prompt_en"] = prompt_en
        c.setdefault("prompt_nano_banana", prompt_en)
    if bool(c.get("sin_texto")):
        c["texto_opcional"] = ""
    elif "texto_opcional" not in c and "texto_corto" in c:
        c["texto_opcional"] = str(c.get("texto_corto") or "").strip()
    return c


def compose_editorial_thumbnail_png(
    base_image_path: str,
    concept: dict[str, Any],
    output_path: str,
    episode_analysis: dict[str, Any] | None = None,
    typography_mode: str = "editorial_flat",
) -> dict[str, Any]:
    """Composite a base thumbnail image (1280x720) with modern flat editorial typography (default),
    0-word textless mode, or cinematic 3D typography when creatively justified.
    """
    if not base_image_path or not os.path.isfile(base_image_path):
        raise FileNotFoundError(f"Imagen base no encontrada: {base_image_path}")

    norm_concept = normalize_thumbnail_concept_aliases(concept)
    mode = str(typography_mode or "editorial_flat").strip().lower()
    if mode in ("editorial_flat", "flat_editorial", "flat", "modern"):
        import thumbnail_typography_director as ttd

        ep_ctx = dict(episode_analysis or {})
        if not ep_ctx:
            ep_ctx = {
                "tema": str(norm_concept.get("concepto") or norm_concept.get("texto_opcional") or ""),
                "emocion_dominante": str(norm_concept.get("emocion") or ""),
                "conflicto_central": str(norm_concept.get("accion") or ""),
            }
        res = ttd.render_flat_editorial_thumbnail_png(
            base_image_path=base_image_path,
            concept=norm_concept,
            episode_analysis=ep_ctx,
            output_path=output_path,
        )
        res["typography_mode"] = "editorial_flat"
        res["fallback_used"] = False
        return res

    if mode != "legacy":
        try:
            import thumbnail_typography_director as ttd

            ep_ctx = dict(episode_analysis or {})
            if not ep_ctx:
                ep_ctx = {
                    "tema": str(norm_concept.get("concepto") or norm_concept.get("texto_opcional") or ""),
                    "emocion_dominante": str(norm_concept.get("emocion") or ""),
                    "conflicto_central": str(norm_concept.get("accion") or ""),
                }
            res = ttd.render_cinematic_thumbnail_png(
                base_image_path=base_image_path,
                concept=norm_concept,
                episode_analysis=ep_ctx,
                output_path=output_path,
            )
            res["typography_mode"] = "cinematic"
            res["fallback_used"] = False
            return res
        except Exception as exc:
            legacy_res = compose_editorial_thumbnail_legacy_png(base_image_path, norm_concept, output_path)
            legacy_res["fallback_used"] = True
            legacy_res["fallback_reason"] = str(exc)
            return legacy_res

    return compose_editorial_thumbnail_legacy_png(base_image_path, norm_concept, output_path)


def recompose_existing_thumbnails_cinematic_f13(
    project_dir: str,
    raw_files_map: dict[str, str] | None = None,
    update_empaque: bool = False,
    use_copy_director: bool = False,
) -> dict[str, Any]:
    """Re-compose existing Nano Banana raw artworks with the Cinematic Typography Engine (0 external credits, preserves originals & never auto-publishes)."""
    import thumbnail_typography_director as ttd

    abs_dir = os.path.abspath(project_dir)
    emp_path = os.path.join(abs_dir, "empaque_seo.json")
    emp = _read_json(emp_path, {}) or {}
    analysis = emp.get("episode_thumbnail_analysis") or analyze_episode_for_thumbnails(abs_dir)
    copy_report: dict[str, Any] | None = None
    if use_copy_director:
        pack = generate_thumbnail_concepts(abs_dir, record_copy_registry=True)
        variants = list(pack["variantes"])
        analysis = pack["episode_analysis"]
        copy_report = pack.get("copy_director_report")
        # Preserve previous_png_file & raw_nano_banana_file references from empaque if present
        old_by_id = {str(v.get("id")): v for v in (emp.get("variantes_miniatura") or [])}
        for v in variants:
            old_v = old_by_id.get(str(v.get("id"))) or {}
            if old_v.get("png_file") and not v.get("png_file"):
                v["png_file"] = old_v["png_file"]
            if old_v.get("raw_nano_banana_file") and not v.get("raw_nano_banana_file"):
                v["raw_nano_banana_file"] = old_v["raw_nano_banana_file"]
    else:
        variants = list(emp.get("variantes_miniatura") or [])
        if not variants:
            pack = generate_thumbnail_concepts(abs_dir)
            variants = list(pack["variantes"])
            analysis = pack["episode_analysis"]
            copy_report = pack.get("copy_director_report")

    out_dir = os.path.join(abs_dir, "miniaturas_seo")
    raw_dir = os.path.join(out_dir, "_nano_banana_raw")
    os.makedirs(out_dir, exist_ok=True)
    ts_tag = datetime.now().strftime("%Y%m%d_%H%M%S")

    entries: list[dict[str, Any]] = []
    updated: list[dict[str, Any]] = []
    comparison_pairs: list[dict[str, Any]] = []

    for mv in variants:
        v = dict(mv)
        vid = str(v.get("id") or "")
        # Locate unmodified raw Nano Banana original strictly (never overwrite raw!)
        raw_abs = ""
        if raw_files_map and vid in raw_files_map:
            raw_abs = os.path.abspath(raw_files_map[vid])
        elif v.get("raw_nano_banana_file"):
            cand = os.path.join(abs_dir, str(v["raw_nano_banana_file"]).replace("/", os.sep))
            if os.path.isfile(cand):
                raw_abs = cand
        if not raw_abs and os.path.isdir(raw_dir):
            matches = sorted(
                [os.path.join(raw_dir, fn) for fn in os.listdir(raw_dir) if re.match(rf"^raw_{re.escape(vid)}(?:_|\.).*\.png$", fn, flags=re.I)],
                key=lambda p: os.path.getmtime(p),
                reverse=True,
            )
            if matches:
                raw_abs = matches[0]
        if not raw_abs or not os.path.isfile(raw_abs):
            raise FileNotFoundError(f"No se encontró la imagen original Nano Banana para {vid} en {raw_dir}")

        prev_png_rel = str(v.get("png_file") or "")
        prev_png_abs = os.path.join(abs_dir, prev_png_rel.replace("/", os.sep)) if prev_png_rel else ""

        final_name = f"miniatura_{vid}_cine_{ts_tag}.png"
        final_abs = os.path.join(out_dir, final_name)
        comp = compose_editorial_thumbnail_png(
            raw_abs,
            v,
            final_abs,
            episode_analysis=analysis,
            typography_mode="cinematic",
        )
        v["previous_png_file"] = prev_png_rel
        v["png_file"] = f"miniaturas_seo/{final_name}"
        v["raw_nano_banana_file"] = os.path.relpath(raw_abs, abs_dir).replace("\\", "/")
        v["png_exists"] = True
        v["width"] = comp["width"]
        v["height"] = comp["height"]
        v["format"] = comp["format"]
        v["size_bytes"] = comp["size_bytes"]
        v["source_engine"] = comp.get("source_engine", "nano_banana_2_1_cinematic_typography")
        v["typography_mode"] = comp.get("typography_mode", "cinematic")
        v["typography_plan"] = comp.get("typography_plan")
        v["typography_render_telemetry"] = comp.get("render_telemetry")
        v["pending_nano_banana"] = False
        v["external_credits_spent"] = 0

        entries.append({
            "variant_id": vid,
            "concept": v,
            "png_path": final_abs,
            "base_image_path": raw_abs,
            "typography_plan": comp.get("typography_plan") or {},
            "render_telemetry": comp.get("render_telemetry") or {},
        })
        if prev_png_abs and os.path.isfile(prev_png_abs):
            plan = comp.get("typography_plan") or {}
            comparison_pairs.append({
                "id": vid,
                "label": f"{v.get('texto_opcional', '')} · {plan.get('hybrid_style_label', '')}",
                "before_path": prev_png_abs,
                "after_path": final_abs,
            })
        updated.append(v)

    cinematic_suite = ttd.evaluate_cinematic_suite(entries, analysis)
    ev_by_id = {ev["variant_id"]: ev for ev in cinematic_suite["variants"]}
    for v in updated:
        ev = ev_by_id.get(v["id"], {})
        v["cinematic_evaluation"] = ev
        v["cinematic_score_1_100"] = ev.get("score_1_100")

    qa_doc = _read_json(os.path.join(abs_dir, "qa_report.json"), {}) or {}
    dur_sec = float(((qa_doc.get("technical") or {}).get("streams") or {}).get("duration_sec") or 244.0)
    mins, secs = divmod(int(round(dur_sec)), 60)
    mobile_rel = build_mobile_legibility_sheet(
        updated,
        abs_dir,
        output_rel=f"miniaturas_seo/preview_legibilidad_movil_cine_{ts_tag}.png",
        duration_label=f"{mins}:{secs:02d}",
    )
    ba_rel = f"miniaturas_seo/comparativa_antes_despues_cine_{ts_tag}.png"
    ba_abs = os.path.join(abs_dir, ba_rel.replace("/", os.sep))
    ba_written = ttd.build_before_after_comparison_sheet(comparison_pairs, ba_abs) if comparison_pairs else ""

    if update_empaque and os.path.isfile(emp_path):
        # Preserve existing selected_thumbnail_id & miniatura_final.png — NEVER auto-pick a winner!
        emp["cinematic_typography_proposals"] = updated
        emp["cinematic_suite_evaluation"] = cinematic_suite
        emp["cinematic_mobile_legibility_sheet"] = mobile_rel
        emp["cinematic_before_after_sheet"] = ba_rel if ba_written else ""
        emp["updated_at"] = _now_iso()
        media_tools.atomic_write_json(emp_path, emp, indent=2)

    return {
        "ok": True,
        "engine_version": ttd.ENGINE_VERSION,
        "external_credits_spent": 0,
        "winner_auto_selected": False,
        "copy_director_report": copy_report,
        "variantes_cinematicas": updated,
        "cinematic_suite_evaluation": cinematic_suite,
        "mobile_legibility_sheet": mobile_rel,
        "before_after_sheet": ba_rel if ba_written else "",
    }


def _wrap_feed_title(text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, max_w: int, max_lines: int = 2) -> list[str]:
    words = [w for w in str(text or "").split() if w]
    if not words:
        return ["(Sin título definido)"]
    dummy = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        bw = dummy.textbbox((0, 0), cand, font=font)[2]
        if bw <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                break
    if cur:
        rem_idx = sum(len(l.split()) for l in lines)
        tail = " ".join(words[rem_idx:])
        while tail and dummy.textbbox((0, 0), tail, font=font)[2] > max_w and len(tail) > 4:
            tail = tail[:-2].rstrip() + "…"
        lines.append(tail)
    return lines[:max_lines]


def build_mobile_legibility_sheet(
    variants: list[dict[str, Any]],
    project_dir: str,
    output_rel: str = "miniaturas_seo/preview_legibilidad_movil.png",
    duration_label: str = "4:04",
    default_title: str = "",
    channel_name: str = "REINICIA",
) -> str:
    """Create a realistic YouTube Mobile Feed contact sheet in BOTH Dark Mode & Light Mode with paired video titles + Compact 168x94."""
    abs_dir = os.path.abspath(project_dir)
    out_abs = os.path.join(abs_dir, output_rel.replace("/", os.sep))
    valid_rows = []
    for mv in variants:
        rel_p = str(mv.get("png_file") or "")
        fp = os.path.join(abs_dir, rel_p.replace("/", os.sep)) if rel_p else ""
        if fp and os.path.isfile(fp):
            valid_rows.append((mv, fp))
    if not valid_rows:
        return ""

    sheet_w = 1420
    header_h = 74
    row_h = 336
    sheet_h = header_h + row_h * len(valid_rows) + 24
    sheet = Image.new("RGB", (sheet_w, sheet_h), (15, 15, 18))
    dr = ImageDraw.Draw(sheet)
    f_hdr = _load_display_font(22, heavy=False)
    f_sub = _load_display_font(15, heavy=False)
    f_title = _load_display_font(15, heavy=False)
    f_meta = _load_display_font(12, heavy=False)
    f_pill = _load_display_font(12, heavy=False)
    f_compact_t = _load_display_font(13, heavy=False)

    dr.text(
        (28, 16),
        "FEED YOUTUBE MÓVIL (OSCURO · CLARO · 168×94 · 120×68) — TÍTULO + MINIATURA COMO UNIDAD",
        font=f_hdr,
        fill=(242, 246, 252),
    )
    dr.text(
        (28, 46),
        "Inspección humana obligatoria: comprensión en <1 s, escala facial/objetual, contraste en ambos fondos y sinergia con el título.",
        font=f_meta,
        fill=(152, 166, 186),
    )
    dr.line([(24, header_h - 6), (sheet_w - 24, header_h - 6)], fill=(45, 52, 66), width=2)

    def _stamp_yt_clock(im_card: Image.Image) -> Image.Image:
        c = im_card.copy()
        cd = ImageDraw.Draw(c)
        pw, ph = max(34, int(c.width * 0.14)), max(16, int(c.height * 0.11))
        x1, y1 = c.width - 6, c.height - 6
        x0, y0 = x1 - pw, y1 - ph
        cd.rounded_rectangle([x0, y0, x1, y1], radius=4, fill=(10, 10, 10))
        if c.width >= 200:
            cd.text((x0 + 7, y0 + 2), duration_label, font=f_pill, fill=(255, 255, 255))
        return c

    def _paste_rounded(dest: Image.Image, card: Image.Image, xy: tuple[int, int], radius: int = 10) -> None:
        mask = Image.new("L", card.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, card.width - 1, card.height - 1], radius=radius, fill=255)
        dest.paste(card, xy, mask)

    for idx, (mv, fp) in enumerate(valid_rows):
        y0 = header_h + idx * row_h
        txt_lbl = str(mv.get("texto_opcional") or "").strip() or "SIN TEXTO (0 palabras)"
        thesis = str(mv.get("tesis_comercial") or mv.get("enfoque") or "")
        paired_title = str(mv.get("titulo_complementario") or mv.get("title") or default_title or "(Título pendiente)")
        lbl = f"{mv.get('id')} [{thesis}] · Texto: {txt_lbl}"
        dr.text((28, y0 + 6), lbl[:120], font=f_sub, fill=(0, 245, 212))

        with Image.open(fp) as raw_im:
            rgb = raw_im.convert("RGB")
            c_mob = _stamp_yt_clock(rgb.resize((360, 202), Image.Resampling.LANCZOS))
            c_mini = _stamp_yt_clock(rgb.resize((168, 94), Image.Resampling.LANCZOS))
            stamp = _stamp_yt_clock(rgb.resize((120, 68), Image.Resampling.LANCZOS))
            sheet.paste(stamp, (1260, y0 + 116))
            dr.text((1260, y0 + 86), "Stamp Test", font=f_sub, fill=(240, 240, 245))
            dr.text((1260, y0 + 194), "120×68", font=f_meta, fill=(160, 165, 175))

        # 1) DARK MODE MOBILE CARD
        dk_x, dk_y, card_w, card_h = 28, y0 + 34, 384, 286
        dr.rounded_rectangle([dk_x, dk_y, dk_x + card_w, dk_y + card_h], radius=12, fill=(15, 15, 15), outline=(44, 48, 56), width=1)
        _paste_rounded(sheet, c_mob, (dk_x + 12, dk_y + 12), radius=10)
        dr.ellipse([dk_x + 12, dk_y + 224, dk_x + 42, dk_y + 254], fill=(0, 180, 165))
        dr.text((dk_x + 21, dk_y + 231), "R", font=f_meta, fill=(10, 14, 18))
        t_lines = _wrap_feed_title(paired_title, f_title, 314, max_lines=2)
        for li, tl in enumerate(t_lines):
            dr.text((dk_x + 52, dk_y + 221 + li * 19), tl, font=f_title, fill=(241, 241, 241))
        dr.text((dk_x + 52, dk_y + 262), f"{channel_name} · Modo Oscuro (360×202)", font=f_meta, fill=(170, 170, 170))

        # 2) LIGHT MODE MOBILE CARD
        lt_x, lt_y = 432, y0 + 34
        dr.rounded_rectangle([lt_x, lt_y, lt_x + card_w, lt_y + card_h], radius=12, fill=(255, 255, 255), outline=(218, 222, 230), width=1)
        _paste_rounded(sheet, c_mob, (lt_x + 12, lt_y + 12), radius=10)
        dr.ellipse([lt_x + 12, lt_y + 224, lt_x + 42, lt_y + 254], fill=(15, 23, 42))
        dr.text((lt_x + 21, lt_y + 231), "R", font=f_meta, fill=(255, 214, 10))
        for li, tl in enumerate(t_lines):
            dr.text((lt_x + 52, lt_y + 221 + li * 19), tl, font=f_title, fill=(15, 15, 15))
        dr.text((lt_x + 52, lt_y + 262), f"{channel_name} · Modo Claro (360×202)", font=f_meta, fill=(96, 96, 96))

        # 3) COMPACT SUGGESTED (168x94) — DARK & LIGHT STRIPS
        cp_x, cp_y, cp_w = 836, y0 + 34, 396
        # Dark compact row
        dr.rounded_rectangle([cp_x, cp_y, cp_x + cp_w, cp_y + 116], radius=10, fill=(18, 18, 20), outline=(44, 48, 56), width=1)
        _paste_rounded(sheet, c_mini, (cp_x + 10, cp_y + 11), radius=6)
        ct_lines = _wrap_feed_title(paired_title, f_compact_t, 196, max_lines=3)
        for li, tl in enumerate(ct_lines):
            dr.text((cp_x + 188, cp_y + 14 + li * 17), tl, font=f_compact_t, fill=(241, 241, 241))
        dr.text((cp_x + 188, cp_y + 78), f"{channel_name} · 168×94 Oscuro", font=f_meta, fill=(160, 165, 175))

        # Light compact row
        dr.rounded_rectangle([cp_x, cp_y + 128, cp_x + cp_w, cp_y + 244], radius=10, fill=(252, 252, 253), outline=(218, 222, 230), width=1)
        _paste_rounded(sheet, c_mini, (cp_x + 10, cp_y + 139), radius=6)
        for li, tl in enumerate(ct_lines):
            dr.text((cp_x + 188, cp_y + 142 + li * 17), tl, font=f_compact_t, fill=(15, 15, 15))
        dr.text((cp_x + 188, cp_y + 206), f"{channel_name} · 168×94 Claro", font=f_meta, fill=(96, 96, 96))

        dr.text((cp_x, cp_y + 256), f"Res: {THUMB_WIDTH}×{THUMB_HEIGHT} PNG · Sinergia: {str(mv.get('sinergia_titulo') or 'revisión humana')[:44]}", font=f_meta, fill=(140, 152, 172))

    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    sheet.save(out_abs, format="PNG", optimize=True)
    return output_rel


# -------------------- 5. 6-Axis Art-Director Evaluator --------------------

def _image_mad(path_a: str, path_b: str) -> float:
    """Compute Mean Absolute Pixel Difference (0..255) on normalized 160x90 RGB thumbnails."""
    with Image.open(path_a) as ia, Image.open(path_b) as ib:
        a = np.asarray(ia.convert("RGB").resize((160, 90), Image.Resampling.BILINEAR), dtype=np.float32)
        b = np.asarray(ib.convert("RGB").resize((160, 90), Image.Resampling.BILINEAR), dtype=np.float32)
    return round(float(np.mean(np.abs(a - b))), 2)


def evaluate_thumbnail_variant(
    concept: dict[str, Any],
    episode_analysis: dict[str, Any],
    png_path: str = "",
) -> dict[str, Any]:
    """Evaluate technical hygiene and script/title alignment ONLY — completely separated from commercial click judgment.

    - Zero penalties for bright/white/daylight backgrounds or desaturated/B&W palettes.
    - Zero regex penalties on prose words in the brief.
    - Real face-collision and YouTube duration-badge overlap verification.
    - Native support for 0-word (textless) thumbnails.
    - Never predicts CTR or auto-declares a commercial winner.
    """
    c = normalize_thumbnail_concept_aliases(concept)
    blocking_issues: list[str] = []
    advisories: list[str] = []

    if "texto_opcional" in c:
        raw_txt = c.get("texto_opcional")
    else:
        raw_txt = c.get("texto_corto")
    text = "" if bool(c.get("sin_texto")) else str(raw_txt or "").strip().upper()
    textless = len(text) == 0
    clean_words = [w for w in re.split(r"[\s|/]+", text) if w]
    w_count = len(clean_words)

    title = str(c.get("titulo_complementario") or c.get("title") or episode_analysis.get("titulo_objetivo") or "")
    title_toks = extract_core_topic_tokens(title)
    text_toks = extract_core_topic_tokens(text)
    overlap_ratio = (len(text_toks & title_toks) / max(1, len(text_toks))) if text_toks else 0.0

    is_local_placeholder = (
        str(c.get("origin") or "") == "f13_thumbnail_engine_local_preview"
        or str(c.get("source_engine") or "") == "f13_local_preview_canvas"
        or bool(c.get("pending_nano_banana"))
        or "local_preview" in str(c.get("status") or "")
    )
    if is_local_placeholder:
        blocking_issues.append(
            "Borrador local de concepto (placeholder): no es una miniatura final ni representa calidad publicable."
        )

    # Hygiene check 1: Word economy advisory (never blocks creative comparative layouts, warns on excess)
    if w_count > 5:
        advisories.append(
            f"Texto extenso ({w_count} palabras): verificar que exista macro-jerarquía legible en <1 s a 168×94 (p. ej. tabla o comparación)."
        )

    # Hygiene check 2: Title complementarity & factual integrity (no invented numbers, no verbatim duplication)
    title_complementarity_ok = True
    if not textless and w_count >= 2 and overlap_ratio > 0.60:
        title_complementarity_ok = False
        blocking_issues.append(
            f"El texto de miniatura repite demasiado el título ({int(round(overlap_ratio * 100))}%): debe complementarlo con otro ángulo."
        )

    numbers_ok = True
    script_nums = {(f["unit"], f["value"]) for f in (episode_analysis.get("numeric_facts") or [])}
    script_units = {f["unit"] for f in (episode_analysis.get("numeric_facts") or [])}
    thumb_nums = extract_numeric_claims(text)
    for tn in thumb_nums:
        pair = (tn["unit"], tn["value"])
        if tn["unit"] in script_units and pair not in script_nums:
            numbers_ok = False
            blocking_issues.append(
                f"Cifra inventada o contradictoria en miniatura: '{tn['label']}' no existe en el guion del episodio."
            )

    if text and text in BANNED_GENERIC_THUMB_PHRASES:
        advisories.append(f"Frase genérica detectada ('{text}'): preferir un ángulo específico del episodio.")

    prompt_en = str(c.get("nano_banana_prompt_en") or "")
    for bad in FORBIDDEN_PROMPT_TERMS:
        if re.search(rf"\b{re.escape(bad)}\b", prompt_en, flags=re.I):
            blocking_issues.append(f"Prompt contiene término prohibido: '{bad}'.")

    # Hygiene check 3: Image technical metrics (strictly descriptive for luminance/color; blocking ONLY on real defects)
    exact_res = True
    fmt_ok = True
    face_clear_ok = True
    clock_safe = True
    pixel_metrics: dict[str, Any] = {}
    t_res = c.get("typography_res") if isinstance(c.get("typography_res"), dict) else {}
    r_tel = t_res.get("render_telemetry") if isinstance(t_res.get("render_telemetry"), dict) else {}

    face_overlap_px = int(r_tel.get("face_overlap_px") or 0)
    eye_overlap_px = int(r_tel.get("eye_overlap_px") or 0)
    clock_overlap_px = int(r_tel.get("clock_overlap_px") or 0)

    if png_path and os.path.isfile(png_path):
        with Image.open(png_path) as im_raw:
            w, h = im_raw.size
            fmt = str(im_raw.format or "").upper()
            rgb = im_raw.convert("RGB")
        exact_res = (w == THUMB_WIDTH and h == THUMB_HEIGHT)
        fmt_ok = fmt in ("PNG", "JPEG", "JPG", "WEBP")
        if not exact_res:
            blocking_issues.append(f"Resolución incorrecta: {w}x{h} (obligatorio {THUMB_WIDTH}x{THUMB_HEIGHT}).")
        if fmt != "PNG":
            advisories.append(f"Formato {fmt} (recomendado PNG maestro para archivo local).")

        # Descriptive luminance/contrast telemetry (NEVER penalizes bright/white/B&W palettes!)
        arr320 = np.asarray(rgb.resize((320, 180), Image.Resampling.LANCZOS), dtype=np.float32)
        lum = 0.299 * arr320[:, :, 0] + 0.587 * arr320[:, :, 1] + 0.114 * arr320[:, :, 2]
        p10, p90 = np.percentile(lum, [10, 90])
        lum_std = float(np.std(lum))
        dynamic_range = round(float(p90 - p10), 1)
        dark_pct = round(float(np.mean(lum < 62.0) * 100.0), 1)
        bright_pct = round(float(np.mean(lum > 180.0) * 100.0), 1)
        tone_key = "clave_alta_luminosa" if bright_pct >= 30.0 else ("clave_baja_oscura" if dark_pct >= 45.0 else "clave_media_equilibrada")

        # Sample perimeter tiles to avoid treating a detailed central subject as background.
        tiles = lum.reshape(9, 20, 16, 20).var(axis=(1, 3))
        border = np.concatenate((tiles[0], tiles[-1], tiles[1:-1, 0], tiles[1:-1, -1]))
        flat_background_warning = bool(np.mean(border < 0.1) >= 0.85)
        mobile_bottom_warning = any(
            isinstance(box, (tuple, list)) and len(box) == 4
            and isinstance(box[3], (float, int)) and box[3] > 612
            for box in (r_tel.get("text_boxes") or [])
        )
        if flat_background_warning:
            advisories.append("flat_background_warning · Fondo casi uniforme. Revisar grano, luz o gradiente atmosférico.")
        if mobile_bottom_warning:
            advisories.append("mobile_bottom_warning · Texto en el 15 % inferior móvil (y > 612). Revisar el titular.")

        if dynamic_range < 35.0:
            advisories.append(f"Rango tonal muy plano (p90-p10={dynamic_range}): revisar separación figura/fondo en móvil.")

        # Real face-collision verification (uses live telemetry + live connected-component check on rendered boxes)
        live_faces: list[dict[str, Any]] = []
        try:
            import thumbnail_typography_director as ttd
            base_check_path = ""
            raw_rel = str(c.get("raw_base_file") or "")
            if raw_rel:
                ep_root = os.path.dirname(os.path.dirname(os.path.abspath(png_path)))
                cand_base = os.path.join(ep_root, raw_rel.replace("/", os.sep))
                if os.path.isfile(cand_base):
                    base_check_path = cand_base
            with Image.open(base_check_path or png_path) as face_im:
                live_faces = ttd.analyze_image_for_typography(face_im).get("detected_faces") or []
            # If text_boxes exist in telemetry, cross-check against fresh face detector too!
            t_boxes = r_tel.get("text_boxes") or []
            if t_boxes and live_faces:
                re_face_ov = 0
                re_eye_ov = 0
                for tb in t_boxes:
                    if not isinstance(tb, (list, tuple)) or len(tb) != 4:
                        continue
                    t_rect = (int(tb[0]), int(tb[1]), int(tb[2]), int(tb[3]))
                    for lf in live_faces:
                        re_face_ov += ttd._box_intersection_area(t_rect, tuple(lf["head_bbox"]))
                        re_eye_ov += ttd._box_intersection_area(t_rect, tuple(lf["eye_face_bbox"]))
                face_overlap_px = max(face_overlap_px, re_face_ov)
                eye_overlap_px = max(eye_overlap_px, re_eye_ov)
        except Exception:
            pass

        if eye_overlap_px > 0 or face_overlap_px > 400:
            face_clear_ok = False
            blocking_issues.append(
                f"Colisión de texto sobre rostro/ojos detectada (eye_overlap_px={eye_overlap_px}, face_overlap_px={face_overlap_px})."
            )

        # Real YouTube duration-badge clearance (1060..1280, 595..720):
        # ONLY flag if rendered text or a detected face invades the clock badge — NEVER flag a clean white background!
        clock_box = (1060, 595, 1280, 720)
        face_in_clock = any(
            max(0, min(clock_box[2], f["head_bbox"][2]) - max(clock_box[0], f["head_bbox"][0]))
            * max(0, min(clock_box[3], f["head_bbox"][3]) - max(clock_box[1], f["head_bbox"][1]))
            > 600
            for f in live_faces
        )
        clock_safe = (clock_overlap_px == 0) and (not face_in_clock)
        if not clock_safe:
            blocking_issues.append(
                f"Invasión de la zona del indicador de duración de YouTube (1060..1280, 595..720): text_px={clock_overlap_px}, face_in_clock={face_in_clock}."
            )

        pixel_metrics = {
            "width": w,
            "height": h,
            "format": fmt,
            "exact_1280x720": exact_res,
            "dynamic_range_p90_p10": dynamic_range,
            "flat_background_warning": flat_background_warning,
            "mobile_bottom_warning": mobile_bottom_warning,
            "lum_std": round(lum_std, 1),
            "dark_pct": dark_pct,
            "bright_pct": bright_pct,
            "tone_key": tone_key,
            "detected_faces_count": len(live_faces),
            "face_overlap_px": face_overlap_px,
            "eye_overlap_px": eye_overlap_px,
            "clock_overlap_px": clock_overlap_px,
            "corner_br_safe": clock_safe,
            "face_clearance_ok": face_clear_ok,
        }

    hygiene_checks = {
        "not_placeholder": not is_local_placeholder,
        "exact_1280x720": exact_res,
        "face_clearance": face_clear_ok,
        "clock_clearance": clock_safe,
        "numbers_backed_by_script": numbers_ok,
        "title_complementarity": title_complementarity_ok,
    }
    hygiene_passed = len(blocking_issues) == 0 and all(hygiene_checks.values())

    editorial_dossier = {
        "title_evaluated": title,
        "thumbnail_text": text,
        "textless": textless,
        "word_count": w_count,
        "title_overlap_pct": int(round(overlap_ratio * 100)),
        "tesis_comercial": str(c.get("tesis_comercial") or c.get("enfoque") or ""),
        "intencion_espectador": str(c.get("intencion_espectador") or ""),
        "sinergia_titulo": str(c.get("sinergia_titulo") or c.get("razon_ctr") or ""),
        "escala_foco": str(c.get("escala_foco") or ""),
        "promise_alignment": c.get("promise_alignment"),
        "semantic_art_direction": c.get("semantic_art_direction"),
        "editorial_click_potential": c.get("click_potential"),
        "human_editorial_checklist": [
            "¿Se entiende el conflicto, beneficio o anomalía en <1 segundo al tamaño 168×94?",
            "¿El par Título + Miniatura funciona como una unidad complementaria (sin redundancia ni engaño)?",
            "¿La escala del rostro u objeto principal domina el encuadre sin distractores involuntarios?",
            "¿Destaca en feed móvil tanto en Modo Oscuro como en Modo Claro?",
            "¿Cumple la promesa honestamente en los primeros 0–15 s del video (Legitbait, cero Clicktrap)?",
        ],
    }

    return {
        "variant_id": c.get("id"),
        "evaluation_scope": "SEPARATED_TECHNICAL_HYGIENE_AND_EDITORIAL_DOSSIER",
        "ctr_prediction": None,
        "ctr_prediction_policy": "NO_PREDICTIVE_CTR_WITHOUT_REAL_ANALYTICS",
        "auto_ctr_winner_allowed": False,
        "creative_status": "LOCAL_DRAFT_PLACEHOLDER_NOT_PUBLICATION_READY" if is_local_placeholder else "PENDING_HUMAN_EDITORIAL_SELECTION",
        "creative_review_required": True,
        "passed": hygiene_passed,
        "technical_hygiene": {
            "status": "PASS" if hygiene_passed else "FAIL",
            "passed": hygiene_passed,
            "checks": hygiene_checks,
            "blocking_issues": blocking_issues,
            "advisories": advisories,
        },
        "editorial_commercial_dossier": editorial_dossier,
        "word_count": w_count,
        "textless": textless,
        "title_overlap_pct": int(round(overlap_ratio * 100)),
        "issues": blocking_issues,
        "creative_warnings": advisories,
        "pixel_metrics": pixel_metrics,
        # Explicitly null out legacy commercial-ranking confusion
        "commercial_winner_score": None,
        "score_policy_note": "La higiene técnica es binaria (PASS/FAIL) y no rankea potencial comercial ni predice CTR.",
    }


def evaluate_thumbnail_suite(
    variants: list[dict[str, Any]],
    episode_analysis: dict[str, Any],
    project_dir: str,
) -> dict[str, Any]:
    """Evaluate technical hygiene and commercial hypothesis diversity across 1+ variants (never auto-selects a CTR winner)."""
    abs_dir = os.path.abspath(project_dir)
    norm_variants = [normalize_thumbnail_concept_aliases(v) for v in variants]
    per_variant = []
    png_paths: dict[str, str] = {}
    for mv in norm_variants:
        rel_p = str(mv.get("png_file") or "")
        fp = os.path.join(abs_dir, rel_p.replace("/", os.sep)) if rel_p else ""
        if fp and os.path.isfile(fp):
            png_paths[str(mv.get("id"))] = fp
        per_variant.append(evaluate_thumbnail_variant(mv, episode_analysis, png_path=fp))

    arqs = {str(v.get("arquitectura_visual") or "").strip() for v in norm_variants if str(v.get("arquitectura_visual") or "").strip()}
    enfoques = {str(v.get("tesis_comercial") or v.get("enfoque") or "").strip() for v in norm_variants if str(v.get("tesis_comercial") or v.get("enfoque") or "").strip()}
    texts = {
        "__TEXTLESS__" if (bool(v.get("sin_texto")) or not str(v.get("texto_opcional") or "").strip()) else str(v.get("texto_opcional") or "").strip().upper()
        for v in norm_variants
    }

    suite_issues: list[str] = []
    suite_advisories: list[str] = []
    if len(norm_variants) < 1:
        suite_issues.append("Se requiere al menos 1 propuesta de miniatura.")
    elif len(norm_variants) >= 2:
        if enfoques and len(enfoques) < len(norm_variants):
            suite_advisories.append("Algunas variantes comparten la misma tesis comercial/enfoque: considerar explorar hipótesis comerciales más distintas.")
        if arqs and len(arqs) < len(norm_variants):
            suite_advisories.append("Algunas variantes comparten arquitectura visual.")

    pairwise_mad: dict[str, float] = {}
    ids = sorted(png_paths.keys())
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            a, b = ids[i], ids[j]
            mad = _image_mad(png_paths[a], png_paths[b])
            pairwise_mad[f"{a}_vs_{b}"] = mad
            if mad < 14.0:
                suite_advisories.append(f"Baja diferenciación visual entre {a} y {b} (MAD={mad} < 14.0): verificar que prueben hipótesis distintas.")

    min_mad = min(pairwise_mad.values()) if pairwise_mad else None
    all_passed = all(v["passed"] for v in per_variant)

    return {
        "ok": len(suite_issues) == 0 and all_passed,
        "evaluation_scope": "SEPARATED_TECHNICAL_HYGIENE_AND_EDITORIAL_DOSSIER",
        "ctr_prediction": None,
        "ctr_prediction_policy": "NO_PREDICTIVE_CTR_WITHOUT_REAL_ANALYTICS",
        "auto_ctr_winner_allowed": False,
        "human_creative_selection_required": True,
        "variants_count": len(norm_variants),
        "distinct_architectures": len(arqs),
        "distinct_commercial_theses": len(enfoques),
        "distinct_text_approaches": len(texts),
        "pairwise_visual_mad": pairwise_mad,
        "min_pairwise_mad": min_mad,
        "technical_hygiene_status": "PASS" if (len(suite_issues) == 0 and all_passed) else "FAIL",
        "suite_issues": suite_issues,
        "suite_advisories": suite_advisories,
        "variants": per_variant,
    }


# -------------------- 6. Local Zero-Credit Suite Generator & Nano Banana 2.1 Plan/Gate --------------------

def generate_local_thumbnail_suite_f13(
    project_dir: str,
    title_override: str = "",
    render_previews: bool = True,
    editorial_direction: dict | None = None,
) -> dict[str, Any]:
    """Build 3 script-grounded concepts + zero-credit 1280x720 local previews + mobile legibility sheet + full audit."""
    abs_dir = os.path.abspath(project_dir)
    out_dir = os.path.join(abs_dir, "miniaturas_seo")
    os.makedirs(out_dir, exist_ok=True)

    concept_pack = generate_thumbnail_concepts(abs_dir, title_override=title_override,
                **({"editorial_direction": editorial_direction} if editorial_direction else {}))
    analysis = concept_pack["episode_analysis"]
    variants = list(concept_pack["variantes"])
    if editorial_direction:
        directions = {c["id"]: c for c in editorial_direction["candidates"]}
        references = get_canonical_references_map()
        for variant in variants:
            decision = directions[variant["id"]]
            roles = decision["characters"]
            variant.update(concepto=decision["concept"], concepto_visual=decision["concept"],
                accion=decision["action"], composicion=decision["composition"],
                emocion=decision["emotion"], texto_opcional=decision["text"], texto_corto=decision["text"],
                personajes=roles, personaje_principal=roles[0],
                referencias_canonicas=[references[r] for r in roles if r in references],
                semantic_packaging=decision, razon_ctr=decision["reason"])
            variant["nano_banana_prompt_en"] = (
                ', '.join(CANONICAL_TRIO_SPECS[r]["prompt_en"] for r in roles)
                + f", expressive close-up emotion ({decision['emotion']}), visual conflict concept: {decision['concept']}, "
                + f"action: {decision['action']}, cinematic composition: {decision['composition']}. "
                + "Original REINICIA 3D identity, rich inhabited scene lighting, strong visual hierarchy, 16:9, zero embedded lettering, clean frameless render.")
    ts_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
    first_png_rel = ""

    updated: list[dict[str, Any]] = []
    for mv in variants:
        v = dict(mv)
        vid = str(v["id"])
        v["png_exists"] = False
        v["png_file"] = ""
        v["origin"] = "f13_thumbnail_engine_local_preview"
        v["license"] = "propiedad_del_canal"
        v["status"] = "concepto_listo_pendiente_nano_banana"
        v["external_credits_spent"] = 0
        if render_previews:
            fname = f"miniatura_{vid}_{ts_tag}.png"
            dst_abs = os.path.join(out_dir, fname)
            rel_path = f"miniaturas_seo/{fname}"
            res = render_local_concept_preview_png(v, dst_abs)
            v["png_file"] = rel_path
            v["png_exists"] = True
            v["width"] = res["width"]
            v["height"] = res["height"]
            v["format"] = res["format"]
            v["size_bytes"] = res["size_bytes"]
            v["source_engine"] = res["source_engine"]
            v["pending_nano_banana"] = True
            v["status"] = "local_preview_pendiente_nano_banana"
            if not first_png_rel:
                first_png_rel = rel_path
        updated.append(v)

    suite_eval = evaluate_thumbnail_suite(updated, analysis, abs_dir)
    eval_by_id = {ev["variant_id"]: ev for ev in suite_eval["variants"]}
    for v in updated:
        ev = eval_by_id.get(v["id"], {})
        v["rubric_score"] = ev.get("score_1_100")
        v["evaluation"] = ev

    mobile_sheet_rel = ""
    if render_previews and first_png_rel:
        # Derive duration label from project qa_report if available
        qa_doc = _read_json(os.path.join(abs_dir, "qa_report.json"), {}) or {}
        dur_sec = float(((qa_doc.get("technical") or {}).get("streams") or {}).get("duration_sec") or 244.0)
        mins, secs = divmod(int(round(dur_sec)), 60)
        mobile_sheet_rel = build_mobile_legibility_sheet(updated, abs_dir, duration_label=f"{mins}:{secs:02d}")
        # Preview generation never selects or replaces a definitive thumbnail.
        # Only the existing explicit human selection path may promote a preview.

    nb_plan = prepare_nano_banana_thumbnail_plan(abs_dir, variants_override=updated, analysis_override=analysis)

    return {
        "ok": True,
        "engine_version": "f13_thumbnail_director_v1",
        "project_id": analysis["project_id"],
        "script_version": analysis["script_version"],
        "script_hash": analysis["script_hash"],
        "episode_analysis": analysis,
        "variantes_miniatura": updated,
        "first_png_rel": first_png_rel,
        "mobile_legibility_sheet": mobile_sheet_rel,
        "suite_evaluation": suite_eval,
        "nano_banana_plan": nb_plan,
        "editorial_intelligence": concept_pack.get("editorial_intelligence"),
        "approval_status": "awaiting_human_approval",
        "external_credits_spent": 0,
    }


def prepare_nano_banana_thumbnail_plan(
    project_dir: str,
    variants_override: list[dict[str, Any]] | None = None,
    analysis_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Prepare the exact zero-credit Nano Banana 2.1 dispatch manifest (ready to run upon explicit human approval)."""
    abs_dir = os.path.abspath(project_dir)
    if variants_override is None or analysis_override is None:
        pack = generate_thumbnail_concepts(abs_dir)
        variants = list(variants_override or pack["variantes"])
        analysis = analysis_override or pack["episode_analysis"]
    else:
        variants = list(variants_override)
        analysis = analysis_override

    refs_map = get_canonical_references_map()
    jobs = []
    for idx, mv in enumerate(variants, start=1):
        roles = list(mv.get("personajes") or ["EL_HOY"])
        ref_files = [refs_map[r]["rel_path"] for r in roles if r in refs_map and refs_map[r].get("exists")]
        jobs.append({
            "slot": idx,
            "variant_id": mv["id"],
            "enfoque": mv.get("enfoque"),
            "personajes": roles,
            "canonical_references": ref_files,
            "model": NANO_BANANA_MODEL,
            "mode": "imageToImage" if ref_files else "textToImage",
            "aspect_ratio": "16:9",
            "outputs": 1,
            "veo_used": False,
            "prompt_en": mv.get("nano_banana_prompt_en") or "",
            "prompt_chars": len(str(mv.get("nano_banana_prompt_en") or "")),
            "post_typography_text": mv.get("texto_opcional") or "",
            "post_typography_zone": mv.get("zona_texto") or "top_right",
        })

    return {
        "ok": True,
        "ready_for_human_authorization": all(j["prompt_en"] and j["canonical_references"] for j in jobs) and len(jobs) == 3,
        "authorized": False,
        "executed": False,
        "project_id": analysis["project_id"],
        "script_hash": analysis["script_hash"],
        "engine": NANO_BANANA_MODEL,
        "dispatch_mode": "single_compound_batch",
        "compound_mode": True,
        "new_project_per_batch": True,
        "outputs_per_concept": 1,
        "aspect_ratio": "16:9",
        "veo_forbidden": True,
        "reuses_episode_frames": False,
        "total_generations": len(jobs),
        "batches_count": 1,
        "estimated_cost_usd_direct_api": 0.0,
        "pre_dispatch_requirements": {
            "flow_project_tab_required": True,
            "verify_with_flow_probe_before_submit": True,
            "canonical_references_attached_all_slots": all(bool(j["canonical_references"]) for j in jobs),
            "creative_criteria": [
                "concepto_visual_original",
                "emocion_y_primer_plano_expresivo",
                "conflicto_y_curiosidad",
                "jerarquia_visual_inmediata",
                "complementariedad_con_titulo",
            ],
        },
        "credit_estimation_note": (
            f"{len(jobs)} generaciones estáticas 16:9 en 1 único lote compuesto en Google Flow con {NANO_BANANA_MODEL} "
            "(compoundMode=True, newProjectPerBatch=True, outputs=1 por concepto; 0 Veo; "
            "el puente local :5050 no expone el saldo de créditos de tu cuenta de Google Flow, por lo que no se inventan cifras)."
        ),
        "jobs": jobs,
    }


def _encode_selected_refs_for_flow(roles: list[str]) -> dict[str, dict[str, Any]]:
    """Encode ONLY the specific canonical reference image(s) as role-keyed dict expected by ai-bridge.js."""
    refs_map = get_canonical_references_map()
    ordered_roles = [r for r in ("EL_AHORA", "EL_MANANA", "EL_HOY") if r in roles]
    for r in roles:
        if r not in ordered_roles:
            ordered_roles.append(r)
    encoded: dict[str, dict[str, Any]] = {}
    for role in ordered_roles:
        meta = refs_map.get(role)
        if not meta or not meta.get("exists"):
            continue
        with Image.open(meta["abs_path"]) as im:
            rgb = ImageOps.exif_transpose(im).convert("RGB")
            rgb.thumbnail((1024, 1024))
            buf = io.BytesIO()
            rgb.save(buf, format="JPEG", quality=85, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        encoded[role] = {
            "base64": f"data:image/jpeg;base64,{b64}",
            "name": f"{role.lower()}.jpg",
            "label": meta["label"],
        }
    return encoded


def build_nano_banana_compound_batch_payload(
    project_dir: str,
    variants: list[dict[str, Any]] | None = None,
    folder_override: str = "",
    staging_dir_override: str = "",
    include_base64: bool = True,
) -> dict[str, Any]:
    """Build the exact single-batch compound payload proven in Episode 1 for M1, M2 and M3 (ZERO network calls)."""
    abs_dir = os.path.abspath(project_dir)
    analysis = analyze_episode_for_thumbnails(abs_dir)
    emp = _read_json(os.path.join(abs_dir, "empaque_seo.json"), {}) or {}
    raw_vars = list(variants if variants is not None else (emp.get("variantes_miniatura") or []))
    if len(raw_vars) < 3 or not all(v.get("nano_banana_prompt_en") for v in raw_vars[:3]):
        raw_vars = generate_thumbnail_concepts(abs_dir)["variantes"]
    selected_vars = list(raw_vars[:3])

    if len(selected_vars) != 3:
        raise ValueError(f"El lote compuesto requiere exactamente 3 conceptos (M1, M2, M3); recibidos: {len(selected_vars)}.")
    expected_ids = ["M1", "M2", "M3"]
    got_ids = [str(v.get("id") or "") for v in selected_vars]
    if got_ids != expected_ids:
        raise ValueError(f"IDs de conceptos inesperados en lote compuesto: {got_ids} (esperado {expected_ids}).")

    # Collect union of all canonical Trio roles required across M1, M2 and M3
    required_roles: list[str] = []
    for mv in selected_vars:
        for role in (mv.get("personajes") or []):
            r_up = str(role).upper()
            if r_up in CANONICAL_TRIO_SPECS and r_up not in required_roles:
                required_roles.append(r_up)

    refs_map = get_canonical_references_map()
    missing_refs = [r for r in required_roles if r not in refs_map or not refs_map[r].get("exists")]
    if missing_refs:
        raise FileNotFoundError(f"Faltan referencias canónicas obligatorias para el lote compuesto: {missing_refs}")

    if include_base64:
        references_payload = _encode_selected_refs_for_flow(required_roles)
    else:
        references_payload = {
            r: {
                "name": f"{r.lower()}.jpg",
                "label": refs_map[r]["label"],
                "rel_path": refs_map[r]["rel_path"],
                "sha256": refs_map[r]["sha256"],
                "base64": "<omitted_preview>",
            }
            for r in ("EL_AHORA", "EL_MANANA", "EL_HOY")
            if r in required_roles
        }

    scenes_payload: list[dict[str, Any]] = []
    prompts_list: list[str] = []
    for slot_idx, mv in enumerate(selected_vars, start=1):
        vid = str(mv["id"])
        roles = [str(r).upper() for r in (mv.get("personajes") or ["EL_HOY"]) if str(r).upper() in CANONICAL_TRIO_SPECS]
        if not roles:
            roles = ["EL_HOY"]
        prompt_en = str(mv.get("nano_banana_prompt_en") or "").strip()
        if not prompt_en:
            raise ValueError(f"Falta nano_banana_prompt_en en {vid}.")
        for bad in ("veo", "video clip", "textToVideo", "imageToVideo"):
            if re.search(rf"\b{re.escape(bad)}\b", prompt_en, flags=re.I):
                raise ValueError(f"Término de video prohibido ('{bad}') detectado en prompt de {vid}.")
        # In ai-bridge.js: single role attaches its exact ref; multi-role uses PLANO_CONJUNTO while compoundAgent attaches all refs
        scene_pid = "PLANO_CONJUNTO" if len(roles) > 1 else roles[0]
        scenes_payload.append({
            "escena_num": slot_idx,
            "variant_id": vid,
            "personaje_id": scene_pid,
            "target_personajes": roles,
            "canonical_references": [refs_map[r]["rel_path"] for r in roles],
            "prompt": prompt_en,
        })
        prompts_list.append(prompt_en)

    if len(set(prompts_list)) != 3:
        raise ValueError("El lote compuesto debe contener 3 prompts estrictamente distintos (M1, M2, M3).")

    ts_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
    slug = re.sub(r"[^A-Za-z0-9_-]+", "_", analysis["project_id"]).strip("_")[:32] or "proyecto"
    folder = str(folder_override or f"reinicia_f13_thumbs_{slug}_{ts_tag}")
    staging_dir = os.path.abspath(
        staging_dir_override or os.path.join(abs_dir, "miniaturas_seo", f"_nano_banana_compound_{ts_tag}")
    )

    payload = {
        "instruction": f"Lote compuesto miniaturas F13 (3 conceptos: M1, M2, M3) para {analysis['project_id']} con referencias canónicas en Google Flow.",
        "mode": "imageToImage",
        "aspectRatio": "16:9",
        "outputs": 1,
        "model": NANO_BANANA_MODEL,
        "quality": "default",
        "delayMin": 0,
        "delayMax": 0,
        "concurrentPrompts": 3,
        "burstMode": True,
        "compoundMode": True,
        "batchIndex": 1,
        "batchTotal": 1,
        "newProjectPerBatch": True,
        "replaceActive": True,
        "folder": folder,
        "project_path": staging_dir,
        "references": references_payload,
        "scenes": scenes_payload,
        "prompts": prompts_list,
    }
    return {
        "ok": True,
        "project_id": analysis["project_id"],
        "script_hash": analysis["script_hash"],
        "folder": folder,
        "staging_dir": staging_dir,
        "variants": selected_vars,
        "analysis": analysis,
        "required_roles": list(references_payload.keys()),
        "payload": payload,
    }


def _is_reference_clone(candidate_path: str) -> tuple[bool, float]:
    """Guard learned from Episode 1: reject Flow downloads that re-encoded an uploaded master reference (MAD < 15 or w < 1200)."""
    try:
        with Image.open(candidate_path) as im:
            w, _h = im.size
    except Exception:
        return True, 0.0
    if w < 1200:
        return True, 0.0
    cand_sha = _sha256_file(candidate_path)
    min_mad = 999.0
    for meta in get_canonical_references_map().values():
        if meta.get("exists") and os.path.isfile(meta["abs_path"]):
            if cand_sha and meta.get("sha256") and cand_sha == meta["sha256"]:
                return True, 0.0
            m = _image_mad(candidate_path, meta["abs_path"])
            if m < min_mad:
                min_mad = m
    return (min_mad < 15.0), round(min_mad, 2)


def validate_nano_banana_candidate_image(
    candidate_path: str,
    accepted_paths: list[str] | None = None,
    accepted_hashes: set[str] | None = None,
    min_width: int = 1200,
    min_height: int = 640,
    min_ref_mad: float = 15.0,
    min_inter_slot_mad: float = 10.0,
) -> dict[str, Any]:
    """Strict image validation gate: NEVER accepts a download just because the file exists."""
    out: dict[str, Any] = {
        "valid": False,
        "path": candidate_path,
        "reason": "",
        "width": 0,
        "height": 0,
        "format": "",
        "size_bytes": 0,
        "sha256": "",
        "min_ref_mad": 0.0,
    }
    if not candidate_path or not os.path.isfile(candidate_path):
        out["reason"] = "Archivo inexistente."
        return out
    size_b = os.path.getsize(candidate_path)
    out["size_bytes"] = size_b
    if size_b < 8192:
        out["reason"] = f"Archivo demasiado pequeño o incompleto ({size_b} B < 8192 B)."
        return out

    try:
        with Image.open(candidate_path) as im_chk:
            im_chk.verify()
        with Image.open(candidate_path) as im:
            w, h = im.size
            fmt = str(im.format or "").upper()
    except Exception as exc:
        out["reason"] = f"Imagen inválida o corrupta: {exc}"
        return out

    out["width"], out["height"], out["format"] = w, h, fmt
    if fmt not in ("PNG", "JPEG", "WEBP"):
        out["reason"] = f"Formato no admitido: '{fmt}' (requerido PNG/JPEG/WEBP)."
        return out
    if w < min_width or h < min_height:
        out["reason"] = f"Dimensiones insuficientes ({w}x{h}; mínimo exigido {min_width}x{min_height}, típico clon de referencia 1024x572)."
        return out
    aspect = w / max(1.0, float(h))
    if not (1.45 <= aspect <= 2.10):
        out["reason"] = f"Relación de aspecto fuera de 16:9 ({w}x{h}, ratio={aspect:.2f})."
        return out

    sha = _sha256_file(candidate_path)
    out["sha256"] = sha
    # Strict anti-reference-clone check (SHA-256 + pixel MAD against all canonical master refs)
    ref_mads: list[float] = []
    for meta in get_canonical_references_map().values():
        if meta.get("exists") and os.path.isfile(meta["abs_path"]):
            if sha and meta.get("sha256") and sha == meta["sha256"]:
                out["min_ref_mad"] = 0.0
                out["reason"] = f"Rechazado: copia exacta SHA-256 de referencia canónica ({meta['role']})."
                return out
            ref_mads.append(_image_mad(candidate_path, meta["abs_path"]))
    m_mad = round(min(ref_mads), 2) if ref_mads else 999.0
    out["min_ref_mad"] = m_mad
    if m_mad < min_ref_mad:
        out["reason"] = f"Rechazado: clon visual de referencia canónica (MAD={m_mad} < {min_ref_mad})."
        return out

    if accepted_hashes and sha in accepted_hashes:
        out["reason"] = "Rechazado: archivo duplicado (SHA-256 ya asignado a otro concepto)."
        return out
    for prev_p in (accepted_paths or []):
        if os.path.isfile(prev_p):
            inter_mad = _image_mad(candidate_path, prev_p)
            if inter_mad < min_inter_slot_mad:
                out["reason"] = f"Rechazado: imagen prácticamente idéntica a otro concepto ya aceptado (MAD={inter_mad} < {min_inter_slot_mad})."
                return out

    out["valid"] = True
    out["reason"] = "OK"
    return out


def _infer_slot_from_filename(path: str) -> int | None:
    """Infer 1-based concept slot (1=M1, 2=M2, 3=M3) from Flow / bridge filename conventions."""
    base = os.path.basename(str(path or ""))
    patterns = (
        r"^escena_0*([1-3])\b",
        r"^0*([1-3])[_\-.]",
        r"^M([1-3])(?:[_\-.]|$)",
        r"[_-]M([1-3])(?:[_\-.]|$)",
        r"^raw_M([1-3])(?:[_\-.]|$)",
    )
    for pat in patterns:
        m = re.search(pat, base, flags=re.I)
        if m:
            val = int(m.group(1))
            if 1 <= val <= 3:
                return val
    return None


def match_compound_batch_downloads(
    candidate_files: list[str],
    variants: list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate and map compound-batch downloads strictly to M1 (1), M2 (2), M3 (3), rejecting all clones/invalid files."""
    slot_to_vid = {idx: str(mv["id"]) for idx, mv in enumerate(variants[:3], start=1)}
    matched: dict[int, dict[str, Any]] = {}
    rejected: list[dict[str, Any]] = []
    accepted_paths: list[str] = []
    accepted_hashes: set[str] = set()
    unslotted_valid: list[dict[str, Any]] = []

    # Deduplicate candidate paths preserving priority order (downloaded_files -> Downloads/<folder> -> staging/media)
    ordered: list[str] = []
    seen_real: set[str] = set()
    for cp in candidate_files:
        if not cp:
            continue
        rp = os.path.realpath(cp)
        if rp not in seen_real and os.path.isfile(cp):
            seen_real.add(rp)
            ordered.append(cp)

    for cand in ordered:
        verdict = validate_nano_banana_candidate_image(
            cand,
            accepted_paths=accepted_paths,
            accepted_hashes=accepted_hashes,
        )
        slot = _infer_slot_from_filename(cand)
        verdict["inferred_slot"] = slot
        verdict["variant_id"] = slot_to_vid.get(slot, "") if slot else ""
        if not verdict["valid"]:
            rejected.append(verdict)
            continue
        if slot and slot in slot_to_vid and slot not in matched:
            matched[slot] = verdict
            accepted_paths.append(cand)
            accepted_hashes.add(verdict["sha256"])
        elif slot is None:
            unslotted_valid.append(verdict)
        else:
            verdict["valid"] = False
            verdict["reason"] = f"Slot {slot} ({slot_to_vid.get(slot)}) ya asignado a una imagen válida previa."
            rejected.append(verdict)

    # Fill any remaining unmatched slots ONLY from validated non-clone unslotted files (never from rejected clones!)
    for slot in (1, 2, 3):
        if slot in matched or slot not in slot_to_vid:
            continue
        while unslotted_valid:
            cand_v = unslotted_valid.pop(0)
            recheck = validate_nano_banana_candidate_image(
                cand_v["path"],
                accepted_paths=accepted_paths,
                accepted_hashes=accepted_hashes,
            )
            if recheck["valid"]:
                recheck["inferred_slot"] = slot
                recheck["variant_id"] = slot_to_vid[slot]
                matched[slot] = recheck
                accepted_paths.append(recheck["path"])
                accepted_hashes.add(recheck["sha256"])
                break
            rejected.append(recheck)

    missing_slots = [slot_to_vid[s] for s in (1, 2, 3) if s in slot_to_vid and s not in matched]
    return {
        "complete": len(missing_slots) == 0 and len(matched) == len(slot_to_vid),
        "matched_by_slot": matched,
        "matched_by_variant": {slot_to_vid[s]: v for s, v in matched.items()},
        "missing_variants": missing_slots,
        "rejected_candidates": rejected,
    }


def dispatch_nano_banana_thumbnails_f13(
    project_dir: str,
    authorize_external: bool = False,
    timeout_sec: int = 300,
    _http_post: Any = None,
    _http_get: Any = None,
    _ensure_bridge: Any = None,
    _download_dir_override: str = "",
    _poll_interval_sec: float = 2.5,
) -> dict[str, Any]:
    """Generate M1, M2 and M3 via ONE compound batch in Google Flow (Nano Banana 2.1, 16:9, 0 Veo) ONLY when authorized."""
    if authorize_external is not True:
        raise PermissionError(
            "Bloqueado por control humano: la generación externa con Nano Banana 2.1 requiere "
            "autorización explícita (authorize_external=True). 0 créditos consumidos."
        )

    abs_dir = os.path.abspath(project_dir)
    iso = audit_project_metadata_isolation(abs_dir)
    if not iso["ok"]:
        raise RuntimeError(f"Bloqueado por contaminación de metadatos: {'; '.join(iso['issues'])}")

    try:
        import monetization_guard
        monetization_guard.enforce(abs_dir, "M1")
    except ImportError:
        pass
    batch = build_nano_banana_compound_batch_payload(abs_dir, include_base64=True)
    payload = batch["payload"]
    variants = batch["variants"]
    analysis = batch["analysis"]
    folder = batch["folder"]
    staging_dir = batch["staging_dir"]

    if _http_post is None or _http_get is None or _ensure_bridge is None or not _download_dir_override:
        import requests
        import flow_integration
        import security_utils
        api_base = flow_integration.API
        post_fn = _http_post or (lambda url, json_body, timeout=30: requests.post(url, json=json_body, headers=security_utils.studio_auth_headers(), timeout=timeout))
        get_fn = _http_get or (lambda url, timeout=3: requests.get(url, headers=security_utils.studio_auth_headers(), timeout=timeout))
        ensure_fn = _ensure_bridge or (lambda: flow_integration.ensure_bridge(wait_seconds=8))
        dl_dir = _download_dir_override or flow_integration.extension_paths()[1]
    else:
        api_base = "http://127.0.0.1:5050"
        post_fn = _http_post
        get_fn = _http_get
        ensure_fn = _ensure_bridge
        dl_dir = _download_dir_override

    ensure_fn()

    # Pre-dispatch safety check: verify canonical character references are attached and (on live bridge) a Flow project tab is open
    for p_item in (payload.get("prompts") or []):
        roles_needed = [r for r in (p_item.get("personajes") or []) if r in CANONICAL_TRIO_SPECS]
        attached_refs = p_item.get("referenceImages") or payload.get("referenceImages") or {}
        if roles_needed and not attached_refs:
            raise RuntimeError(
                f"Bloqueado antes de despachar: la miniatura requiere referencias canónicas ({roles_needed}) y no se adjuntaron."
            )
    if _http_post is None and _http_get is None:
        probe_resp = post_fn(f"{api_base}/v1/automaton/probe", {"openPanel": False}, timeout=8)
        probe_data = probe_resp.json() if hasattr(probe_resp, "json") else dict(probe_resp or {})
        probe_id = str(probe_data.get("probeId") or "")
        probe_res: dict[str, Any] = {}
        p_deadline = time.time() + 8.0
        while time.time() < p_deadline:
            time.sleep(0.35)
            pol = get_fn(f"{api_base}/v1/automaton/probe", timeout=4)
            pd = pol.json() if hasattr(pol, "json") else dict(pol or {})
            cand = pd.get("result") or {}
            if cand and (not probe_id or str(cand.get("probeId") or "") == probe_id):
                probe_res = cand
                break
        if not probe_res or probe_res.get("ok") is False:
            reason = str(probe_res.get("error") or probe_res.get("message") or "Sin respuesta de pestaña activa de Google Flow en Chrome.")
            raise RuntimeError(
                f"Bloqueado antes de gastar créditos: no se verificó una pestaña de proyecto Google Flow disponible ({reason})."
            )

    out_dir = os.path.join(abs_dir, "miniaturas_seo")
    raw_dir = os.path.join(out_dir, "_nano_banana_raw")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(staging_dir, exist_ok=True)
    out_dl_dir = os.path.join(dl_dir, folder)
    os.makedirs(out_dl_dir, exist_ok=True)

    # Dispatch EXACTLY ONE compound batch of 3 concepts (M1, M2, M3) — ZERO retries / ZERO extra dispatches!
    resp = post_fn(f"{api_base}/v1/automaton/run", payload, timeout=30)
    if hasattr(resp, "raise_for_status"):
        resp.raise_for_status()
    rj = resp.json() if hasattr(resp, "json") else dict(resp)
    if rj.get("ok") is not True:
        raise RuntimeError(f"Google Flow rechazó el lote compuesto M1/M2/M3: {rj.get('error')}")

    deadline = time.time() + max(5, int(timeout_sec))
    last_match: dict[str, Any] = {"complete": False, "matched_by_variant": {}, "missing_variants": ["M1", "M2", "M3"], "rejected_candidates": []}
    flow_completed_seen_at: float | None = None

    while time.time() < deadline:
        candidates: list[str] = []
        st_state = ""
        try:
            st_r = get_fn(f"{api_base}/v1/automaton/status", timeout=3)
            st_ok = getattr(st_r, "ok", True)
            st_body = st_r.json() if hasattr(st_r, "json") else dict(st_r)
            st_j = (st_body.get("automaton") or {}) if st_ok else {}
            if st_j.get("folder") == folder:
                st_state = str(st_j.get("state") or "")
                if st_state == "error":
                    raise RuntimeError(f"Google Flow reportó error en lote compuesto: {st_j.get('error') or st_j.get('detail')}")
                for df in (st_j.get("downloaded_files") or []):
                    if df and os.path.isfile(df):
                        candidates.append(df)
        except RuntimeError:
            raise
        except Exception:
            pass

        for search_dir in (out_dl_dir, os.path.join(staging_dir, "media")):
            if os.path.isdir(search_dir):
                for fn in sorted(os.listdir(search_dir)):
                    if os.path.splitext(fn)[1].lower() in (".png", ".jpg", ".jpeg", ".webp"):
                        fp = os.path.join(search_dir, fn)
                        if fp not in candidates:
                            candidates.append(fp)

        # Ensure candidate file sizes have stabilized before validation
        stable_cands: list[str] = []
        for c in candidates:
            try:
                s1 = os.path.getsize(c)
                if _poll_interval_sec > 0.2:
                    time.sleep(0.15)
                if s1 >= 8192 and s1 == os.path.getsize(c):
                    stable_cands.append(c)
            except OSError:
                continue

        last_match = match_compound_batch_downloads(stable_cands, variants)
        if last_match["complete"]:
            break

        # If Flow reported completed, allow a short grace window for final disk flush then fail cleanly without retrying!
        if st_state == "completed":
            if flow_completed_seen_at is None:
                flow_completed_seen_at = time.time()
            elif (time.time() - flow_completed_seen_at) >= max(0.5, min(12.0, float(_poll_interval_sec) * 3)):
                break

        time.sleep(max(0.01, float(_poll_interval_sec)))

    if not last_match["complete"]:
        rej_summary = [
            f"{os.path.basename(r['path'])}: {r['reason']}"
            for r in (last_match.get("rejected_candidates") or [])[:6]
        ]
        raise RuntimeError(
            f"Lote compuesto incompleto — faltan {last_match.get('missing_variants')}. "
            f"Archivos rechazados por validación estricta: {rej_summary or ['ningún archivo válido recibido']}. "
            "Detenido sin reintentos automáticos para revisión humana."
        )

    # Preserve raw Nano Banana originals & composite final 1280x720 editorial PNGs
    ts_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
    updated: list[dict[str, Any]] = []
    for mv in variants:
        v = dict(mv)
        vid = str(v["id"])
        matched_v = last_match["matched_by_variant"][vid]
        dst_raw = os.path.join(raw_dir, f"raw_{vid}_{ts_tag}.png")
        with Image.open(matched_v["path"]) as im_raw:
            im_raw.convert("RGB").save(dst_raw, format="PNG", optimize=True)

        final_name = f"miniatura_{vid}_nb_{ts_tag}.png"
        final_abs = os.path.join(out_dir, final_name)
        comp = compose_editorial_thumbnail_png(dst_raw, v, final_abs, episode_analysis=analysis)
        v["png_file"] = f"miniaturas_seo/{final_name}"
        v["raw_nano_banana_file"] = f"miniaturas_seo/_nano_banana_raw/{os.path.basename(dst_raw)}"
        v["png_exists"] = True
        v["width"] = comp["width"]
        v["height"] = comp["height"]
        v["format"] = comp["format"]
        v["size_bytes"] = comp["size_bytes"]
        v["raw_width"] = matched_v["width"]
        v["raw_height"] = matched_v["height"]
        v["source_engine"] = comp.get("source_engine", "nano_banana_2_1_cinematic_typography")
        v["typography_mode"] = comp.get("typography_mode", "cinematic")
        if comp.get("typography_plan"):
            v["typography_plan"] = comp["typography_plan"]
        if comp.get("render_telemetry"):
            v["typography_render_telemetry"] = comp["render_telemetry"]
        v["pending_nano_banana"] = False
        v["anti_clone_ref_mad"] = matched_v["min_ref_mad"]
        v["status"] = "nano_banana_generado_verificado"
        v["external_credits_spent"] = 1
        updated.append(v)

    suite_eval = evaluate_thumbnail_suite(updated, analysis, abs_dir)
    eval_by_id = {ev["variant_id"]: ev for ev in suite_eval["variants"]}
    for v in updated:
        ev = eval_by_id.get(v["id"], {})
        v["rubric_score"] = ev.get("score_1_100")
        v["evaluation"] = ev

    qa_doc = _read_json(os.path.join(abs_dir, "qa_report.json"), {}) or {}
    dur_sec = float(((qa_doc.get("technical") or {}).get("streams") or {}).get("duration_sec") or 244.0)
    mins, secs = divmod(int(round(dur_sec)), 60)
    mobile_sheet_rel = build_mobile_legibility_sheet(updated, abs_dir, duration_label=f"{mins}:{secs:02d}")

    best_v = max(updated, key=lambda x: int(x.get("rubric_score") or 0))
    shutil.copy2(os.path.join(abs_dir, best_v["png_file"].replace("/", os.sep)), os.path.join(abs_dir, "miniatura_final.png"))

    emp_path = os.path.join(abs_dir, "empaque_seo.json")
    emp = _read_json(emp_path, {}) or {}
    emp["variantes_miniatura"] = updated
    emp["selected_thumbnail_id"] = best_v["id"]
    emp["selected_thumbnail_file"] = "miniatura_final.png"
    emp["thumbnail_png_ready"] = True
    emp["mobile_legibility_sheet"] = mobile_sheet_rel
    emp["thumbnail_suite_evaluation"] = suite_eval
    emp["updated_at"] = _now_iso()
    media_tools.atomic_write_json(emp_path, emp, indent=2)

    cur_sh, cur_sv = artifact_integrity.compute_project_script_hash(abs_dir)
    if cur_sh or os.path.isfile(artifact_integrity.manifest_path(abs_dir)):
        artifact_integrity.register_artifact(
            abs_dir, "seo", "empaque_seo.json",
            script_version=cur_sv, script_hash=cur_sh, source_script_hash=cur_sh, generation_status="vigente",
        )
        artifact_integrity.register_artifact(
            abs_dir, "thumbnail", "miniatura_final.png",
            script_version=cur_sv, script_hash=cur_sh, source_script_hash=cur_sh, generation_status="vigente",
        )

    return {
        "ok": True,
        "dispatch_mode": "single_compound_batch",
        "batches_dispatched": 1,
        "generations_executed": len(updated),
        "engine": NANO_BANANA_MODEL,
        "folder": folder,
        "rejected_candidates": last_match.get("rejected_candidates") or [],
        "variantes_miniatura": updated,
        "mobile_legibility_sheet": mobile_sheet_rel,
        "suite_evaluation": suite_eval,
        "selected_thumbnail_id": best_v["id"],
    }
