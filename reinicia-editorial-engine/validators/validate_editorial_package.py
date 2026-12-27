#!/usr/bin/env python3
"""
Validador local sin dependencias externas para reinicia_editorial_package.v1.
Verifica esquema, hash de narración, conteo real de palabras/WPM, catálogos F13,
alineación 1:1 de escenas, reglas de packaging y rúbrica editorial de 100 puntos.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any


ENGINE_ROOT = Path(__file__).resolve().parent.parent

VALID_CHARACTERS = {"EL_AHORA", "EL_MANANA", "EL_HOY"}
VALID_EMPHASIS_LEVELS = {"static", "low", "medium", "high", "peak"}
FORBIDDEN_UNIT_TIMING_FIELDS = (
    "start_sec", "end_sec", "start_ms", "end_ms",
    "duration_sec", "start_frame", "end_frame", "duration_frames",
)
DANGLING_SPANISH_ENDINGS = {
    "a", "al", "como", "con", "contra", "de", "del", "el", "en", "es", "esta", "este",
    "la", "las", "lo", "los", "mi", "mis", "ni", "no", "o", "para", "pero", "por",
    "que", "se", "si", "sin", "sino", "sobre", "su", "sus", "tu", "tus", "u", "un",
    "una", "unos", "unas", "y",
}
_NEGATION_WORDS = {"no", "nunca", "jamas", "jamás", "ni", "sin", "tampoco", "nada", "nadie"}
_PLACEHOLDER_LEAK_RE = re.compile(
    r"(?:^\s*(?:clave|paso|item|punto)\s*[1-5]\s*$|scroll\s+nocturno|arranco\s+el\s+lunes|"
    r"micro-?h[áa]bito\s*2m|regla\s+de\s+2\s*min|lorem\s+ipsum)",
    re.I,
)


def _norm_tokens(text: str) -> list[str]:
    decomposed = unicodedata.normalize("NFD", str(text or "").casefold())
    plain = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return re.findall(r"[a-z0-9]+", plain)


def _is_contiguous_subsequence(needle: list[str], haystack: list[str], start_at: int = 0) -> int:
    if not needle:
        return -1
    n_len = len(needle)
    h_len = len(haystack)
    for i in range(max(0, start_at), h_len - n_len + 1):
        if haystack[i:i + n_len] == needle:
            return i
    return -1


def _screen_text_drops_negation(screen_text: str, source_fragment: str) -> bool:
    """Detect blatant negation loss when screen_text copies the positive predicate of a negated fragment."""
    s_toks = _norm_tokens(screen_text)
    f_toks = _norm_tokens(source_fragment)
    if len(s_toks) < 3 or len(f_toks) < 4:
        return False
    if any(t in _NEGATION_WORDS for t in s_toks):
        return False
    for idx, tok in enumerate(f_toks[:-2]):
        if tok in _NEGATION_WORDS:
            window_after = f_toks[idx + 1:idx + 9]
            overlap = [t for t in s_toks if len(t) >= 3 and t in window_after]
            if len(overlap) >= 3 and s_toks[0] in window_after[:4]:
                return True
    return False


def _find_placeholder_in_props(obj: Any) -> str:
    if isinstance(obj, str):
        if _PLACEHOLDER_LEAK_RE.search(obj.strip()):
            return obj.strip()[:50]
        return ""
    if isinstance(obj, dict):
        for k, v in obj.items():
            hit = _find_placeholder_in_props(v)
            if hit:
                return f"{k}={hit}"
    elif isinstance(obj, list):
        for it in obj:
            hit = _find_placeholder_in_props(it)
            if hit:
                return hit
    return ""
WPM_MAP = {
    "edge-tts": 148.0,
    "kokoro-local": 127.0,
    "provisional": 150.0,
}

REQUIRED_TOP_LEVEL = [
    "contract_version",
    "metadata",
    "target_duration",
    "sources",
    "packaging",
    "continuity_ledger",
    "spoken_narration",
    "visual_direction",
    "audio_direction",
    "evaluations",
    "readable_script",
]


def _load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def compute_narration_sha256(blocks: list[dict[str, Any]]) -> str:
    joined = "\n".join(str(b.get("narracion_exacta", "")) for b in blocks)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def count_words(text: str) -> int:
    return len(str(text or "").split())


def validate_package(pkg: Any, engine_root: Path = ENGINE_ROOT) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if not isinstance(pkg, dict):
        return {
            "valid": False,
            "errors": ["El paquete debe ser un objeto JSON en la raíz."],
            "warnings": [],
            "summary": {},
        }

    catalogs = _load_json(engine_root / "knowledge" / "f13_catalogs.json")
    rubric = _load_json(engine_root / "rubrics" / "editorial_rubric_100.json")

    valid_components = set(catalogs.get("components", []))
    field_groups = catalogs.get("component_required_field_groups", {})
    valid_styles = set(catalogs.get("valid_style_ids", []))
    valid_units = set(catalogs.get("narrative_units", []))
    valid_transitions = set(catalogs.get("valid_transitions", []))
    valid_cameras = set(catalogs.get("valid_camera_motions", []))
    valid_elem_anims = set(catalogs.get("element_animations", []))
    valid_engines = set(catalogs.get("valid_engines", []))
    valid_music = set(catalogs.get("music_acts", []))
    valid_sfx = set(catalogs.get("sfx_catalog", []))

    for key in REQUIRED_TOP_LEVEL:
        if key not in pkg:
            errors.append(f"Falta sección obligatoria de nivel superior: '{key}'.")

    if pkg.get("contract_version") != "reinicia_editorial_package.v1":
        errors.append(
            f"contract_version inválido: '{pkg.get('contract_version')}' (esperado 'reinicia_editorial_package.v1')."
        )

    # Metadata
    meta = pkg.get("metadata")
    if isinstance(meta, dict):
        for mk in ("episode_slug", "tema", "language", "channel", "created_at", "generated_with", "tool_capabilities"):
            if mk not in meta:
                errors.append(f"metadata.{mk} es obligatorio.")
        if meta.get("language") != "es-419":
            errors.append(f"metadata.language debe ser 'es-419', recibido '{meta.get('language')}'.")
        if meta.get("channel") != "REINICIA":
            errors.append(f"metadata.channel debe ser 'REINICIA', recibido '{meta.get('channel')}'.")
        tc = meta.get("tool_capabilities")
        if not isinstance(tc, dict):
            errors.append("metadata.tool_capabilities debe ser un objeto.")
        else:
            for tk in ("web_search_used", "python_validator_executed", "limitations_declared"):
                if tk not in tc:
                    errors.append(f"metadata.tool_capabilities.{tk} es obligatorio.")
    else:
        errors.append("metadata debe ser un objeto.")

    # Target duration & WPM
    td = pkg.get("target_duration")
    target_words = 0
    calibrated_wpm = 148.0
    if isinstance(td, dict):
        for tk in (
            "target_duration_min",
            "voice_provider",
            "calibrated_wpm",
            "wpm_source",
            "target_words",
            "min_words",
            "max_words",
            "estimated_duration_sec",
        ):
            if tk not in td:
                errors.append(f"target_duration.{tk} es obligatorio.")
        dur_min = td.get("target_duration_min")
        if not isinstance(dur_min, (int, float)) or not (8.0 <= float(dur_min) <= 20.0):
            errors.append(f"target_duration.target_duration_min fuera de rango 8.0–20.0: {dur_min}.")
        vp = td.get("voice_provider")
        if vp not in WPM_MAP:
            errors.append(f"target_duration.voice_provider inválido: '{vp}'. Válidos: {sorted(WPM_MAP)}.")
        else:
            expected_wpm = WPM_MAP[vp]
            calibrated_wpm = float(td.get("calibrated_wpm", 0))
            if abs(calibrated_wpm - expected_wpm) > 0.5:
                errors.append(
                    f"target_duration.calibrated_wpm={calibrated_wpm} no coincide con {vp}={expected_wpm}."
                )
        target_words = int(td.get("target_words", 0) or 0)
        if target_words < 800:
            errors.append(f"target_duration.target_words demasiado bajo para 8–20 min: {target_words}.")
    else:
        errors.append("target_duration debe ser un objeto.")

    # Sources
    sources = pkg.get("sources")
    if isinstance(sources, dict):
        for sk in ("verified_sources", "unverified_or_pending", "audience_questions"):
            if sk not in sources or not isinstance(sources.get(sk), list):
                errors.append(f"sources.{sk} debe ser una lista.")
        if isinstance(sources.get("audience_questions"), list) and len(sources["audience_questions"]) < 1:
            errors.append("sources.audience_questions debe tener al menos 1 pregunta.")
    else:
        errors.append("sources debe ser un objeto.")

    # Packaging
    pack = pkg.get("packaging")
    if isinstance(pack, dict):
        for pk in ("selected_id", "selection_reason", "description", "tags", "candidates", "hook_candidates", "selected_hook_id"):
            if pk not in pack:
                errors.append(f"packaging.{pk} es obligatorio.")
        cands = pack.get("candidates", [])
        if not isinstance(cands, list) or len(cands) != 3:
            errors.append(f"packaging.candidates debe tener exactamente 3 candidatos (M1..M3), encontrados {len(cands) if isinstance(cands, list) else 'no-lista'}.")
        else:
            seen_ids = set()
            seen_titles = set()
            for idx, c in enumerate(cands):
                if not isinstance(c, dict):
                    errors.append(f"packaging.candidates[{idx}] debe ser objeto.")
                    continue
                cid = c.get("id")
                seen_ids.add(cid)
                title = str(c.get("title", "")).strip()
                thumb_text = str(c.get("text", "")).strip()
                if not title or len(title) > 100:
                    errors.append(f"packaging.candidates[{cid}].title inválido o > 100 chars ({len(title)}).")
                if not thumb_text or len(thumb_text) > 45:
                    errors.append(f"packaging.candidates[{cid}].text inválido o > 45 chars ({len(thumb_text)}).")
                if title.lower() in seen_titles:
                    errors.append(f"packaging.candidates tiene título duplicado: '{title}'.")
                seen_titles.add(title.lower())
                for req_cf in ("concept", "action", "composition", "emotion", "characters", "reason", "evidence_ids", "hypothesis"):
                    if req_cf not in c:
                        errors.append(f"packaging.candidates[{cid}].{req_cf} es obligatorio.")
            if seen_ids != {"M1", "M2", "M3"}:
                errors.append(f"packaging.candidates IDs deben ser M1, M2, M3; encontrados: {sorted(map(str, seen_ids))}.")
            if pack.get("selected_id") not in seen_ids:
                errors.append(f"packaging.selected_id '{pack.get('selected_id')}' no está en candidates.")
        hooks = pack.get("hook_candidates", [])
        if not isinstance(hooks, list) or not (3 <= len(hooks) <= 10):
            errors.append("packaging.hook_candidates debe tener entre 3 y 10 candidatos.")
        else:
            hook_ids = {h.get("hook_id") for h in hooks if isinstance(h, dict)}
            if pack.get("selected_hook_id") not in hook_ids:
                errors.append(f"packaging.selected_hook_id '{pack.get('selected_hook_id')}' no coincide con hook_candidates.")
    else:
        errors.append("packaging debe ser un objeto.")

    # Continuity ledger
    ledger = pkg.get("continuity_ledger")
    if isinstance(ledger, dict):
        for lk in ("central_thesis", "open_promises", "resolved_promises", "explained_concepts", "characters_arc", "visual_metaphors", "pending_payoffs"):
            if lk not in ledger:
                errors.append(f"continuity_ledger.{lk} es obligatorio.")
        if isinstance(ledger.get("pending_payoffs"), list) and len(ledger["pending_payoffs"]) > 0:
            errors.append(f"continuity_ledger.pending_payoffs debe estar vacío al cierre; quedan {len(ledger['pending_payoffs'])}.")
    else:
        errors.append("continuity_ledger debe ser un objeto.")

    # Spoken narration
    sn = pkg.get("spoken_narration")
    blocks: list[dict[str, Any]] = []
    block_personaje: dict[str, str] = {}
    actual_words = 0
    if isinstance(sn, dict):
        if sn.get("narration_locked") is not True:
            errors.append("spoken_narration.narration_locked debe ser true.")
        raw_blocks = sn.get("blocks")
        if not isinstance(raw_blocks, list) or not (4 <= len(raw_blocks) <= 60):
            errors.append("spoken_narration.blocks debe ser una lista de entre 4 y 60 bloques.")
        else:
            blocks = raw_blocks
            seen_block_ids: set[str] = set()
            for idx, b in enumerate(blocks):
                if not isinstance(b, dict):
                    errors.append(f"spoken_narration.blocks[{idx}] debe ser objeto.")
                    continue
                bid = b.get("block_id")
                if not bid or not isinstance(bid, str):
                    errors.append(f"spoken_narration.blocks[{idx}].block_id inválido.")
                elif bid in seen_block_ids:
                    errors.append(f"block_id duplicado en spoken_narration: '{bid}'.")
                else:
                    seen_block_ids.add(bid)
                pers = b.get("personaje")
                if pers not in VALID_CHARACTERS:
                    errors.append(f"Bloque {bid}: personaje inválido '{pers}'. Válidos: {sorted(VALID_CHARACTERS)}.")
                elif bid:
                    block_personaje[bid] = pers
                for bk in ("beat_type", "narracion_exacta", "proposito_narrativo", "objetivo_emocional", "texto_pantalla", "transicion"):
                    if bk not in b or not str(b.get(bk, "")).strip():
                        errors.append(f"Bloque {bid}: falta campo obligatorio no vacío '{bk}'.")
                b_screen = count_words(str(b.get("texto_pantalla", "")))
                if b_screen > 9:
                    errors.append(f"Bloque {bid}: texto_pantalla excede 9 palabras ({b_screen}).")
                if b.get("transicion") and b.get("transicion") not in valid_transitions:
                    errors.append(f"Bloque {bid}: transición inválida '{b.get('transicion')}'.")
                actual_words += count_words(str(b.get("narracion_exacta", "")))

            expected_sha = compute_narration_sha256(blocks)
            if sn.get("narration_sha256") != expected_sha:
                errors.append(
                    f"spoken_narration.narration_sha256 no coincide: recibido '{sn.get('narration_sha256')}', calculado '{expected_sha}'."
                )
            declared_words = sn.get("total_words")
            if declared_words != actual_words:
                errors.append(
                    f"spoken_narration.total_words={declared_words} no coincide con conteo real={actual_words}."
                )
            if target_words > 0:
                ratio = actual_words / target_words
                if not (0.80 <= ratio <= 1.30):
                    errors.append(
                        f"Conteo real de palabras ({actual_words}) fuera de 0.80x–1.30x de target_words ({target_words}, ratio={ratio:.2f})."
                    )
            if isinstance(td, dict):
                min_w = td.get("min_words")
                max_w = td.get("max_words")
                if isinstance(min_w, int) and actual_words < min_w:
                    errors.append(f"Conteo real ({actual_words}) < target_duration.min_words ({min_w}).")
                if isinstance(max_w, int) and actual_words > max_w:
                    errors.append(f"Conteo real ({actual_words}) > target_duration.max_words ({max_w}).")
            est_min = (actual_words / calibrated_wpm) if calibrated_wpm > 0 else 0
            if not (8.0 <= est_min <= 20.0):
                errors.append(
                    f"Duración real estimada ({est_min:.2f} min a {calibrated_wpm} WPM) fuera del rango 8.0–20.0 min."
                )
    else:
        errors.append("spoken_narration debe ser un objeto.")

    # Visual direction
    vd = pkg.get("visual_direction")
    block_text_by_id: dict[str, str] = {
        str(b.get("block_id")): str(b.get("narracion_exacta", ""))
        for b in blocks
        if isinstance(b, dict) and b.get("block_id")
    }
    visual_units_count = 0
    if isinstance(vd, dict):
        if vd.get("style_id") not in valid_styles:
            errors.append(f"visual_direction.style_id inválido: '{vd.get('style_id')}'.")
        scenes = vd.get("scenes")
        if not isinstance(scenes, list):
            errors.append("visual_direction.scenes debe ser una lista.")
        else:
            if blocks and len(scenes) != len(blocks):
                errors.append(
                    f"Desalineación 1:1: {len(blocks)} bloques narrativos vs {len(scenes)} escenas visuales."
                )
            for idx, sc in enumerate(scenes):
                if not isinstance(sc, dict):
                    errors.append(f"visual_direction.scenes[{idx}] debe ser objeto.")
                    continue
                bid = sc.get("block_id")
                if idx < len(blocks) and bid != blocks[idx].get("block_id"):
                    errors.append(
                        f"Escena[{idx}] block_id='{bid}' no coincide en orden 1:1 con bloque '{blocks[idx].get('block_id')}'."
                    )
                comp = sc.get("component")
                if comp not in valid_components:
                    errors.append(f"Escena {bid}: component inexistente '{comp}'.")
                if sc.get("narrative_unit") not in valid_units:
                    errors.append(f"Escena {bid}: narrative_unit inválido '{sc.get('narrative_unit')}'.")
                if sc.get("camera") not in valid_cameras:
                    errors.append(f"Escena {bid}: camera inválido '{sc.get('camera')}'.")
                if sc.get("transition") not in valid_transitions:
                    errors.append(f"Escena {bid}: transition inválido '{sc.get('transition')}'.")
                if sc.get("element_animation") not in valid_elem_anims:
                    errors.append(f"Escena {bid}: element_animation inválido '{sc.get('element_animation')}'.")
                if sc.get("engine") not in valid_engines:
                    errors.append(f"Escena {bid}: engine inválido '{sc.get('engine')}'.")
                chars = sc.get("characters")
                if not isinstance(chars, list) or not chars:
                    errors.append(f"Escena {bid}: characters debe ser lista no vacía.")
                else:
                    bad_chars = [c for c in chars if c not in VALID_CHARACTERS]
                    if bad_chars:
                        errors.append(f"Escena {bid}: personajes inválidos {bad_chars}.")
                    if bid in block_personaje and block_personaje[bid] not in chars:
                        errors.append(
                            f"Escena {bid}: characters {chars} no incluye al personaje narrador '{block_personaje[bid]}'."
                        )
                sc_words = count_words(str(sc.get("screen_text", "")))
                if sc_words > 9:
                    errors.append(
                        f"Escena {bid}: screen_text excede 9 palabras ({sc_words}); usar visual_direction.units para frases completas o dejarlo vacío."
                    )
                props = sc.get("properties")
                if not isinstance(props, dict):
                    errors.append(f"Escena {bid}: properties debe ser un objeto.")
                elif comp in field_groups:
                    for group in field_groups[comp]:
                        if "image_src" in group:
                            continue
                        if not any(bool(props.get(k)) for k in group):
                            errors.append(
                                f"Escena {bid} ({comp}): properties requiere al menos una clave con valor de {group}."
                            )

        # Optional unit-level audiovisual direction (compatible v1 extension)
        v_units = vd.get("visual_units")
        if v_units is not None:
            if not isinstance(v_units, list) or not (1 <= len(v_units) <= 240):
                errors.append("visual_direction.visual_units debe ser una lista de entre 1 y 240 unidades.")
            else:
                visual_units_count = len(v_units)
                seen_unit_ids: set[str] = set()
                block_cursors: dict[str, int] = {}
                block_tokens_cache: dict[str, list[str]] = {
                    bid_k: _norm_tokens(txt_v) for bid_k, txt_v in block_text_by_id.items()
                }
                req_unit_fields = (
                    "unit_id", "block_id", "narration_fragment", "narrative_intent",
                    "concept", "emotion", "component", "properties", "screen_text",
                    "visual_action", "camera", "transition", "continuity_with_prev",
                    "emphasis", "sfx", "alternatives",
                )
                for u_idx, unit in enumerate(v_units):
                    if not isinstance(unit, dict):
                        errors.append(f"visual_direction.visual_units[{u_idx}] debe ser objeto.")
                        continue
                    uid = str(unit.get("unit_id") or "").strip()
                    if not uid:
                        errors.append(f"visual_units[{u_idx}]: falta unit_id.")
                        uid = f"idx_{u_idx}"
                    elif uid in seen_unit_ids:
                        errors.append(f"visual_units: unit_id duplicado '{uid}'.")
                    else:
                        seen_unit_ids.add(uid)

                    # Forbid invented definitive timestamps (F13 derives timing from real audio/word_timestamps)
                    for bad_t in FORBIDDEN_UNIT_TIMING_FIELDS:
                        if bad_t in unit and unit.get(bad_t) is not None:
                            errors.append(
                                f"Unidad {uid}: no debe inventar campo de tiempo definitivo '{bad_t}'; F13 resuelve duración desde el audio real."
                            )

                    for rk in req_unit_fields:
                        if rk not in unit:
                            errors.append(f"Unidad {uid}: falta campo obligatorio '{rk}'.")

                    ubid = str(unit.get("block_id") or "").strip()
                    if blocks and ubid not in block_text_by_id:
                        errors.append(f"Unidad {uid}: block_id '{ubid}' no existe en spoken_narration.blocks.")

                    frag = str(unit.get("narration_fragment") or "").strip()
                    if not frag:
                        errors.append(f"Unidad {uid}: narration_fragment no puede estar vacío.")
                    elif ubid in block_tokens_cache:
                        f_toks = _norm_tokens(frag)
                        b_toks = block_tokens_cache[ubid]
                        cur_pos = block_cursors.get(ubid, 0)
                        found_at = _is_contiguous_subsequence(f_toks, b_toks, cur_pos)
                        if found_at < 0:
                            found_any = _is_contiguous_subsequence(f_toks, b_toks, 0)
                            if found_any < 0:
                                errors.append(
                                    f"Unidad {uid}: narration_fragment no coincide literalmente con la narración del bloque '{ubid}'."
                                )
                            else:
                                warnings.append(
                                    f"Unidad {uid}: narration_fragment aparece fuera de orden secuencial dentro del bloque '{ubid}'."
                                )
                        else:
                            block_cursors[ubid] = found_at + len(f_toks)

                    u_comp = unit.get("component")
                    if u_comp not in valid_components:
                        errors.append(f"Unidad {uid}: component inexistente '{u_comp}'.")
                    if unit.get("narrative_unit") is not None and unit.get("narrative_unit") not in valid_units:
                        errors.append(f"Unidad {uid}: narrative_unit inválido '{unit.get('narrative_unit')}'.")
                    if unit.get("camera") not in valid_cameras:
                        errors.append(f"Unidad {uid}: camera inválido '{unit.get('camera')}'.")
                    if unit.get("transition") not in valid_transitions:
                        errors.append(f"Unidad {uid}: transition inválido '{unit.get('transition')}'.")
                    if unit.get("engine") is not None and unit.get("engine") not in valid_engines:
                        errors.append(f"Unidad {uid}: engine inválido '{unit.get('engine')}'.")
                    if unit.get("element_animation") is not None and unit.get("element_animation") not in valid_elem_anims:
                        errors.append(f"Unidad {uid}: element_animation inválido '{unit.get('element_animation')}'.")

                    u_chars = unit.get("characters")
                    if u_chars is not None:
                        if not isinstance(u_chars, list) or not u_chars or any(c not in VALID_CHARACTERS for c in u_chars):
                            errors.append(f"Unidad {uid}: characters inválido {u_chars}.")

                    u_st = unit.get("screen_text")
                    if not isinstance(u_st, str):
                        errors.append(f"Unidad {uid}: screen_text debe ser string (puede estar vacío si es puramente visual).")
                    else:
                        u_st_clean = u_st.strip()
                        u_st_words = count_words(u_st_clean)
                        if u_st_words > 12:
                            errors.append(f"Unidad {uid}: screen_text excede 12 palabras ({u_st_words}).")
                        if u_st_words >= 2:
                            last_w = u_st_clean.split()[-1].lower().strip(".,;:!?¡¿—-")
                            if last_w in DANGLING_SPANISH_ENDINGS:
                                errors.append(
                                    f"Unidad {uid}: screen_text termina en conector incompleto ('{u_st_clean}')."
                                )
                        if u_st_clean and frag and _screen_text_drops_negation(u_st_clean, frag):
                            errors.append(
                                f"Unidad {uid}: screen_text ('{u_st_clean}') omite una negación presente en narration_fragment."
                            )

                    u_emph = unit.get("emphasis")
                    if isinstance(u_emph, str):
                        if u_emph.strip().lower() not in VALID_EMPHASIS_LEVELS:
                            errors.append(f"Unidad {uid}: emphasis inválido '{u_emph}'.")
                    elif isinstance(u_emph, dict):
                        lvl = str(u_emph.get("level") or "medium").strip().lower()
                        if lvl not in VALID_EMPHASIS_LEVELS:
                            errors.append(f"Unidad {uid}: emphasis.level inválido '{lvl}'.")
                    else:
                        errors.append(f"Unidad {uid}: emphasis debe ser string ('low'|'medium'|'high'|'peak'|'static') u objeto.")

                    u_sfx = unit.get("sfx")
                    if isinstance(u_sfx, str):
                        if u_sfx.strip() and u_sfx.strip() not in valid_sfx:
                            errors.append(f"Unidad {uid}: sfx inexistente '{u_sfx}'.")
                    elif isinstance(u_sfx, list):
                        for s_item in u_sfx:
                            if not isinstance(s_item, str) or (s_item.strip() and s_item.strip() not in valid_sfx):
                                errors.append(f"Unidad {uid}: sfx inexistente '{s_item}'.")
                    else:
                        errors.append(f"Unidad {uid}: sfx debe ser string o lista de strings.")

                    u_alts = unit.get("alternatives")
                    if not isinstance(u_alts, list) or len(u_alts) > 4:
                        errors.append(f"Unidad {uid}: alternatives debe ser una lista de hasta 4 componentes registrados.")
                    else:
                        for alt in u_alts:
                            if alt not in valid_components:
                                errors.append(f"Unidad {uid}: alternativa inexistente '{alt}'.")

                    u_props = unit.get("properties")
                    if not isinstance(u_props, dict):
                        errors.append(f"Unidad {uid}: properties debe ser un objeto.")
                    else:
                        leak = _find_placeholder_in_props(u_props)
                        if leak:
                            errors.append(f"Unidad {uid}: properties contiene placeholder prohibido ({leak}).")
                        if u_comp in field_groups:
                            for group in field_groups[u_comp]:
                                if "image_src" in group:
                                    continue
                                has_val = any(bool(u_props.get(k)) for k in group)
                                if not has_val and "title" in group and isinstance(u_st, str) and u_st.strip():
                                    has_val = True
                                if not has_val:
                                    errors.append(
                                        f"Unidad {uid} ({u_comp}): properties requiere al menos una clave con valor de {group}."
                                    )

                # Optional continuity sequences check
                v_seqs = vd.get("sequences")
                if v_seqs is not None:
                    if not isinstance(v_seqs, list):
                        errors.append("visual_direction.sequences debe ser una lista.")
                    else:
                        for s_i, seq_obj in enumerate(v_seqs):
                            if not isinstance(seq_obj, dict):
                                errors.append(f"visual_direction.sequences[{s_i}] debe ser objeto.")
                                continue
                            u_ids = seq_obj.get("unit_ids")
                            if not isinstance(u_ids, list) or len(u_ids) < 2:
                                errors.append(f"visual_direction.sequences[{s_i}].unit_ids debe listar al menos 2 unidades.")
                            else:
                                missing_u = [x for x in u_ids if x not in seen_unit_ids]
                                if missing_u:
                                    errors.append(f"visual_direction.sequences[{s_i}] refiere unit_ids inexistentes: {missing_u}.")
    else:
        errors.append("visual_direction debe ser un objeto.")

    canonical_units_count = 0
    if isinstance(vd, dict) and 'units' in vd:
        val_dir = str(Path(__file__).resolve().parent)
        if val_dir not in sys.path:
            sys.path.insert(0, val_dir)
        from semantic_units import validate_units
        try:
            validated_u = validate_units(vd['units'], blocks, catalogs)
            canonical_units_count = len(validated_u)
        except (ValueError, TypeError, KeyError) as exc:
            errors.append('visual_direction.units: ' + str(exc))

    # Audio direction
    ad = pkg.get("audio_direction")
    if isinstance(ad, dict):
        if ad.get("timing_is_provisional_until_f13_tts") is not True:
            errors.append("audio_direction.timing_is_provisional_until_f13_tts debe ser true.")
        macts = ad.get("music_acts")
        if not isinstance(macts, dict) or not macts:
            errors.append("audio_direction.music_acts debe ser un objeto no vacío.")
        else:
            for act_name, track in macts.items():
                if track not in valid_music:
                    errors.append(f"audio_direction.music_acts['{act_name}']='{track}' no existe en music_acts del catálogo.")
        cues = ad.get("cues")
        if not isinstance(cues, list) or not cues:
            errors.append("audio_direction.cues debe ser una lista no vacía.")
        else:
            for idx, cue in enumerate(cues):
                if not isinstance(cue, dict):
                    errors.append(f"audio_direction.cues[{idx}] debe ser objeto.")
                    continue
                sfx = cue.get("sfx")
                if sfx not in valid_sfx:
                    errors.append(f"audio_direction.cues[{idx}] sfx inexistente: '{sfx}'.")
                if blocks and cue.get("block_id") not in block_personaje:
                    errors.append(f"audio_direction.cues[{idx}] block_id '{cue.get('block_id')}' no existe en bloques.")
    else:
        errors.append("audio_direction debe ser un objeto.")

    # Evaluations / Rubric
    ev = pkg.get("evaluations")
    if isinstance(ev, dict):
        criteria_defs = rubric.get("criteria", [])
        rubric_sum = sum(c["max_points"] for c in criteria_defs)
        if rubric_sum != 100:
            errors.append(f"Error interno de rúbrica: suma de max_points={rubric_sum} != 100.")
        cs = ev.get("criteria_scores")
        if not isinstance(cs, dict):
            errors.append("evaluations.criteria_scores debe ser un objeto.")
        else:
            calc_total = 0.0
            for cdef in criteria_defs:
                cid = cdef["id"]
                if cid not in cs or not isinstance(cs[cid], dict):
                    errors.append(f"evaluations.criteria_scores falta criterio '{cid}'.")
                    continue
                sc_val = cs[cid].get("score")
                if not isinstance(sc_val, (int, float)) or not (0 <= sc_val <= cdef["max_points"]):
                    errors.append(
                        f"evaluations.criteria_scores['{cid}'].score={sc_val} fuera de 0..{cdef['max_points']}."
                    )
                else:
                    calc_total += float(sc_val)
                if not str(cs[cid].get("evidence", "")).strip():
                    errors.append(f"evaluations.criteria_scores['{cid}'].evidence no puede estar vacío.")
            declared_total = ev.get("total_score")
            if not isinstance(declared_total, (int, float)) or abs(float(declared_total) - calc_total) > 0.01:
                errors.append(
                    f"evaluations.total_score={declared_total} no coincide con la suma de criterios={calc_total}."
                )
        crit_defects = ev.get("critical_defects", [])
        approved = ev.get("approved")
        if isinstance(crit_defects, list) and len(crit_defects) > 0 and approved is True:
            errors.append("evaluations.approved NO puede ser true cuando existen critical_defects abiertos.")
        if isinstance(ev.get("total_score"), (int, float)) and float(ev["total_score"]) < 90 and approved is True:
            errors.append("evaluations.approved NO puede ser true cuando total_score < 90.")
    else:
        errors.append("evaluations debe ser un objeto.")

    # Readable script
    rs = pkg.get("readable_script")
    if not isinstance(rs, str) or len(rs.strip()) < 200:
        errors.append("readable_script debe ser un string legible de al menos 200 caracteres.")

    est_minutes = round((actual_words / calibrated_wpm), 2) if calibrated_wpm > 0 else 0.0
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "summary": {
            "episode_slug": meta.get("episode_slug") if isinstance(meta, dict) else None,
            "blocks_count": len(blocks),
            "units_count": canonical_units_count,
            "visual_units_count": visual_units_count,
            "total_directed_units": canonical_units_count + visual_units_count,
            "actual_words": actual_words,
            "calibrated_wpm": calibrated_wpm,
            "estimated_duration_min": est_minutes,
            "rubric_score": ev.get("total_score") if isinstance(ev, dict) else None,
            "approved": ev.get("approved") if isinstance(ev, dict) else None,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Valida un paquete JSON reinicia_editorial_package.v1")
    parser.add_argument("package_path", type=Path, help="Ruta al archivo JSON del paquete editorial")
    args = parser.parse_args(argv)

    if not args.package_path.exists():
        print(json.dumps({"valid": False, "errors": [f"Archivo no encontrado: {args.package_path}"]}, ensure_ascii=False, indent=2))
        return 1

    try:
        pkg = _load_json(args.package_path)
    except Exception as exc:
        print(json.dumps({"valid": False, "errors": [f"JSON inválido: {exc}"]}, ensure_ascii=False, indent=2))
        return 1

    result = validate_package(pkg)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
