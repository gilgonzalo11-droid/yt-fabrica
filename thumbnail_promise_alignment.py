"""Title + thumbnail promise validator; evidence is local, scores are not CTR."""
from __future__ import annotations
import re
from thumbnail_editorial_intelligence import fold

WEIGHTS = {"content_relevance": 25, "curiosity": 25, "immediate_clarity": 20,
           "differentiation": 15, "promise_credibility": 15}
STOP = set("el la los las un una lo de del a al en con para por que y o tu tus te se es no si como mas ya |".split())


def tokens(text):
    return [x for x in re.findall(r"[a-z]+|\d+", fold(text)) if x not in STOP]


_ES_TENS = {
    "veintiuno": 21, "veintidos": 22, "veintitres": 23, "veinticuatro": 24, "veinticinco": 25,
    "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29,
    "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90,
}
_ES_UNITS = {"uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9}


def _digitize_es_percentages(s: str) -> str:
    """Convert Spanish spelled-out percentages ('cuarenta y seis por ciento' -> '46 por ciento')."""
    f = fold(s)
    def _rep_comp(m):
        return f"{_ES_TENS[m.group(1)] + _ES_UNITS[m.group(2)]} por ciento"
    f = re.sub(r"\b(treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa)\s+y\s+(uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve)\s+por\s+ciento\b", _rep_comp, f)
    def _rep_single(m):
        return f"{_ES_TENS[m.group(1)]} por ciento"
    f = re.sub(r"\b(" + "|".join(_ES_TENS) + r")\s+por\s+ciento\b", _rep_single, f)
    return f


def normalized(text):
    # Share existing number normalization, including spelled-out script numbers & percentages.
    from thumbnail_copy_director import _digitize
    return " ".join(re.findall(r"[a-z]+|\d+", fold(_digitize(_digitize_es_percentages(text)))))


def evaluate_alignment(title, text, brief, source=None):
    source = source or {}
    raw_text = str(text or "").strip()
    evidence = [e for e in brief["evidence"] if e["kind"] in ("narration", "screen")]
    body = " ".join(normalized(e["quote"]) for e in evidence)
    title_numbers = set(re.findall(r"\b\d+\b", normalized(title)))
    title_risk = bool(title_numbers - set(re.findall(r"\b\d+\b", body))) or bool(re.search(r"garantiz|infalible|\bcura\b|para siempre|sin esfuerzo", fold(title)))

    # Native 0-word / textless thumbnail alignment: evaluates visual concept + title unity against the script
    if not raw_text:
        concept_desc = str(source.get("concepto") or source.get("accion") or "").strip()
        concept_toks = set(tokens(concept_desc))
        matches = []
        if concept_toks:
            for e in evidence:
                et = set(tokens(e["quote"]))
                if len(concept_toks & et) >= 2:
                    matches.append(e)
                    if len(matches) >= 2:
                        break
        supported = bool(matches) or (bool(evidence) and not concept_toks)
        reasons = []
        if title_risk:
            reasons.append("El título contiene una cifra no narrada o una afirmación absoluta que requiere revisión.")
        if not supported:
            reasons.append("El concepto visual sin texto no muestra vínculo explícito con los pasajes del guion.")
        return {
            "title_information": title,
            "thumbnail_information": "(SIN TEXTO — 0 palabras)",
            "combined_curiosity": f"{title} → [Imagen pura sin texto]",
            "complementary": supported and not title_risk,
            "title_claims_require_review": title_risk,
            "content_supported": supported,
            "unnecessary_repetition": False,
            "too_ambiguous": False,
            "title_overlap": 0.0,
            "evidence_ids": [e["id"] for e in matches],
            "evidence_block_ids": list(dict.fromkeys(e["block_id"] for e in matches)),
            "supporting_statement": " ".join(e["quote"][:220] for e in matches) or None,
            "support_mode": "visual_textless",
            "weaknesses": reasons,
            "status": "supported_hypothesis" if supported else "needs_visual_grounding_review",
            "human_review_required": True,
        }

    ntext = normalized(raw_text)
    parts = [normalized(p) for p in raw_text.split("|") if p.strip()]
    matches = []
    support_mode = "none"
    # Exact contiguous clauses preserve order/negation; shared words never prove a claim.
    for e in evidence:
        quote = normalized(e["quote"])
        if ntext and ntext in quote:
            # A positive subphrase extracted from an explicit negation is not evidence.
            start = quote.find(ntext)
            prefix = quote[max(0, start-28):start].split()
            if "no" in prefix[-3:] and not ntext.startswith("no "):
                continue
            # Also catch negation scoped over several words ("no es cierto que
            # el celular causa ..."), stopping at an explicit clause boundary.
            clauses = re.split(r"[.;!?:]|\bpero\b|\bsino\b", e["quote"], flags=re.I)
            containing = [normalized(c) for c in clauses if ntext in normalized(c)]
            if containing and all("no" in c[:c.find(ntext)].split() for c in containing) and "no" not in ntext.split():
                continue
            matches = [e]
            support_mode = "verbatim_clause"
            break
    if not matches and len(parts) == 2:
        # Dual contrasts must be explicit in ONE screen or narrative passage.
        for e in evidence:
            q = normalized(e["quote"])
            compact = lambda value: " ".join(w for w in value.split() if w not in {"el", "la", "los", "las", "un", "una", "de", "del", "a", "al"})
            explicit_preference = e["kind"] == "screen" and re.fullmatch(r"[^<>\d]+\s>\s[^<>\d]+", e["quote"])
            if explicit_preference:
                left, right = map(normalized, e["quote"].split(">"))
                if compact(parts[0]) not in compact(left) or compact(parts[1]) not in compact(right):
                    continue
            if all(p and compact(p) in compact(q) for p in parts) and (explicit_preference or e["beat"] == "contraste" or re.search(r"\b(pero|vs|mientras|sino|versus)\b", fold(e["quote"]))):
                matches = [e]; support_mode = "explicit_contrast"; break
    if not matches and len(parts) == 2 and source.get("type") in ("contrast_pair", "contrast_pair_sol"):
        # Narrative problem -> response, with separately located evidence. Never
        # turn two unrelated quantities into an invented causal cost comparison.
        def compact_in(part, quote):
            keep = lambda s: [w for w in s.split() if w not in {"el", "la", "los", "las", "un", "una", "de", "del"}]
            p, q = " ".join(keep(part)), " ".join(keep(normalized(quote)))
            return bool(p) and p in q
        left = next((e for e in evidence if e["beat"] in ("hook", "conflicto", "contexto") and compact_in(parts[0], e["quote"])), None)
        right = next((e for e in evidence if e["beat"] in ("protocolo", "solucion", "cierre", "revelacion", "contraste") and compact_in(parts[1], e["quote"])), None)
        if left and right and left["block_id"] != right["block_id"]:
            matches = [left, right]; support_mode = "narrative_problem_resolution"
    # Source-backed compact paraphrases require an ordered subsequence in a single
    # clause AND all content words. Reject changed negation, invented units, roles.
    if not matches and source.get("type") not in (None, "manual"):
        ev = normalized(source.get("evidence", ""))
        for e in evidence:
            q = normalized(e["quote"])
            if not ev or (ev not in q and q not in ev):
                continue
            for clause in re.split(r"[.;!?]", e["quote"]):
                qc = normalized(clause)
                droppable = {"el", "la", "los", "las", "un", "una", "de", "del"}
                tw, qw = [w for w in ntext.split() if w not in droppable], [w for w in qc.split() if w not in droppable]
                cursor = iter(qw)
                ordered = bool(tw) and all(any(w == x for x in cursor) for w in tw)
                # Compression may omit articles, never invert a qualifier or
                # substitute verbs. Unsupported paraphrases stay for humans.
                if ordered and ("no" in ntext.split()) == ("no" in qc.split()) and "|" not in text:
                    # Numeric causal claims cannot move an antecedent quantity to a cost.
                    if "cuesta" in ntext and ntext not in qc:
                        continue
                    matches = [e]; support_mode = "ordered_compression_review"; break
            if matches:
                break
    # Concise editorial paraphrase check (e.g. "NADIE MIRA" <-> "nadie te está mirando") preserving negation polarity
    # Approximate word matches cannot establish quantities or causal direction.
    if (not matches and len(parts) <= 1 and ntext
            and not re.search(r"\d|\b(?:cuesta|provoca|causa|genera|produce)\b", ntext)):
        tws = [w for w in ntext.split() if w not in {"el", "la", "los", "las", "un", "una", "de", "del", "te", "se", "lo"}]
        has_neg_t = any(w in ("no", "nadie", "nunca", "ningun", "ninguno") for w in tws)
        if 1 <= len(tws) <= 4:
            for e in evidence:
                for clause in re.split(r"[.;!?]", e["quote"]):
                    qc_words = normalized(clause).split()
                    if not qc_words:
                        continue
                    has_neg_q = any(w in ("no", "nadie", "nunca", "ningun", "ninguno") for w in qc_words)
                    if has_neg_t != has_neg_q:
                        continue
                    matched_all = all(
                        any((w == qw) or (len(w) >= 4 and len(qw) >= 4 and w[:4] == qw[:4]) for qw in qc_words)
                        for w in tws
                    )
                    if matched_all:
                        matches = [e]
                        support_mode = "editorial_paraphrase_review"
                        break
                if matches:
                    break
    supported = bool(matches)
    body = " ".join(normalized(e["quote"]) for e in evidence)
    title_numbers = set(re.findall(r"\b\d+\b", normalized(title)))
    title_risk = bool(title_numbers - set(re.findall(r"\b\d+\b", body))) or bool(re.search(r"garantiz|infalible|\bcura\b|para siempre|sin esfuerzo", fold(title)))
    a, b = set(tokens(title)), set(tokens(text))
    overlap = len(a & b) / max(1, len(b))
    repeats = bool(ntext and ntext in normalized(title)) or overlap >= .8
    vague = len(b) < 2 and not any(w.isdigit() for w in b)
    reasons = []
    if title_risk: reasons.append("El título contiene una cifra no narrada o una afirmación absoluta que requiere revisión.")
    if not supported: reasons.append("No hay una cláusula o contraste del guion que respalde esta promesa.")
    if repeats: reasons.append("La miniatura repite información del título.")
    if vague: reasons.append("Falta un conflicto, objeto o curiosidad concreta.")
    # Universal outcomes and clinical claims need human review even if script repeats them.
    if re.search(r"garantiz|infalible|para siempre|100\s*%|\bcura\b|sin esfuerzo", fold(text)):
        reasons.append("Afirmación absoluta o clínica: requiere revisión; no se valida por repetición en el guion.")
        supported = False
    return {"title_information": title, "thumbnail_information": text,
            "combined_curiosity": f"{title} → {text}", "complementary": supported and not repeats and not vague and not title_risk,
            "title_claims_require_review": title_risk,
            "content_supported": supported, "unnecessary_repetition": repeats, "too_ambiguous": vague,
            "title_overlap": round(overlap, 3), "evidence_ids": [e["id"] for e in matches],
            "evidence_block_ids": list(dict.fromkeys(e["block_id"] for e in matches)),
            "supporting_statement": " ".join(e["quote"] for e in matches) or None,
            "support_mode": support_mode, "weaknesses": reasons,
            "status": "supported_hypothesis" if supported else "blocked_unsupported",
            "human_review_required": True}


def click_potential(item, alignment, peers=()):
    """Internal editorial alignment checklist (NOT a CTR prediction and never substitutes creative review)."""
    ALIGNMENT_AUTO_CAP = 75
    legacy = item.get("axes") or {}
    support = alignment["content_supported"]
    similar = max((len(set(tokens(item["text"])) & set(tokens(p["text"]))) /
                   max(1, len(set(tokens(item["text"])) | set(tokens(p["text"]))))
                  for p in peers if p["text"] != item["text"]), default=0)
    dims = {
        "content_relevance": 20 if support else 0,
        "curiosity": round(min(20, legacy.get("curiosidad", 0) * 0.90)),
        "immediate_clarity": round(min(15, legacy.get("claridad_inmediata", 0) * 0.75)),
        "differentiation": round(10 * (1 - .6 * similar) * (0.3 if alignment["unnecessary_repetition"] else 1)),
        "promise_credibility": 10 if support and alignment["support_mode"] != "ordered_compression_review" else (7 if support else 0),
    }
    if alignment["too_ambiguous"]:
        dims["immediate_clarity"] = min(6, dims["immediate_clarity"])
    if alignment.get("title_claims_require_review"):
        dims["content_relevance"] = min(8, dims["content_relevance"])
        dims["promise_credibility"] = 0
    capped_total = min(ALIGNMENT_AUTO_CAP, sum(dims.values()))
    return {
        "heuristic_score_0_100": capped_total,
        "alignment_checklist_score_0_75": capped_total,
        "dimensions": dims,
        "weights": {"content_relevance": 20, "curiosity": 20, "immediate_clarity": 15, "differentiation": 10, "promise_credibility": 10},
        "score_kind": "editorial_alignment_checklist_not_ctr",
        "is_ctr_prediction": False,
        "legibility_is_not_ctr": True,
        "ctr_prediction": None,
        "experimental_prediction": None,
        "youtube_analytics_results": None,
        "creative_review_required": True,
        "strengths": ["Promesa respaldada en el guion y complementaria al título."] if alignment.get("complementary") else (["Evidencia localizada en el guion."] if support else []),
        "weaknesses": alignment["weaknesses"] + (["Compresión extractiva: confirmar sentido en revisión humana."] if alignment["support_mode"] == "ordered_compression_review" else []),
        "disclaimer": (
            "Evaluación interna acotada (techo 75/100) de alineación editorial con el guion y complementariedad con el título; "
            "no mide atractivo visual ni predice CTR sin datos reales de YouTube Analytics."
        ),
    }
