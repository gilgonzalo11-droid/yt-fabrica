"""Offline, evidence-first narrative analysis. No model, network or image generation.

Extractive conclusions retain complete clauses, negation, narrative role and source
coordinates. Relations are explicit discourse links, never keyword co-occurrence.
Unknown is preferable to fabricating an explanation. This is not general NLU.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

VERSION = "f13_editorial_v1"


def fold(value):
    return unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode().lower()


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def read_json(path, default=None):
    path = Path(path)
    if not path.is_file():
        return {} if default is None else default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_artifact(path, value):
    """Atomic writes; a content-addressed SHA-256 backup precedes every overwrite."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if path.exists():
        old = path.read_bytes()
        if old == data:
            return str(path)
        sha = hashlib.sha256(old).hexdigest()
        backup = path.parent / ".editorial_backups" / (path.name + "." + sha)
        backup.parent.mkdir(exist_ok=True)
        if not backup.exists():
            shutil.copy2(path, backup)
        if hashlib.sha256(backup.read_bytes()).hexdigest() != sha:
            raise ValueError("Backup SHA-256 inválido")
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False)
    try:
        with tmp:
            tmp.write(data)
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return str(path)


def _blocks_from_guion_txt(txt_path: Path) -> list[dict]:
    """Parse modern F13 `guion.txt` markdown chapters into structured editorial blocks."""
    if not txt_path.is_file():
        return []
    raw = txt_path.read_text(encoding="utf-8", errors="ignore")
    blocks: list[dict] = []
    cur_title = "Apertura"
    cur_lines: list[str] = []

    def _flush() -> None:
        body = " ".join(l.strip() for l in cur_lines if l.strip()).strip()
        if not body:
            return
        idx = len(blocks) + 1
        tl = fold(cur_title)
        if idx == 1:
            beat = "hook"
        elif any(k in tl for k in ("filtro", "paso", "regla", "brujula", "protocolo", "solucion")):
            beat = "protocolo"
        elif any(k in tl for k in ("callback", "cierre", "final")):
            beat = "cierre"
        elif any(k in tl for k in ("paradoja", "contraste", "costo")):
            beat = "contraste"
        else:
            beat = "explicacion"
        blocks.append({"block_id": f"CH{idx:02}", "beat_type": beat, "narracion_exacta": body})

    for line in raw.splitlines():
        s = line.strip()
        if s.startswith("## "):
            _flush()
            cur_title = s[3:].strip()
            cur_lines = []
        elif s.startswith("# "):
            continue
        elif s:
            cur_lines.append(re.sub(r"^\[[^\]]+\]:\s*", "", s))
    _flush()
    return blocks


def analyze_episode(project_dir="", *, script=None, title="", description="", project_id=""):
    root = Path(project_dir).resolve() if project_dir else None
    if script is None:
        script = read_json(root / "guion_estructurado.json") if root else {}
        if (not isinstance(script, dict) or not script.get("blocks")) and root:
            txt_blocks = _blocks_from_guion_txt(root / "guion.txt")
            if txt_blocks:
                seo_doc = read_json(root / "seo.json") or {}
                script = {
                    "tema": seo_doc.get("title") or root.name,
                    "idea": {"tema": seo_doc.get("title") or root.name},
                    "blocks": txt_blocks,
                }
    if not isinstance(script, dict):
        raise ValueError("Guion inválido")
    blocks = script.get("blocks") or []
    if not isinstance(blocks, list):
        raise ValueError("blocks debe ser una lista")
    idea = script.get("idea") or {}
    packaging = (read_json(root / "empaque_seo.json") or read_json(root / "seo.json") or {}) if root else {}
    title = title or packaging.get("titulo_ganador") or packaging.get("title") or idea.get("tema") or script.get("tema") or ""
    description = description or packaging.get("descripcion") or packaging.get("description") or ""
    evidence = []

    def add(path, text, beat="", kind="narration", block_id=None):
        if not isinstance(text, str) or not text.strip():
            return None
        item = {"id": f"E{len(evidence)+1:03}", "path": path, "quote": text.strip(),
                "beat": beat, "kind": kind, "block_id": block_id}
        evidence.append(item)
        return item

    metadata = {k: add(f"$.idea.{k}", v, kind="editorial_metadata") for k, v in idea.items() if isinstance(v, str)}
    if not metadata.get("tema"):
        metadata["tema"] = add("$.tema", script.get("tema"), kind="editorial_metadata")
    for i, block in enumerate(blocks):
        if not isinstance(block, dict):
            continue
        beat = fold(block.get("beat_type"))
        bid = block.get("block_id") or f"B{i+1:02}"
        for key in ("narracion_exacta", "texto_pantalla", "objetivo_emocional", "accion", "lugar", "composicion_visual", "personaje"):
            kind = "narration" if key == "narracion_exacta" else ("screen" if key == "texto_pantalla" else "visual_metadata")
            add(f"$.blocks[{i}].{key}", block.get(key), beat, kind, bid)
    narr = [e for e in evidence if e["kind"] == "narration"]
    relations = []
    for e in narr:
        # Preserve the whole statement; don't reverse cause/effect or silently remove negation.
        for sentence in re.split(r"(?<=[.!?])\s+", e["quote"]):
            for pattern, kind, orientation in (
                (r"\b(porque|ya que|debido a)\b", "cause", "effect_then_cause"),
                (r"\b(por eso|por lo tanto|de modo que)\b", "consequence", "cause_then_effect"),
                (r"\b(pero|sino|mientras|en cambio)\b", "contrast", "left_vs_right"),
                (r"\b(cuando|si)\b", "condition", "conditional_not_universal"),
                (r"\b(te cuesta|provoca|genera|produce|se debe a)\b", "mechanism", "stated_relation"),
            ):
                m = re.search(pattern, fold(sentence))
                if m:
                    relations.append({"type": kind, "orientation": orientation, "statement": sentence,
                                      "evidence_ids": [e["id"]], "status": "explicit_in_script",
                                      "connector": m.group(), "negation_preserved": True})
    def conclusion(items, reason, status="supported_extract"):
        items = [e for e in items if e]
        return {"value": " ".join(e["quote"] for e in items) or None,
                "status": status if items else "unknown", "evidence_ids": [e["id"] for e in items],
                "reason": reason if items else "No hay evidencia suficiente en el artefacto activo."}

    def beat(*names):
        return next((e for n in names for e in narr if e["beat"] == n), None)

    def related(*types):
        ids = [r["evidence_ids"][0] for r in relations if r["type"] in types]
        return next((e for eid in ids for e in narr if e["id"] == eid), None)

    thesis = metadata.get("tesis") or beat("tesis", "explicacion", "revelacion", "desarrollo")
    conflict = beat("conflicto", "contraste") or related("contrast")
    solution = beat("protocolo", "solucion", "payoff", "cierre")
    visual = next((e for e in evidence if e["path"].endswith(".accion") and e["beat"] in ("conflicto", "contraste", "explicacion")), None)
    visual = visual or next((e for e in evidence if e["path"].endswith(".accion")), None)
    emotion = next((e for e in evidence if e["path"].endswith(".objetivo_emocional") and e["beat"] == "conflicto"), None)
    surprise = beat("revelacion", "contraste") or related("contrast")
    fields = {
        "main_topic": conclusion([metadata.get("tema")], "Tema declarado por el episodio."),
        "central_thesis": conclusion([thesis], "Tesis explícita o pasaje explicativo; conservar alcance y matices."),
        "viewer_problem": conclusion([metadata.get("problema") or beat("hook", "contexto")], "Problema declarado o situación de apertura."),
        "main_conflict": conclusion([conflict], "Oposición narrativa, no simple presencia de vocabulario."),
        "revealed_cause": conclusion([related("cause", "mechanism") or beat("explicacion")], "Relación declarada en el guion; no verificación científica externa."),
        "consequence": conclusion([related("consequence", "mechanism")], "Efecto vinculado explícitamente a una acción o causa."),
        "promised_transformation": conclusion([solution], "Acción o resolución efectivamente narrada, no beneficio inferido del título."),
        "dominant_emotion": conclusion([emotion], "Intención emocional editorial, no emoción medida en espectadores."),
        "surprising_element": conclusion([surprise], "Contraste/revelación como candidato a sorpresa; hipótesis editorial.", "editorial_hypothesis"),
        "representative_visual_moment": conclusion([visual], "Acción visual del guion vinculada a un beat."),
        "target_audience": conclusion([metadata.get("audiencia")], "Público declarado, no perfil demográfico demostrado."),
        "episode_differentiator": conclusion([metadata.get("angulo_diferencial")], "Diferencial declarado; sin comparación externa."),
    }
    editorial_intent = {
        "consumption_intent": conclusion([metadata.get("necesidad") or beat("protocolo", "solucion")],
                                        "Intención editorial inferida de la necesidad o acción propuesta.", "editorial_hypothesis"),
        "main_revelation": conclusion([beat("revelacion", "explicacion")], "Giro o explicación presentada."),
        "editorial_promise": conclusion([solution, thesis] if solution else [thesis],
                                        "Expectativa respaldada por explicación o resolución narrada."),
    }
    return {"schema_version": 1, "engine_version": VERSION,
            "project_id": project_id or (root.name if root else "inline"),
            "source": str(root / "guion_estructurado.json") if root else "inline_script",
            "script_sha256": digest(script), "title": title, "description": description,
            "fields": fields, "editorial_intent": editorial_intent, "evidence": evidence, "narrative_relations": relations,
            "unknown_fields": [k for k, v in fields.items() if v["status"] == "unknown"],
            "method": "offline_extractive_narrative_rules", "external_calls": 0,
            "limitations": ["Sin modelo semántico local: ironía, causalidad implícita y correferencias requieren revisión humana.",
                            "Respaldado por el guion no equivale a hecho científicamente validado."]}


def build_from_context(ctx):
    # Context carries the exact source, so inline scripts and episodes never share state.
    brief = analyze_episode(script=ctx.get("source_script") or {}, title=ctx["title"], description=ctx.get("source_description", ""), project_id=ctx["project_id"])
    brief["source"] = ctx.get("source_path") or "inline_script"
    return brief


def enrich_candidates(candidates, ctx, brief, audience):
    """Reuse copy generation/evaluation, adding grounded concepts BEFORE selection."""
    import thumbnail_copy_director as copy
    from thumbnail_promise_alignment import evaluate_alignment, click_potential
    out = []
    for candidate in candidates:
        item = copy.evaluate_copy(candidate, ctx)
        source = item.get("source") or {}
        if source.get("type") == "screen_label" and source.get("beat") == "hook" and item["approach"] == "CURIOSIDAD":
            item["approach"] = "IDENTIFICACION"
        alignment = evaluate_alignment(ctx["title"], item["text"], brief, source=item.get("source"))
        item["promise_alignment"] = alignment
        item["click_potential"] = click_potential(item, alignment, candidates)
        item["legacy_heuristic_score_0_100"] = item["heuristic_score_0_100"]
        item["legacy_copy_axes"] = item["axes"]
        item["axes"] = dict(item["click_potential"]["dimensions"])
        item["heuristic_score_0_100"] = item["click_potential"]["heuristic_score_0_100"]
        if not alignment["content_supported"]:
            item["discard_reasons"] = sorted(set(item["discard_reasons"] + ["editorial_unsupported"]))
        # Mining a window is not enough: a cut-off quantity/verb is not a promise.
        words = copy._tok(item["text"])
        if words and (words[-1] in copy.NUMBER_WORDS or words[-1] in copy.DANGLING_END or
                      (item.get("source", {}).get("type") == "script_window" and len(words) < 3)):
            item["discard_reasons"].append("editorial_incomplete_clause")
        if item.get("source", {}).get("type") == "script_window":
            from thumbnail_promise_alignment import normalized
            source_sentence = str(item["source"].get("evidence") or "")
            clauses = re.split(r"[.!?;:]|\bpero\b|\bsino\b", source_sentence, flags=re.I)
            if normalized(item["text"]) not in {normalized(c) for c in clauses}:
                item["discard_reasons"].append("editorial_fragment_requires_rewrite")
        item["editorial_concept"] = {
            "promise": item["text"], "psychological_approach": item["approach"],
            "content_idea": alignment["supporting_statement"], "evidence_ids": alignment["evidence_ids"],
            "emotion": (brief["fields"]["dominant_emotion"]["value"] or "curiosidad (hipótesis editorial)"),
            "audience_status": audience["preference_status"], "status": "candidate_hypothesis",
        }
        out.append(item)
    return out


def approach_coverage(brief):
    mapping = {"problema_oculto": "viewer_problem", "consecuencia_inesperada": "consequence",
               "contradiccion": "main_conflict", "revelacion": "revealed_cause", "curiosidad": "central_thesis",
               "error_comun": "viewer_problem", "transformacion": "promised_transformation", "conflicto": "main_conflict",
               "pregunta_abierta": "surprising_element", "metafora_visual": "representative_visual_moment"}
    return [{"approach": k, "field": v, "evidence_ids": brief["fields"][v]["evidence_ids"],
             "status": "explored_hypothesis" if brief["fields"][v]["value"] else "unknown_do_not_invent"}
            for k, v in mapping.items()]


def art_handoff(selection, brief, slot, art):
    """Editorial constraints supplement existing canonical art and typography directors."""
    f = brief["fields"]
    blocks = set(selection["promise_alignment"]["evidence_block_ids"])
    visual = {e["path"].rsplit(".", 1)[-1]: e["quote"] for e in brief["evidence"]
              if e["kind"] == "visual_metadata" and e["block_id"] in blocks}
    slot_art = (art.get("slot_directions") or {}).get(slot["id"], {})
    return {"central_idea": selection["editorial_concept"]["content_idea"],
            "emotion": selection["editorial_concept"]["emotion"], "conflict": f["main_conflict"]["value"],
            "visual_metaphor": visual.get("accion") or f["representative_visual_moment"]["value"],
            "protagonist_element": (art.get("scene_props") or [None])[0],
            "characters": list(slot.get("personajes") or []), "canonical_identity_locked": True,
            "setting": art.get("scene_world"), "composition": slot.get("architecture"),
            "episode_background": visual.get("lugar"), "episode_action": visual.get("accion"),
            "framing_reference": visual.get("composicion_visual"), "negative_space": slot.get("zona_texto"),
            "palette": art.get("palette_hex"), "text_effects": slot_art.get("effects"),
            "dominant_text": selection["text"], "typographic_hierarchy": selection["typography_directive"].get("dominant_word"),
            "material": selection["typography_directive"].get("materials"), "lighting": art.get("lighting_summary"),
            "evidence_ids": selection["promise_alignment"]["evidence_ids"],
            "status": "art_direction_hypothesis_requires_visual_review"}
