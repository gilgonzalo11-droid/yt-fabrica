"""Fábrica 13 — Thumbnail Copywriting Director (independent, reusable, zero external calls).

Reads ANY REINICIA script (guion_estructurado.json) and automatically:
1. Builds a rich context (viewer problem, psychological conflict, promised transformation, high-impact
   moments, concrete objects, real numbers, named concepts, characters, audience).
2. Generates >= 10 candidate thumbnail phrases mined from the script itself (on-screen labels, clause
   windows of the highest-impact sentences, rhetorical templates filled with mined entities, contrast pairs).
3. Scores each candidate with a transparent 0-100 HEURISTIC rubric (7 criteria) and auto-discards generic,
   repetitive, title-duplicating, over-long, unsupported or promise-less phrases.
4. Selects one phrase per visual slot using three DIFFERENT psychological approaches (three different
   reasons to click) and penalises near-identical picks.
5. Designs a phrase-specific typography directive (dominant/secondary word, size hierarchy, material,
   colours, 3D effects, lighting, composition, scene relations) consumed by ``thumbnail_typography_director``.
6. Keeps a structured cross-episode registry (proposals, selections, scores, styles, human decisions,
   published thumbnail, REAL CTR) and only derives bounded priors from sufficiently large real samples.

Honesty invariants:
- ``heuristic_score_0_100`` is an internal heuristic; it is NEVER presented as audience performance.
- Real CTR is stored separately (``real_results``) and only used when sample sizes are sufficient.
- No episode-specific text is hardcoded: every phrase is derived from the active script.
"""

from __future__ import annotations

import itertools
import json
import math
import os
import re
import tempfile
import unicodedata
from datetime import datetime
from typing import Any

import thumbnail_semantic_art_director as tsad

ENGINE_VERSION = "f13_copy_director_v2_semantic"
D = os.path.dirname(os.path.abspath(__file__))

AUDIENCE_PROFILE = {
    "canal": "REINICIA",
    "idioma": "español latinoamericano con voseo rioplatense natural",
    "audiencia": "adultos hispanohablantes interesados en psicología aplicada, hábitos, enfoque y transformación personal",
    "tono": "cercano, directo, sin autoayuda vacía; promesa concreta y honesta",
}

APPROACHES = (
    "CURIOSIDAD", "CONFLICTO", "IDENTIFICACION", "DOLOR_OCULTO",
    "CONSECUENCIA_INESPERADA", "CONTRASTE", "REVELACION", "URGENCIA",
)

APPROACH_WHY = {
    "CURIOSIDAD": "Abre un bucle de información: el espectador quiere cerrar la pregunta que la frase deja abierta.",
    "CONFLICTO": "Pone en escena una fuerza que se opone a la intención del espectador; la tensión pide resolución.",
    "IDENTIFICACION": "Describe una conducta cotidiana en segunda persona: el espectador se reconoce en un segundo.",
    "DOLOR_OCULTO": "Nombra un costo que el espectador paga sin notarlo; despierta la necesidad de verlo.",
    "CONSECUENCIA_INESPERADA": "Muestra un efecto que no esperaba; promete explicar por qué ocurre.",
    "CONTRASTE": "Enfrenta dos estados opuestos; el cerebro necesita saber cómo se pasa del uno al otro.",
    "REVELACION": "Contradice una creencia cómoda (o la alivia); promete un giro de perspectiva.",
    "URGENCIA": "Marca un plazo o un acto inmediato; reduce la fricción para hacer clic ahora.",
}

# ---------------------------------------------------------------- text utils

def _fold(s: Any) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode("ascii")
    return s.lower()


def _tok(s: Any) -> list[str]:
    return re.findall(r"\d+|[a-z]+", _fold(s))


def _orig_words(s: Any) -> list[str]:
    return re.findall(r"[0-9]+|[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", str(s or ""))


def _key(w: str) -> str:
    return w[:6] if len(w) >= 5 else w


def _clean_phrase(s: Any) -> str:
    s = re.sub(r"\s+", " ", str(s or "").strip())
    s = s.strip(" .,:;-–—…\"'“”«»")
    return s.upper()


def _match(tok: str, entry: str) -> bool:
    if entry.endswith("$"):
        return tok == entry[:-1]
    return tok.startswith(entry)


def _hits(tokens: list[str], lex: list[str] | tuple[str, ...]) -> int:
    return sum(1 for t in set(tokens) if any(_match(t, e) for e in lex))


def _read_json(path: str, default: Any = None) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


ARTICLES = {"el", "la", "los", "las", "un", "una", "unos", "unas", "lo"}
POSSESSIVES = {"tu", "tus", "mi", "mis", "su", "sus"}
PREPS = {"de", "del", "en", "con", "por", "para", "a", "al", "sin", "sobre", "entre", "hasta", "desde", "hacia", "ante", "contra", "segun", "bajo", "tras", "durante"}
CONJ = {"y", "e", "o", "u", "pero", "que", "si", "como", "ni", "sino", "aunque", "porque", "cuando", "mientras", "donde", "pues", "apenas"}
AUX = {"es", "era", "fue", "son", "esta", "estan", "estas", "estoy", "ser", "estar", "hay", "ha", "han", "sea", "estaba"}
PRON = {"me", "te", "se", "nos", "le", "les", "yo", "vos", "ella", "ellos", "esto", "eso", "esa", "ese", "este", "esta", "quien", "cual"}
ADVS = {"ya", "mas", "muy", "tan", "casi", "aqui", "ahi", "asi", "tambien", "alli", "aca", "entonces", "luego", "ahora", "antes", "despues", "todo", "toda", "todos", "todas", "cada", "mismo", "misma", "otro", "otra", "solo", "sola", "solos", "solas", "cualquier", "algun", "alguna", "ningun", "ninguna"}
NONCONTENT = ARTICLES | POSSESSIVES | PREPS | CONJ | AUX | PRON | ADVS | {"no", "am", "pm"}
FRAME_WORDS = {"ves", "pasa", "cuesta", "cuestan", "solo", "sola", "objeto", "cosa", "algo", "vez", "parte", "forma"}
DANGLING_START = PREPS | CONJ | AUX | {"me", "se", "le", "les", "nos", "lo", "apenas"}
DANGLING_END = ARTICLES | POSSESSIVES | PREPS | CONJ | AUX | {
    "me", "se", "le", "les", "nos", "no", "ya", "mas", "muy", "tan", "casi", "como",
    "solo", "sola", "solos", "solas", "cualquier", "ese", "esa", "este", "esta", "cada",
    "todo", "toda", "otro", "otra", "un", "una", "algun", "alguna", "apenas", "mas", "menos",
    "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce", "veinte", "treinta",
}
DROPWORDS = {"ya", "casi", "muy", "realmente", "simplemente", "justo", "apenas", "tan", "tambien", "basicamente"}
CHAR_NAMES = {"el ahora", "el manana", "el hoy"}

NUMBER_WORDS = {
    "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
    "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
    "veinte": 20, "treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "noventa": 90, "cien": 100,
}
UNIT_NORM = {
    "minuto": "MINUTOS", "minutos": "MINUTOS", "segundo": "SEGUNDOS", "segundos": "SEGUNDOS",
    "hora": "HORAS", "horas": "HORAS", "dia": "DÍAS", "dias": "DÍAS", "paso": "PASOS", "pasos": "PASOS",
    "vez": "VECES", "veces": "VECES", "semana": "SEMANAS", "semanas": "SEMANAS", "mes": "MESES",
    "meses": "MESES", "ano": "AÑOS", "anos": "AÑOS", "regla": "REGLAS", "reglas": "REGLAS",
    "bloque": "BLOQUES", "bloques": "BLOQUES", "tarea": "TAREAS", "tareas": "TAREAS",
}
TIME_UNITS = {"minuto", "minutos", "segundo", "segundos", "hora", "horas", "dia", "dias"}

OBJECT_LEX = [
    "celular", "telefon", "pantalla", "computadora", "laptop", "notebook", "mesa$", "escritorio", "cama$",
    "almohada", "cafe$", "taza", "reloj", "alarma", "mensaje", "notificacion", "pestan", "cajon",
    "habitacion", "plata$", "dinero", "tarjeta", "heladera", "zapatilla", "libro", "cuaderno", "agenda",
    "puerta", "ventana", "mochila", "cocina", "sillon", "comida", "vaso$", "cargador", "auricular",
    "redes$", "app$", "apps$", "mano$", "manos$", "ojos$", "cabeza", "tarea", "taller", "carril",
    "bolsillo", "bano$", "lista$", "calendario", "gimnasio", "billetera", "teclado", "mate$", "luz$",
    "pasillo", "sombra", "espejo", "linterna", "vela$", "calabaza", "recibo", "factura", "carrito", "hoja$", "borrador",
]
EMOTION = [
    "roba", "robo", "secuestr", "rompe", "romp", "pierd", "perdi", "culpa", "miedo", "verguenza", "agot",
    "cansa", "trampa", "castig", "dano", "dolor", "silencios", "invisible", "oculto", "impuesto", "pagas",
    "pagando", "costo", "mentira", "enga", "adict", "atrap", "sabote", "paraliz", "desaparec", "fracas",
    "ansied", "estres", "presion", "vacio", "soledad", "jamas", "peor", "duele", "excusa", "negoci",
    "desbloque", "impulso", "tension", "cuesta", "apag", "abruma", "sobrecarg", "tent", "terror",
    "pesadilla", "grito", "acecha", "observa", "susurr", "espanto", "muere", "fundid", "gastas", "deuda",
]
HIDDEN = ["silencios", "invisible", "oculto", "oculta", "secreto", "escond", "encubiert", "ves$", "inocente", "prestad", "disfraz"]
HIDDEN_PHRASES = ("sin darte cuenta", "sin pensar", "casi sin", "nunca suena", "sin notar", "en segundo plano", "sin que", "que no ves")
CONSEQUENCE = ["termin", "resulta", "consecuenc", "impuesto", "costo", "pagas", "pagando", "cuesta", "pierd"]
CONFLICT = ["roba", "robo", "secuestr", "rompe", "romp", "pelea", "lucha", "tent", "excusa", "trampa", "negoci", "sabote", "atrap", "pierd", "contra"]
URGENCY = ["hoy$", "ahora$", "urgente", "ultimo", "basta", "frena", "frenar", "deja$"]
ABSTRACT = ["mente$", "mental", "caos$", "disciplin", "motivacion", "exito", "cambio", "habito", "vida$", "fuerza", "poder$", "clave$", "verdad$", "energia", "potencial", "transform", "crecimiento"]
OVERUSED = ["mente$", "caos$", "disciplin", "motivacion", "exito", "cambio$", "habito"]
TUTEO = {"tienes", "puedes", "quieres", "sabes", "haces", "eres", "necesitas", "vosotros", "vuestro", "ordenador", "movil", "coche", "guay"}
VERB_STEMS = ("roba", "rompe", "pasa", "frena", "duele", "cuesta", "sabotea", "gana", "pierde", "vence", "mata", "tira", "sigue", "queda", "falta")
INFINITIVE_NOUN_EXC = {"lugar", "taller", "mujer", "mayor", "menor", "peor", "mejor", "amor", "dolor", "color", "calor", "error", "valor", "tenor", "carril", "mar"}

GENERIC_RX = [re.compile(p) for p in (
    r"^(no es|no fue|no era) (flojera|pereza|falta de (voluntad|motivacion|capacidad|disciplina|ganas|fuerza|talento|inteligencia))$",
    r"^(el|la) (secreto|trampa|error|verdad|mentira|clave)( real| oculto| definitivo| de .{1,12})?$",
    r"^(mira|escucha|escucha|fijate) (esto|eso)$",
    r"(cambia|cambiate|transforma|transformate|mejora) tu vida",
    r"^nadie te (dice|cuenta|dijo|conto)",
    r"^(haz|hace) esto$", r"^(te sabotea|te frena)$", r"^la gran mentira$",
    r"^(tu|la) (mejor|nueva) version$",
    r"^(mente|disciplina|exito|motivacion|habitos?|cambio|caos)( (mental|total|real|extremo))?$",
    r"^(sin|con) (excusas|limites)$", r"^lo que nadie", r"^(esto|eso) (lo )?cambia todo",
    r"increible", r"impactante", r"\bshock\b", r"sorprendente", r"no lo vas a creer",
    # Tutorial / explanatory / opaque thumbnail killers (Section 4)
    r"^(ajuste|guia|metodo|sistema|plan|truco)\s+en\s+\d+\s+pasos?$",
    r"^¿?que\s+es\s+(el|la|los|las|un|una)\s+.+\??$",
    r"^(antes|despues)\s+de\s+\d+\s+(horas?|minutos?|segundos?|dias?)$",
    r"\bsin\s+peajes\b",
    r"\b(un\s+)?solo\s+carril\b",
    r"\bmesa\s+llena\b",
    r"^fuga\s+de\s+billetera$",
)]
OVERPROMISE_RX = re.compile(
    r"garantiz|infalible|para siempre|100 ?%|definitiv|\bcura\b|nunca mas|resultados? inmediat|sin esfuerzo|facil y rapido|magia|milagro|en \d+ (dias|semanas|meses)"
)


def _digitize(text: str) -> str:
    """'doce minutos' -> '12 MINUTOS' (never converts 'un solo ...')."""
    def repl(m: re.Match) -> str:
        w = _fold(m.group(1))
        unit = _fold(m.group(2))
        if w in ("un", "uno", "una") and unit not in TIME_UNITS:
            return m.group(0)
        val = NUMBER_WORDS.get(w)
        if val is None:
            return m.group(0)
        return f"{val} {m.group(2)}"
    pat = r"\b(" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")\s+(minutos?|segundos?|horas?|d[ií]as?|pasos?|veces|semanas?|meses|a[ñn]os|reglas?|bloques?|tareas?)\b"
    return re.sub(pat, repl, text, flags=re.I)


def _extract_numbers(text: str) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    pat = r"\b(\d+|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")\s+(minutos?|segundos?|horas?|d[ií]as?|pasos?|veces|semanas?|meses|a[ñn]os|reglas?|bloques?|tareas?)\b"
    for m in re.finditer(pat, _fold(text).replace("ñ", "n")):
        raw, unit = m.group(1), m.group(2)
        val = int(raw) if raw.isdigit() else NUMBER_WORDS.get(raw)
        if val is None:
            continue
        if raw in ("un", "uno", "una") and unit not in TIME_UNITS:
            continue
        out.append({"value": val, "unit": UNIT_NORM.get(unit, unit.upper()), "label": f"{val} {UNIT_NORM.get(unit, unit.upper())}"})
    return out


def _is_second_person(text: str) -> bool:
    toks = _tok(text)
    if any(t in ("tu", "tus", "te", "vos", "tenes", "podes", "sos", "tuyo") for t in toks):
        return True
    return any(re.search(r"(ás|és|ís|á|é|í)$", w.lower()) and len(w) >= 4 for w in _orig_words(text))


def _has_verb(text: str) -> bool:
    for w in _orig_words(text):
        lw = w.lower()
        f = _fold(lw)
        if f.isdigit() or len(f) < 3:
            continue
        if re.search(r"(ó|ió|aron|ieron|ía|aba|ás|és|ís|á|é|í|ando|iendo|ado|ido)$", lw):
            return True
        if re.search(r"(ar|er|ir)$", f) and len(f) >= 5 and f not in INFINITIVE_NOUN_EXC:
            return True
        if f in VERB_STEMS:
            return True
    return False


def _gender(head: str) -> str:
    h = _fold(head)
    exc = {"mano": "la", "dia": "el", "mapa": "el", "problema": "el", "sistema": "el", "tema": "el", "idioma": "el", "clima": "el",
           "programa": "el", "momento": "el", "foto": "la", "moto": "la", "radio": "la", "carril": "el"}
    if h in exc:
        return exc[h]
    if h.endswith(("a", "ion", "dad", "tud", "umbre", "sis")) and not h.endswith(("ma",)):
        return "la"
    return "el"


# ---------------------------------------------------------------- context

BEAT_APPROACH = {
    "hook": "CURIOSIDAD", "contexto": "IDENTIFICACION", "conflicto": "CONFLICTO", "explicacion": "REVELACION",
    "contraste": "CONTRASTE", "revelacion": "REVELACION", "protocolo": "URGENCIA", "cierre": "URGENCIA",
}
BEAT_WEIGHT = {"hook": 3.0, "conflicto": 3.0, "revelacion": 3.0, "cierre": 2.0, "contraste": 2.0, "explicacion": 2.0, "contexto": 1.5, "protocolo": 1.5}


def _split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(text or "").strip()) if s.strip()]


def _head_noun(label: str) -> str:
    low = _fold(label)
    if low.startswith("no "):
        return ""
    for w in _orig_words(label):
        f = _fold(w)
        if f.isdigit() or len(f) < 4 or f in NONCONTENT:
            continue
        if w[-1] in "áéíÁÉÍ":
            continue
        return w.upper()
    return ""


def load_script_context(
    project_dir: str = "",
    title_override: str = "",
    script_blocks: list[dict[str, Any]] | None = None,
    title: str = "",
    promesa: str = "",
    tema: str = "",
    project_id: str = "",
) -> dict[str, Any]:
    abs_dir = os.path.abspath(project_dir) if project_dir else ""
    guion = _read_json(os.path.join(abs_dir, "guion_estructurado.json"), {}) if abs_dir else {}
    emp = _read_json(os.path.join(abs_dir, "empaque_seo.json"), {}) if abs_dir else {}
    blocks = list(script_blocks if script_blocks is not None else (guion or {}).get("blocks") or [])
    if not blocks:
        raise ValueError("No hay guion estructurado para analizar (guion_estructurado.json sin bloques).")
    idea = (guion or {}).get("idea") or {}
    tema = str(tema or idea.get("tema") or (guion or {}).get("tema") or "").strip()
    titulo = str(title_override or title or (emp or {}).get("titulo_ganador") or tema).strip()
    promesa = str(promesa or idea.get("promesa") or (emp or {}).get("promesa_principal") or "").strip()

    sentences: list[dict[str, Any]] = []
    screens: list[dict[str, Any]] = []
    chars: list[str] = []
    narr_parts: list[str] = []
    for bi, b in enumerate(blocks):
        beat = str(b.get("beat_type") or "").strip().lower()
        nar = str(b.get("narracion_exacta") or "").strip()
        scr = str(b.get("texto_pantalla") or "").strip()
        ch = str(b.get("personaje") or "").strip().upper()
        if ch and ch not in chars:
            chars.append(ch)
        if scr:
            screens.append({"text": scr, "beat": beat, "block": bi})
        for si, s in enumerate(_split_sentences(nar)):
            sentences.append({"text": s, "beat": beat, "block": bi, "idx": si})
        narr_parts.append(nar)
        if scr:
            narr_parts.append(scr)
    script_text = " ".join([tema, promesa] + narr_parts)
    full_text = f"{titulo} {script_text}"
    script_tokens = _tok(full_text)
    script_keys = {_key(t) for t in script_tokens if len(t) >= 3 or t.isdigit()}
    title_toks = [t for t in _tok(titulo) if t not in NONCONTENT]
    title_keys = {_key(t) for t in title_toks}

    numbers: list[dict[str, Any]] = []
    for s in sentences:
        for n in _extract_numbers(s["text"]):
            numbers.append({**n, "beat": s["beat"], "sentence": s["text"]})
    for sc in screens:
        for n in _extract_numbers(_digitize(sc["text"])):
            numbers.append({**n, "beat": sc["beat"], "sentence": sc["text"]})
    number_values = {str(n["value"]) for n in numbers} | set(re.findall(r"\d+", full_text))

    heads: list[dict[str, Any]] = []
    seen_h: set[str] = set()
    for sc in screens:
        h = _head_noun(sc["text"])
        if h and _fold(h) not in seen_h:
            seen_h.add(_fold(h))
            blk_text = " ".join(x["text"] for x in sentences if x["block"] == sc["block"])
            f_blk = _fold(blk_text)
            hidden = any(p in f_blk for p in HIDDEN_PHRASES) or _hits(_tok(blk_text), HIDDEN) > 0
            heads.append({"head": h, "beat": sc["beat"], "label": sc["text"], "hidden_context": hidden})

    named: list[str] = []
    for s in sentences:
        words = re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+", s["text"])
        i = 1
        while i < len(words):
            if words[i][0].isupper():
                j = i
                while j + 1 < len(words) and words[j + 1][0].isupper():
                    j += 1
                if j > i:
                    term = " ".join(words[i:j + 1])
                    if _fold(term) not in CHAR_NAMES and term.upper() not in named:
                        named.append(term.upper())
                i = j + 1
            else:
                i += 1

    obj_counts: dict[str, int] = {}
    for t in script_tokens:
        if any(_match(t, e) for e in OBJECT_LEX):
            obj_counts[t] = obj_counts.get(t, 0) + 1
    objects = [o for o, _ in sorted(obj_counts.items(), key=lambda kv: -kv[1])]

    negations: list[str] = []
    for s in sentences:
        for m in re.finditer(r"\bno (?:es|era|fue|perdiste|ten[eé]s|sos|necesit[aá]s)\s+(?:la |el |una |un |tu |tus )?([a-záéíóúñ ]{3,28}?)(?=[,.;:]| ni | sino | y |$)", s["text"].lower()):
            frag = m.group(1).strip()
            fw = frag.split()
            if fw and not re.search(r"(ar|er|ir)$", _fold(fw[0])) and len(fw) <= 4:
                negations.append(frag.upper())

    def _impact(s: dict[str, Any]) -> float:
        toks = _tok(s["text"])
        score = BEAT_WEIGHT.get(s["beat"], 1.0)
        if _extract_numbers(s["text"]):
            score += 1.5
        if _is_second_person(s["text"]):
            score += 1.5
        f = _fold(s["text"])
        if re.search(r"\b(pero|sino|en vez de)\b", f) or " no " in f"  {f} ":
            score += 1.0
        score += min(3.0, 0.8 * _hits(toks, EMOTION))
        return score

    for s in sentences:
        s["impact"] = round(_impact(s), 2)
    impact_sorted = sorted(sentences, key=lambda s: -s["impact"])
    top_sentences = impact_sorted[:10]

    def _first(beat: str) -> str:
        for s in sentences:
            if s["beat"] == beat:
                return s["text"]
        return ""

    salient_toks: list[str] = []
    for sc in screens:
        salient_toks += _tok(sc["text"])
    for s in top_sentences:
        salient_toks += _tok(s["text"])
    salient_toks += [t for o in objects for t in [o]]
    for n in named:
        salient_toks += _tok(n)
    salient_keys = {_key(t) for t in salient_toks if t not in NONCONTENT and not t.isdigit() and len(t) >= 4}
    concept_keys = {_key(_fold(h["head"])) for h in heads} | {_key(t) for n in named for t in _tok(n) if t not in NONCONTENT}

    pid = project_id or (os.path.basename(abs_dir) if abs_dir else "")
    semantic_art = tsad.resolve_semantic_art_direction(
        title=titulo,
        tema=tema,
        script_text=script_text,
        objects=objects,
        characters=chars,
    )
    return {
        "project_id": pid,
        "source_script": guion if script_blocks is None else {"idea": {"tema": tema, "promesa": promesa}, "blocks": blocks},
        "source_path": os.path.join(abs_dir, "guion_estructurado.json") if abs_dir and script_blocks is None else "inline_script",
        "source_description": str((emp or {}).get("descripcion") or ""),
        "title": titulo,
        "tema": tema,
        "promesa": promesa,
        "blocks_count": len(blocks),
        "characters": chars,
        "sentences": sentences,
        "screens": screens,
        "numbers": numbers,
        "number_values": number_values,
        "heads": heads,
        "named_terms": named,
        "objects": objects,
        "negations": negations,
        "top_sentences": top_sentences,
        "viewer_problem": _first("hook") or _first("contexto"),
        "conflict": _first("conflicto"),
        "transformation": _first("cierre") or _first("protocolo"),
        "script_keys": script_keys,
        "script_text_fold": _fold(full_text),
        "title_keys": title_keys,
        "title_fold": _fold(titulo),
        "salient_keys": salient_keys,
        "concept_keys": concept_keys,
        "audience": AUDIENCE_PROFILE,
        "semantic_art_direction": semantic_art,
    }


# ---------------------------------------------------------------- candidate generation

def _classify(text: str, shape: str, beat: str, tag: str = "") -> str:
    f = _fold(text)
    toks = _tok(text)
    if shape == "dual":
        return "CONTRASTE"
    if tag == "hidden_template":
        return "DOLOR_OCULTO"
    if "?" in text or "¿" in text:
        return "CURIOSIDAD"
    sp = _is_second_person(text)
    neg = bool(re.search(r"\bno\b", f))
    if neg and sp:
        return "REVELACION"
    if _hits(toks, HIDDEN) or any(p in f for p in HIDDEN_PHRASES):
        return "DOLOR_OCULTO"
    if _hits(toks, CONSEQUENCE):
        return "CONSECUENCIA_INESPERADA"
    if _hits(toks, CONFLICT):
        return "CONFLICTO"
    if _hits(toks, URGENCY) or (tag == "solo_number"):
        return "URGENCIA"
    if sp:
        return "IDENTIFICACION"
    if neg:
        return "REVELACION"
    if re.search(r"\d", text):
        return "CURIOSIDAD"
    return BEAT_APPROACH.get(beat, "CURIOSIDAD")


def _mk(text: str, shape: str, stype: str, beat: str, evidence: str, tag: str = "") -> dict[str, Any] | None:
    text = _clean_phrase(_digitize(text))
    if not text:
        return None
    if shape == "dual":
        parts = [p.strip() for p in text.split("|")]
        if len(parts) != 2 or not all(parts):
            return None
        text = f"{parts[0]} | {parts[1]}"
    return {
        "text": text, "shape": shape,
        "approach": _classify(text, shape, beat, tag),
        "source": {"type": stype, "beat": beat, "evidence": evidence[:220]},
    }


def _compact_side(side_text: str, max_words: int = 2) -> str:
    """Distill one side of a contrast screen cleanly (never cuts into broken pronoun fragments like 'ALGO TE')."""
    s = _clean_phrase(_digitize(side_text))
    words = _orig_words(s)
    if len(words) <= max_words:
        return s if (not words or _fold(words[-1]) not in DANGLING_END) else ""
    # Keep a concrete number + unit if present (e.g., "24 HORAS", "12 MINUTOS", "1 PASO")
    nums = _extract_numbers(s.lower())
    if nums:
        return nums[0]["label"]
    # Strip articles, prepositions, pronouns, conjunctions and frame words so we never leave "ALGO TE"
    trimmed = [w for w in words if _fold(w) not in (ARTICLES | PREPS | PRON | CONJ | FRAME_WORDS)]
    while trimmed and _fold(trimmed[-1]) in DANGLING_END:
        trimmed.pop()
    if len(trimmed) >= 2:
        cand = trimmed[:max_words]
        while cand and _fold(cand[-1]) in DANGLING_END:
            cand.pop()
        if cand:
            return " ".join(cand).upper()
    if trimmed:
        return " ".join(trimmed[:max_words]).upper()
    cand = words[:max_words]
    while cand and _fold(cand[-1]) in DANGLING_END:
        cand.pop()
    return " ".join(cand).upper() if cand else ""


def _gen_screen(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for sc in ctx["screens"]:
        raw = sc["text"]
        explicit_preference = re.fullmatch(r"[^<>\d]+\s>\s[^<>\d]+", raw)
        if explicit_preference or re.search(r"\s+(vs\.?|versus|\|)\s+", raw, flags=re.I):
            a, b = re.split(r"\s+(?:vs\.?|versus|\||>)\s+", raw, maxsplit=1, flags=re.I)
            c = _mk(f"{a} | {b}", "dual", "screen_contrast", sc["beat"], raw)
            if c:
                out.append(c)
            # Only distill long contrast screens (> 5 words total) so concise natural Spanish ("MESA LLENA | UN SOLO CARRIL") stays intact
            if len(_tok(a)) + len(_tok(b)) > 5:
                a_short = _compact_side(a, max_words=2)
                b_short = _compact_side(b, max_words=2)
                if a_short and b_short and _fold(a_short) != _fold(b_short):
                    c2 = _mk(f"{a_short} | {b_short}", "dual", "screen_contrast_compact", sc["beat"], raw)
                    if c2:
                        out.append(c2)
        else:
            c = _mk(raw, "single", "screen_label", sc["beat"], raw)
            if c:
                out.append(c)
    return out


def _windows(sentence: str) -> list[str]:
    """Extract grammatically complete 2-5 word sub-phrases (never creates broken subordinate fragments)."""
    # Split ONLY on strong clause delimiters (NEVER split after 'que'/'apenas' which leaves broken fragments like 'CONOCÉS NO RESISTE' or 'APAGUES LA ALARMA'!)
    clauses = re.split(
        r"[,;:—–()¿?¡!]|\s+(?:pero|sino)\s+",
        sentence,
        flags=re.I,
    )
    res: list[str] = []
    # Subordinate triggers that must not be stripped away leaving a bare subjunctive/relative fragment
    subord_markers = {"que", "apenas", "cuando", "mientras", "aunque", "porque", "si", "donde", "como", "para"}
    for cl in clauses:
        words = _orig_words(cl)
        n = len(words)
        if n < 2:
            continue
        folds = [_fold(w) for w in words]
        # Skip clauses that begin directly with a subordinate conjunction or mid-sentence narrative link verb
        if folds[0] in (subord_markers | {"nace", "aparece", "ocurre", "pasa", "suele", "viene", "queda", "sale", "empieza", "vuelve", "llega"}):
            continue
        # Prefer full short main clauses (2..5 words)
        if 2 <= n <= 5 and folds[0] not in DANGLING_START and folds[-1] not in DANGLING_END:
            if any((f not in NONCONTENT and f not in FRAME_WORDS) for f in folds):
                res.append(" ".join(words))
        # Sub-spans ONLY from start of main clause (i == 0) or clean negated statements ("NO ESTÁS X" / "NO ES X")
        for i in range(n):
            if i != 0 and folds[i] != "no":
                continue
            if i > 0 and folds[i - 1] in subord_markers:
                continue
            for L in range(2, 5):
                j = i + L
                if j > n:
                    break
                f_seg = folds[i:j]
                # Never include a dangling relative/subordinate trigger inside a truncated span
                if any(f in ("apenas", "porque", "aunque", "mientras", "cuando") for f in f_seg):
                    continue
                if f_seg[0] in DANGLING_START or f_seg[-1] in DANGLING_END:
                    continue
                if not any((f not in NONCONTENT and f not in FRAME_WORDS) for f in f_seg):
                    continue
                if i > 0 and folds[i - 1] in (ARTICLES | POSSESSIVES | {"no"}):
                    continue
                if j < n and folds[j] in (PREPS | {"de", "del", "en", "a", "al", "con"}):
                    continue
                if j < n and f_seg[-1] in ("lista", "listo", "lleno", "llena", "solo", "sola", "una", "un", "este", "esta", "ese", "esa", "tu", "su", "mi", "cada"):
                    continue
                if L == 2 and f_seg[0] == "no" and n > 3:
                    continue
                # Reject broken 2-verb collisions like "CONOCÉS NO RESISTE"
                seg_orig = words[i:j]
                if len(seg_orig) <= 3 and _has_verb(seg_orig[0]) and len(seg_orig) >= 2 and _has_verb(seg_orig[-1]):
                    continue
                res.append(" ".join(seg_orig))
    return res


def _gen_windows(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for s in ctx["top_sentences"]:
        for w in _windows(s["text"]):
            c = _mk(w, "single", "script_window", s["beat"], s["text"])
            if c:
                out.append(c)
    return out


def _gen_templates(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def add(text: str, stype: str, beat: str, ev: str, tag: str = "", shape: str = "single") -> None:
        c = _mk(text, shape, stype, beat, ev, tag)
        if c:
            out.append(c)

    for h in ctx["heads"]:
        if h["hidden_context"] and _fold(h["head"]) not in ("ajuste", "paso", "pasos", "metodo", "sistema", "plan", "regla", "bloque"):
            art = _gender(h["head"])
            add(f"{art} {h['head']} que no ves", "template_hidden", h["beat"], h["label"], tag="hidden_template")
    # Surface crisp hidden-cost, psychological & vivid horror/mystery noun phrases directly from narration
    for s in ctx["sentences"]:
        for m in re.finditer(
            r"\b(impuesto|escudo|analg[eé]sico|peaje|costo|trampa|excusa|miedo|residuo|borrador|dopamina|alivio|h[áa]bito|sonido|sombra|puerta|silencio|pasillo|grito|terror|factura|deuda)\s+(silencios[oa]|invisible|ocult[oa]|car[oa]|barat[oa]|inocente|prestada|prestad[oa]|feo|imperfect[oa]|mental|ef[íi]mer[oa]|abiert[oa]|cerrad[oa]|oscur[oa]|nocturn[oa]|real|mortal)\b",
            s["text"],
            flags=re.I,
        ):
            add(f"{m.group(1)} {m.group(2)}", "template_hidden_noun", s["beat"], s["text"], tag="hidden_template")
        # Direct imperative / warning / suspense 2-4 word hooks from narration (e.g. "NO MIRES ATRÁS", "ALGO TE OBSERVA", "TU PROYECTO MUERE QUIETO")
        for m_warn in re.finditer(
            r"\b(no\s+(?:mires|abras|escuches|compres|negocies|esperes|salgas|conf[ií]es)\s+[a-záéíóúüñ]{3,14})\b",
            s["text"],
            flags=re.I,
        ):
            add(m_warn.group(1), "template_warning", s["beat"], s["text"])
        for m_thr in re.finditer(
            r"\b(algo\s+te\s+[a-záéíóúüñ]{4,14}|alguien\s+[a-záéíóúüñ]{4,14}\s+[a-záéíóúüñ]{3,14}|te\s+(?:roba|observa|acecha|cobra|paraliza|apaga)\s+[a-záéíóúüñ0-9 ]{3,22}?)(?=[,.;:!?]|$)",
            s["text"],
            flags=re.I,
        ):
            frag = " ".join(_orig_words(m_thr.group(1))[:4])
            if 2 <= len(_orig_words(frag)) <= 4:
                add(frag, "template_tension", s["beat"], s["text"])
    # Crisp negated revelation statements directly from script ("NO ES VAGANCIA", "NO COMPRÁS UN OBJETO")
    for neg in ctx["negations"][:4]:
        if 1 <= len(neg.split()) <= 2:
            add(f"no es {neg}", "template_revelation", "revelacion", neg)
    for n in ctx["numbers"]:
        f = _fold(_digitize(n["sentence"]))
        n_val = str(n["value"])
        n_unit_root = _fold(n["unit"])[:4]
        # Only build "TE CUESTA {n}" when the cost/loss verb DIRECTLY governs THIS specific number
        # AND NEVER when "mas que" / "menos que" inverts the meaning ("te cuesta mucho mas que 30 segundos" != "TE CUESTA 30 SEGUNDOS"!)
        m_cost = re.search(rf"\b(cuesta|cobra|paga|factura|deuda|roba|pierd\w*|deja)\b([^.,;:]{{0,24}})\b{n_val}\s+{n_unit_root}", f)
        if m_cost and not re.search(r"\b(mas|menos)\s+que\b", m_cost.group(2)):
            add(f"te cuesta {n['label']}", "template_cost_number", n["beat"], n["sentence"])
        if re.search(rf"\b(regla|pausa|bloque)\b[^.,;:]{{0,18}}\b{n_val}\s+{n_unit_root}", f) and n["beat"] in ("cierre", "protocolo", "revelacion"):
            add(f"pausa de {n['label']}" if "pausa" in f else f"bloque de {n['label']}", "template_number", n["beat"], n["sentence"], tag="solo_number")
    # Nocturnal 3 AM hook when present in script
    if re.search(r"\b3\s*am\b|\btres\s+de\s+la\s+manana\b", ctx["script_text_fold"]):
        add("euforia de las 3 am", "template_tension", "hook", ctx["viewer_problem"])
        add("la trampa de las 3 am", "template_hidden", "conflicto", ctx["conflict"] or ctx["viewer_problem"], tag="hidden_template")
    for neg in ctx["negations"][:4]:
        if 1 <= len(neg.split()) <= 2:
            add(f"¿y si no es {neg}?", "template_question", "revelacion", neg)
    return out


def _gen_dual(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    """Build genuine high-tension contrasts (time-of-day, short-high vs long-cost, problem vs concrete exit)."""
    out: list[dict[str, Any]] = []
    problem_beats = ("conflicto", "hook", "contexto")
    solution_beats = ("protocolo", "cierre", "revelacion")

    prob_heads = [h for h in ctx["heads"] if h["beat"] in problem_beats]
    sol_heads = [h for h in ctx["heads"] if h["beat"] in solution_beats]
    sol_nums_time = [n["label"] for n in ctx["numbers"] if n["beat"] in solution_beats and n["unit"] in ("MINUTOS", "HORAS", "DÍAS", "SEGUNDOS")]
    sol_nums = sol_nums_time or [n["label"] for n in ctx["numbers"] if n["beat"] in solution_beats and n["unit"] != "PASOS"]
    prob_nums = [n["label"] for n in ctx["numbers"] if n["beat"] in problem_beats and n["unit"] != "PASOS"]
    named = list(ctx["named_terms"])

    # 1. Explicit clock-time contrasts in script (MUST be genuine clock times like "3 AM"/"a las tres" + "7 AM"/"a las siete", NEVER "tres minutos" + "El Mañana"!)
    if (
        re.search(r"\b(?:3\s*am|tres\s+de\s+la\s+manana|a\s+las\s+tres)\b", ctx["script_text_fold"])
        and re.search(r"\b(?:7\s*am|siete\s+de\s+la\s+manana|a\s+las\s+siete)\b", ctx["script_text_fold"])
    ):
        c = _mk("3 AM | 7 AM", "dual", "contrast_time", "hook", ctx["viewer_problem"])
        if c:
            out.append(c)

    # 2. High-impact numeric cost paradoxes directly from script sentences (e.g. "5 MINUTOS | 30 DÍAS", "30 SEGUNDOS | 12 MINUTOS")
    all_nums = ctx["numbers"]
    for i_n, n_a in enumerate(all_nums):
        for n_b in all_nums[i_n + 1 :]:
            if n_a["label"] == n_b["label"]:
                continue
            # Prefer contrasting short temptation/relief vs long cost OR short excuse vs focused block
            u_a, u_b = n_a["unit"], n_b["unit"]
            if (u_a in ("SEGUNDOS", "MINUTOS") and u_b in ("DÍAS", "MESES", "HORAS")) or (u_a == "SEGUNDOS" and u_b == "MINUTOS"):
                c = _mk(f"{n_a['label']} | {n_b['label']}", "dual", "contrast_cost_paradox", n_a["beat"], f"{n_a['label']} vs {n_b['label']}")
                if c:
                    out.append(c)
                break
        if len(out) >= 3:
            break

    # 3. Clean conceptual contrasts from contrast screens (e.g. "PERFECCIÓN | BORRADOR FEO")
    for sc in ctx["screens"]:
        if sc["beat"] == "contraste" and re.search(r"\s+(?:vs\.?|versus|\|)\s+", sc["text"], flags=re.I):
            a, b = re.split(r"\s+(?:vs\.?|versus|\|)\s+", sc["text"], maxsplit=1, flags=re.I)
            a_c = _compact_side(a, max_words=2)
            b_c = _compact_side(b, max_words=2)
            if a_c and b_c and _fold(a_c) != _fold(b_c):
                c = _mk(f"{a_c} | {b_c}", "dual", "screen_contrast_compact", "contraste", sc["text"])
                if c:
                    out.append(c)

    # 4. Pair concrete problem head vs resolution named term / solution head / real number
    for ph in prob_heads[:2]:
        for term in named[:2]:
            if _fold(ph["head"]) != _fold(term):
                c = _mk(f"{ph['head']} | {term}", "dual", "contrast_pair", ph["beat"], f"{ph['label']} vs {term}")
                if c:
                    out.append(c)
        for sh in sol_heads[:2]:
            right_compact = _compact_side(sh["label"], max_words=2)
            # Never put tutorial "3 PASOS" or a bare conjugated verb ("OBSERVA") as the right pole of a contrast
            if (
                right_compact
                and not re.search(r"\bpasos?\b", _fold(right_compact))
                and not (len(_orig_words(right_compact)) == 1 and _has_verb(right_compact))
                and _fold(ph["head"]) != _fold(right_compact)
            ):
                c = _mk(f"{ph['head']} | {right_compact}", "dual", "contrast_pair_sol", ph["beat"], f"{ph['label']} vs {sh['label']}")
                if c:
                    out.append(c)
        for sn in sol_nums[:2]:
            c = _mk(f"{ph['head']} | {sn}", "dual", "contrast_pair_num", ph["beat"], f"{ph['label']} vs {sn}")
            if c:
                out.append(c)

    if prob_nums and sol_nums and prob_nums[0] != sol_nums[0]:
        c = _mk(f"{prob_nums[0]} | {sol_nums[0]}", "dual", "contrast_pair_num", "contraste", f"{prob_nums[0]} vs {sol_nums[0]}")
        if c:
            out.append(c)

    chs = [c for c in ctx["characters"] if c in ("EL_MANANA", "EL_HOY")]
    if len(chs) == 2:
        c = _mk("EL MAÑANA | EL HOY", "dual", "character_pair_fallback", "contraste", "personajes del guion")
        if c:
            c["fallback"] = True
            out.append(c)
    return out


def generate_candidates(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    cands = _gen_screen(ctx) + _gen_templates(ctx) + _gen_dual(ctx) + _gen_windows(ctx)
    uniq: dict[str, dict[str, Any]] = {}
    for c in cands:
        k = _fold(c["text"])
        if k not in uniq:
            uniq[k] = c
    return list(uniq.values())


# ---------------------------------------------------------------- evaluator

AXES_MAX = {
    "curiosidad": 20, "claridad_inmediata": 20, "impacto_emocional": 15, "especificidad": 15,
    "complementariedad_titulo": 10, "coherencia_guion": 10, "brevedad_legibilidad": 10,
}


def evaluate_copy(cand: dict[str, Any] | str, ctx: dict[str, Any]) -> dict[str, Any]:
    if isinstance(cand, str):
        cand = {"text": _clean_phrase(cand), "shape": "dual" if "|" in cand else "single", "approach": "CURIOSIDAD", "source": {"type": "manual", "beat": ""}}
    text = cand["text"]
    shape = cand.get("shape", "single")
    f = _fold(text)
    toks = _tok(text)
    n_words = len(toks)
    content = [t for t in toks if t not in NONCONTENT and t not in FRAME_WORDS and not t.isdigit()]
    ck = [_key(t) for t in content]
    digits = re.findall(r"\d+", text)
    discard: list[str] = []
    flags: list[str] = []

    question = "?" in text or "¿" in text
    negation = bool(re.search(r"\bno\b", f))
    has_num = bool(_extract_numbers(_digitize(text.lower()))) or bool(digits)
    dual = shape == "dual"
    sp = _is_second_person(text)
    has_obj = any(any(_match(t, e) for e in OBJECT_LEX) for t in toks) or any(t in ctx["objects"] for t in toks)
    has_verb = _has_verb(text)
    has_hidden = _hits(toks, HIDDEN) > 0 or any(p in f for p in HIDDEN_PHRASES)
    concept_loop = any(k in ctx["concept_keys"] for k in ck)
    emo_hits = _hits(toks, EMOTION)

    # ------- discards -------
    for rx in GENERIC_RX:
        if rx.search(f):
            discard.append("generica")
            break
    if content and len(content) <= 2 and all(any(_match(t, e) for e in ABSTRACT) for t in content) and not (has_num or has_obj):
        discard.append("abstracta_sin_contexto")
    tk = ctx["title_keys"]
    ck_all = ck + [d for d in digits]
    overlap = (sum(1 for k in ck_all if k in tk or k in {_key(x) for x in _tok(ctx["title"]) if x.isdigit()}) / max(1, len(ck_all)))
    is_compact_dual_vs_long_title = dual and n_words <= 4 and len(_tok(ctx["title"])) >= 8 and (f not in ctx["title_fold"])
    if not is_compact_dual_vs_long_title:
        if f in ctx["title_fold"] or (len(ck_all) >= 2 and overlap >= 0.75) or (len(ck_all) == 1 and overlap >= 1.0):
            discard.append("repite_titulo")
    if n_words > 5 or len(text) > 38:
        discard.append("demasiado_larga")
    if dual:
        parts = [p.strip() for p in text.split("|")]
        if len(parts) != 2 or not all(parts):
            discard.append("contraste_incompleto")
        else:
            for p_side in parts:
                pw = _orig_words(p_side)
                if not pw or _fold(pw[-1]) in DANGLING_END or _fold(pw[0]) in DANGLING_START:
                    discard.append("contraste_incompleto")
                    break
    markers = question or negation or has_num or dual or sp or has_hidden or emo_hits > 0 or concept_loop or _hits(toks, CONFLICT + CONSEQUENCE + URGENCY) > 0
    if not markers:
        discard.append("sin_promesa_o_conflicto")
    unknown = [k for k in ck if k not in ctx["script_keys"]]
    known_frac = (len(ck) - len(unknown)) / len(ck) if ck else 0.0
    if ck and known_frac < 0.6:
        discard.append("no_corresponde_al_guion")
    if any(d not in ctx["number_values"] for d in digits):
        discard.append("numero_inventado")
    if OVERPROMISE_RX.search(f) and not OVERPROMISE_RX.search(ctx["script_text_fold"]):
        discard.append("promesa_no_sustentada")
    if any(t in TUTEO for t in toks):
        discard.append("no_rioplatense")
    if ck and not discard and not markers:
        discard.append("sin_promesa_o_conflicto")

    # ------- axes -------
    cur = 4.0
    if question:
        cur += 6
    if has_hidden:
        cur += 5
    if negation:
        cur += 4
    if has_num:
        cur += 4
    if dual:
        cur += 4
    if concept_loop:
        cur += 3
    if sp and (negation or has_hidden or has_num):
        cur += 2
    if n_words <= 1:
        cur -= 3
    if not (question or has_hidden or negation or has_num or dual or concept_loop or sp):
        cur = min(cur, 6)
    cur = max(0.0, min(20.0, cur))

    cl = 10 if 2 <= n_words <= 5 else (6 if n_words == 6 else (5 if n_words == 1 else 0))
    if sp or has_obj:
        cl += 4
    cl += 3 if len(text) <= 30 else (2 if len(text) <= 38 else 0)
    avg_len = (sum(len(t) for t in content) / len(content)) if content else 0
    if avg_len and avg_len <= 7.5:
        cl += 3
    if content and all(any(_match(t, e) for e in ABSTRACT) for t in content):
        cl -= 6
    if not (has_verb or has_obj or has_num or dual):
        cl -= 2
    cl = max(0.0, min(20.0, float(cl)))

    tension = negation or dual or question
    em = 2.0 + min(9.0, 3.0 * emo_hits) + (2.0 if sp else 0.0) + (2.0 if tension else 0.0)
    em = max(0.0, min(15.0, em))

    spec_tokens = [k for k in ck if k in ctx["salient_keys"]]
    pure_valid_nums = (not ck) and bool(digits) and all(d in ctx["number_values"] for d in digits)
    ratio = 1.0 if pure_valid_nums else (len(spec_tokens) / max(1, len(ck)))
    sp_score = 6.0 * ratio
    if has_num:
        sp_score += 4
    if has_obj:
        sp_score += 3
    if concept_loop:
        sp_score += 2
    if sp and has_verb:
        sp_score += 1
    sp_score = max(0.0, min(15.0, sp_score))

    if overlap == 0:
        comp = 10.0
    elif overlap <= 0.34:
        comp = 8.0
    elif overlap <= 0.5:
        comp = 5.0
    elif overlap <= 0.75:
        comp = 2.0
    else:
        comp = 0.0

    coh = 10.0 if pure_valid_nums else (round(10.0 * known_frac, 1) if ck else 3.0)
    if "promesa_no_sustentada" in discard or "numero_inventado" in discard:
        coh = 0.0

    if 2 <= n_words <= 4:
        br = 10.0
    elif n_words == 5:
        br = 9.0
    elif n_words == 6:
        br = 5.0
    elif n_words == 1:
        br = 5.0
    elif n_words == 7:
        br = 2.0
    else:
        br = 0.0
    if len(text) > 34:
        br = max(0.0, br - 2)

    axes = {
        "curiosidad": round(cur, 1), "claridad_inmediata": round(cl, 1), "impacto_emocional": round(em, 1),
        "especificidad": round(sp_score, 1), "complementariedad_titulo": round(comp, 1),
        "coherencia_guion": round(coh, 1), "brevedad_legibilidad": round(br, 1),
    }
    total = sum(axes.values())

    # Reward crystal-clear paradox contrasts & script-native editorial terms; curb repetitive "X QUE NO VES" overuse
    src_type = str((cand.get("source") or {}).get("type") or "")
    if src_type in ("contrast_time", "contrast_cost_paradox", "screen_contrast_compact", "screen_contrast"):
        total += 9.0
    elif src_type in ("template_warning", "template_tension", "template_cost_number", "template_hidden_noun"):
        total += 5.0
    elif src_type == "screen_label" and not discard and 2 <= n_words <= 4:
        total += 4.0
    elif src_type == "template_hidden":
        total -= 4.0

    over = [t for t in set(toks) if any(_match(t, e) for e in OVERUSED)]
    if over:
        justified = has_num or has_obj or dual or has_hidden or negation or (sp and has_verb) or concept_loop
        if not justified:
            total -= 8 + (4 if len(over) >= 2 else 0)
            flags.append("palabra_sobreusada_sin_justificacion")
        else:
            total -= 1
            flags.append("palabra_sobreusada_justificada")
    total = max(0.0, min(100.0, total))
    return {
        "text": text, "shape": shape, "approach": cand.get("approach"),
        "axes": axes, "heuristic_score_0_100": int(round(total)),
        "discard_reasons": sorted(set(discard)), "flags": flags,
        "title_overlap": round(overlap, 2), "n_words": n_words,
        "features": {"question": question, "negation": negation, "number": has_num, "dual": dual,
                     "second_person": sp, "object": has_obj, "hidden": has_hidden, "concept_loop": concept_loop},
        "source": cand.get("source"), "fallback": bool(cand.get("fallback")),
    }


def _sim(a: str, b: str) -> float:
    ka = {_key(t) for t in _tok(a) if t not in NONCONTENT}
    kb = {_key(t) for t in _tok(b) if t not in NONCONTENT}
    if not ka or not kb:
        return 0.0
    return len(ka & kb) / len(ka | kb)


# ---------------------------------------------------------------- typography directives

CLASS_LEX: list[tuple[str, list[str]]] = [
    ("ATENCION_ROBADA", ["roba", "robo", "secuestr", "foco$", "atenci", "celular", "telefon", "pantalla", "mano$", "manos$", "impulso", "scroll", "desbloque", "distra", "notific", "mensaje", "alerta", "concentr", "enfoc", "excusa", "carrito", "clic", "clics"]),
    ("CAOS_RUIDO", ["caos$", "ruido", "desorden", "saturad", "llena$", "lleno$", "enred", "tormenta", "descontrol", "explot", "sobrecarg", "abruma", "paralis", "perfeccion", "euforia"]),
    ("CRISTAL_MENTAL", ["residuo", "fragment", "pestan", "abiert", "bucle", "sobrepens", "mente$", "mental", "pensamiento", "rumia", "cabeza", "mareo", "interferen", "amigdala", "ego$"]),
    ("OCULTO_SILENCIOSO", ["silencios", "invisible", "oculto", "oculta", "sombra", "secreto", "escond", "encubiert", "inocente", "miedo", "escudo", "disfraz"]),
    ("DINERO_COSTO", ["impuesto", "pag", "costo", "deuda", "precio", "gasto", "gasta", "cobra", "peaje", "factura", "interes", "plata$", "dinero", "caro$", "billetera", "fuga$", "compra", "tarjeta", "analgesic"]),
    ("SUENO_NOCHE", ["noche", "nocturn", "dormir", "insomn", "madrugada", "sueno", "almohada", "cama$", "luna$", "desvel", "oscuridad", "medianoche", "alarma", "despert"]),
    ("TRISTEZA_CANSANCIO", ["agot", "cansanc", "cansad", "vacio", "soledad", "apag", "pesad", "derrot", "nostalg", "duelo", "culpa", "verguenza", "tristeza", "desaparec", "fundid", "muere"]),
    ("CIENCIA", ["neuron", "dopamin", "cerebr", "memoria", "psicolog", "efecto", "estudio", "mecanismo", "cortisol", "ciclo$", "circuito", "alivio"]),
    ("DISCIPLINA_FUERZA", ["disciplin", "constanc", "bloque", "carril", "firme", "ejecut", "entorno", "disen", "sistema", "rutina", "limpi", "orden$", "protoc", "ajuste", "paso$", "pasos$", "plan$", "planes$", "regla", "control", "borrador", "pausa", "accion"]),
    ("TIEMPO_NUMERO", ["minut", "segund", "hora$", "horas$", "reloj", "tiempo", "dia$", "dias$", "veces$", "semana", "mes$"]),
    ("ENERGIA_ESPERANZA", ["hoy$", "esperando", "listo", "recuper", "volver", "reinici", "empez", "arranc", "comienz", "motivacion", "entusiasmo", "energia", "ganas", "fuego", "chispa", "promesa"]),
]
CLASS_W = {
    "ATENCION_ROBADA": 1.0, "CAOS_RUIDO": 0.95, "CRISTAL_MENTAL": 0.9, "OCULTO_SILENCIOSO": 1.0,
    "DINERO_COSTO": 0.95, "SUENO_NOCHE": 0.85, "TRISTEZA_CANSANCIO": 0.9, "CIENCIA": 0.8,
    "DISCIPLINA_FUERZA": 0.8, "TIEMPO_NUMERO": 0.85, "ENERGIA_ESPERANZA": 0.7, "NEUTRO": 0.3,
}


def _R(font, material, grad, near, far, depth, vec, bevel, shin, rim, bounce, bfrom, tilt, persp, stroke, sw, effects, motif, profile, reason, light, jitter=False):
    return {
        "font_family": font, "material": material, "gradient_stops": grad, "extrusion_near": near, "extrusion_far": far,
        "extrusion_depth": depth, "extrusion_vec": vec, "bevel_strength": bevel, "shininess": shin,
        "rim_glow_rgb": rim, "bounce_rgb": bounce, "bounce_from": bfrom, "tilt_deg": tilt, "perspective_skew": persp,
        "stroke_rgb": stroke, "stroke_width": sw, "effects": effects, "per_letter_jitter": jitter,
        "particle_motif": motif, "style_profile": profile, "reason": reason, "lighting": light,
    }


RECIPES: dict[str, dict[str, Any]] = {
    "ATENCION_ROBADA": _R("heavy_italic", "molten_gold_chrome", [(255, 254, 240), (255, 212, 22), (214, 92, 6)], (124, 34, 96), (18, 6, 38), 22, (-0.34, 0.94), 4.4, 64.0, (0, 232, 255), (185, 88, 255), "bottom", -5.5, 0.08, (14, 8, 28), 6, ["extrusion_3d", "bevel_relief", "scene_bounce_light", "kinetic_streaks", "multilayer_shadow", "specular_sweep"], "electric_siphon", "URGENCIA_ATENCION", "«{w}» evoca un estímulo que arrastra la atención: oro-cromo inclinado con estelas cinéticas y rebote de luz del objeto.", "Rebote violeta-cian del objeto luminoso sobre el borde inferior de las letras."),
    "CAOS_RUIDO": _R("heavy_block", "cracked_obsidian", [(255, 232, 168), (255, 92, 58), (168, 24, 142)], (88, 14, 72), (22, 4, 30), 16, (-0.42, 0.90), 3.4, 38.0, (255, 118, 42), (176, 62, 235), "bottom", 3.2, 0.04, (18, 4, 26), 6, ["extrusion_3d", "bevel_relief", "per_letter_jitter", "cracks", "rgb_split", "slice_glitch", "multilayer_shadow"], "chaos_embers_vs_calm_glints", "PSICOLOGIA_CONFLICTO_MENTAL", "«{w}» habla de saturación: letras irregulares, grietas, aberración RGB y cortes de interferencia.", "Fuego violeta-ámbar turbulento con brasas.", True),
    "CRISTAL_MENTAL": _R("heavy_block", "shattered_glass", [(245, 254, 255), (132, 232, 252), (32, 128, 166)], (24, 78, 108), (6, 18, 30), 17, (0.42, 0.88), 3.6, 58.0, (64, 232, 255), (255, 190, 62), "right", -1.6, 0.05, (6, 18, 30), 6, ["extrusion_3d", "bevel_relief", "crystal_cracks", "slice_glitch", "rgb_split", "detached_shards", "ghost_echo", "multilayer_shadow"], "glass_splinters", "PSICOLOGIA_CONFLICTO_MENTAL", "«{w}» describe un pensamiento fragmentado: cristal helado agrietado con esquirlas y eco fantasma.", "Contraluz cian frío con rebote ámbar lateral."),
    "OCULTO_SILENCIOSO": _R("editorial_serif", "cracked_obsidian", [(240, 224, 255), (176, 98, 230), (62, 24, 100)], (60, 16, 92), (12, 4, 22), 15, (0.30, 0.95), 3.0, 26.0, (200, 80, 255), (120, 60, 200), "bottom", -1.5, 0.03, (10, 4, 20), 5, ["extrusion_3d", "bevel_relief", "edge_roughen", "cracks", "ghost_echo", "multilayer_shadow"], "soft_dust_bokeh", "HORROR_MISTERIO", "«{w}» alude a algo que pasa sin verse: obsidiana violeta con bordes rotos y eco tenue.", "Luz violeta baja desde abajo; sombras profundas."),
    "DINERO_COSTO": _R("heavy_block", "molten_gold_chrome", [(255, 246, 206), (232, 170, 40), (128, 70, 10)], (96, 54, 10), (22, 12, 4), 24, (0.30, 0.95), 4.2, 58.0, (255, 184, 60), (255, 150, 40), "top", 0.0, 0.03, (22, 12, 4), 6, ["extrusion_3d", "bevel_relief", "specular_sweep", "multilayer_shadow"], "precision_glints", "URGENCIA_ATENCION", "«{w}» habla de un costo: bronce-oro macizo con canto grueso de moneda y brillos de acuñación.", "Luz cenital cálida con reflejo especular de metal acuñado."),
    "SUENO_NOCHE": _R("dramatic_serif_italic", "frosted_holo_glass", [(238, 240, 255), (150, 158, 255), (64, 58, 160)], (36, 34, 110), (8, 8, 34), 13, (0.2, 0.95), 3.0, 50.0, (140, 150, 255), (110, 120, 255), "top", -1.0, 0.02, (8, 8, 30), 5, ["extrusion_3d", "bevel_relief", "frosted_glass", "ghost_echo", "selective_edge_softness", "specular_sweep", "multilayer_shadow"], "soft_dust_bokeh", "TRISTEZA_NOSTALGIA", "«{w}» pertenece a la noche: vidrio esmerilado índigo con desenfoque suave y luz lunar.", "Luz lunar fría desde arriba, halo índigo suave."),
    "TRISTEZA_CANSANCIO": _R("editorial_serif", "weathered_stone", [(244, 236, 224), (198, 182, 162), (116, 106, 98)], (58, 52, 50), (18, 16, 20), 10, (0.15, 0.95), 2.2, 18.0, (230, 184, 134), (118, 142, 176), "top", 0.0, 0.0, (16, 12, 8), 5, ["extrusion_3d", "bevel_relief", "selective_edge_softness", "ghost_echo", "multilayer_shadow"], "soft_dust_bokeh", "TRISTEZA_NOSTALGIA", "«{w}» transmite agotamiento: piedra gastada, colores contenidos y desenfoque selectivo.", "Luz cálida apagada con rebote frío tenue."),
    "CIENCIA": _R("precision_tech", "frosted_holo_glass", [(244, 255, 254), (118, 250, 232), (0, 178, 172)], (18, 108, 116), (6, 26, 36), 14, (0.18, 0.94), 3.2, 68.0, (0, 245, 212), (96, 192, 255), "left", 0.0, 0.03, (6, 20, 26), 4, ["extrusion_3d", "bevel_relief", "frosted_glass", "specular_sweep", "multilayer_shadow"], "bokeh_motes", "CIENCIA_CURIOSIDAD", "«{w}» remite a un mecanismo: cristal holográfico limpio con brillo especular.", "Luz cian holográfica con reflejos nítidos."),
    "DISCIPLINA_FUERZA": _R("heavy_block", "brushed_titanium", [(255, 255, 255), (178, 214, 226), (76, 114, 134)], (42, 62, 76), (12, 18, 26), 20, (0.22, 0.96), 3.8, 62.0, (0, 245, 212), (0, 230, 200), "left", 0.0, 0.0, (6, 22, 28), 5, ["extrusion_3d", "bevel_relief", "brushed_metal_texture", "specular_sweep", "multilayer_shadow"], "precision_glints", "DISCIPLINA_MOTIVACION", "«{w}» comunica orden y firmeza: titanio cepillado recto, sin distorsión, extrusión pesada.", "Luz direccional fría con barrido especular de metal."),
    "TIEMPO_NUMERO": _R("heavy_block", "brushed_titanium", [(255, 255, 255), (178, 255, 244), (0, 212, 192)], (12, 92, 98), (4, 24, 32), 16, (0.28, 0.94), 3.8, 68.0, (0, 245, 212), (140, 255, 240), "left", 0.0, 0.0, (6, 22, 28), 5, ["extrusion_3d", "bevel_relief", "brushed_metal_texture", "specular_sweep", "multilayer_shadow"], "precision_glints", "DISCIPLINA_MOTIVACION", "«{w}» es una medida de tiempo: bloque numérico preciso en titanio con destello.", "Luz turquesa de precisión."),
    "ENERGIA_ESPERANZA": _R("heavy_block", "molten_gold_chrome", [(255, 252, 232), (255, 206, 72), (240, 132, 40)], (120, 64, 16), (26, 14, 6), 18, (0.26, 0.95), 3.8, 56.0, (255, 204, 96), (255, 170, 60), "bottom", 1.5, 0.02, (24, 12, 4), 5, ["extrusion_3d", "bevel_relief", "specular_sweep", "multilayer_shadow"], "bokeh_motes", "DISCIPLINA_MOTIVACION", "«{w}» trae una promesa de recuperación: oro cálido ascendente con brillo suave.", "Luz dorada cálida que sube desde la base."),
    "NEUTRO": _R("modern_grotesk", "brushed_titanium", [(255, 255, 255), (215, 225, 240), (145, 160, 185)], (45, 52, 72), (14, 16, 28), 12, (0.28, 0.94), 2.8, 44.0, (0, 245, 212), (0, 245, 212), "bottom", 0.0, 0.0, (12, 10, 26), 5, ["extrusion_3d", "bevel_relief", "multilayer_shadow"], "bokeh_motes", "DISCIPLINA_MOTIVACION", "«{w}» actúa como complemento: titanio sobrio que no compite con la palabra dominante.", "Luz neutra fría."),
}


def _word_class(word: str) -> str:
    t = _fold(word)
    if t.isdigit():
        return "TIEMPO_NUMERO"
    for cls, lex in CLASS_LEX:
        if any(_match(t, e) for e in lex):
            return cls
    return "NEUTRO"


def _salience(word: str, idx: int, n: int) -> float:
    t = _fold(word)
    if t in NONCONTENT or t in FRAME_WORDS:
        return 0.05
    cls = _word_class(word)
    s = CLASS_W.get(cls, 0.3)
    if t.isdigit():
        s += 0.35
    if any(_match(t, e) for e in OBJECT_LEX):
        s += 0.3
    if any(_match(t, e) for e in EMOTION):
        s += 0.25
    if len(t) > 10:
        s -= 0.12
    if idx == n - 1:
        s += 0.05
    return s


def _tone_down(r: dict[str, Any]) -> dict[str, Any]:
    r = dict(r)
    r["extrusion_depth"] = max(8, int(r["extrusion_depth"] * 0.55))
    r["bevel_strength"] = round(r["bevel_strength"] * 0.8, 2)
    r["effects"] = [e for e in r["effects"] if e not in ("detached_shards", "cracks", "crystal_cracks", "melt_drips", "scene_bounce_light")]
    r["stroke_width"] = max(4, int(r["stroke_width"]) - 1)
    return r


def _seg(sid: str, text: str, role: str, weight: float, recipe: dict[str, Any], cls: str, word_for_reason: str) -> dict[str, Any]:
    seg = {k: v for k, v in recipe.items() if k not in ("reason", "lighting", "particle_motif")}
    seg.update({"id": sid, "text": text, "role": role, "weight": weight, "semantic_class": cls,
                "reason": recipe["reason"].replace("{w}", word_for_reason)})
    return seg


def design_typography_directive(
    phrase: str,
    shape: str = "single",
    slot: dict[str, Any] | None = None,
    ctx: dict[str, Any] | None = None,
    approach: str = "",
) -> dict[str, Any]:
    slot = slot or {}
    slot_id = str(slot.get("id") or ("M2" if shape == "dual" else "M1")).upper()
    arch = str(slot.get("architecture") or ("diagonal_split_duel" if shape == "dual" else "focal_left_object_right"))
    text = _clean_phrase(_digitize(phrase))
    objs = list((ctx or {}).get("objects") or [])
    art_dir = (ctx or {}).get("semantic_art_direction")
    slot_art = tsad.get_slot_art_direction(art_dir, slot_id) if isinstance(art_dir, dict) else None
    segments: list[dict[str, Any]] = []
    meaning: list[str] = []
    word_analysis: list[dict[str, Any]] = []

    def _from_slot_art(sa: dict[str, Any], side: str = "primary") -> dict[str, Any]:
        """Build a typography recipe directly from the Semantic Art Direction slot spec."""
        if side == "right":
            return {
                "font_family": str(sa.get("font_complement") or sa.get("font_family") or "precision_tech"),
                "material": str(sa.get("right_material") or "matte_editorial_ink"),
                "gradient_stops": [tuple(c) for c in (sa.get("right_gradient_stops") or [(248, 253, 255), (186, 226, 252), (104, 162, 210)])],
                "extrusion_near": tuple(sa.get("extrusion_near") or (40, 56, 72)),
                "extrusion_far": tuple(sa.get("extrusion_far") or (10, 14, 22)),
                "extrusion_depth": max(8, int(sa.get("extrusion_depth", 12))),
                "extrusion_vec": (0.20, 0.96),
                "bevel_strength": float(sa.get("bevel_strength", 2.4)),
                "shininess": float(sa.get("shininess", 36.0)),
                "rim_glow_rgb": tuple(sa.get("right_rim_rgb") or sa.get("rim_glow_rgb") or (0, 245, 212)),
                "bounce_rgb": tuple(sa.get("right_rim_rgb") or sa.get("bounce_rgb") or (0, 245, 212)),
                "bounce_from": "left",
                "tilt_deg": 0.0,
                "perspective_skew": 0.0,
                "stroke_rgb": tuple(sa.get("stroke_rgb") or (10, 14, 22)),
                "stroke_width": max(4, int(sa.get("stroke_width", 5))),
                "effects": [e for e in (sa.get("effects") or ["extrusion_3d", "multilayer_shadow"]) if e not in ("cracks", "edge_roughen", "melt_drips", "per_letter_jitter")],
                "per_letter_jitter": False,
                "particle_motif": str(sa.get("particle_motif") or "none"),
                "style_profile": str(sa.get("style_profile") or "DISCIPLINA_MOTIVACION"),
                "reason": f"Dirección semántica ({sa.get('universe_label', '')}): {sa.get('letter_form', '')}.",
                "lighting": str(sa.get("lighting_summary") or ""),
            }
        return {
            "font_family": str(sa.get("font_family") or "heavy_block"),
            "material": str(sa.get("material") or "matte_editorial_ink"),
            "gradient_stops": [tuple(c) for c in (sa.get("gradient_stops") or [(252, 250, 245), (220, 216, 208), (150, 146, 140)])],
            "extrusion_near": tuple(sa.get("extrusion_near") or (48, 48, 56)),
            "extrusion_far": tuple(sa.get("extrusion_far") or (12, 12, 18)),
            "extrusion_depth": int(sa.get("extrusion_depth", 12)),
            "extrusion_vec": tuple(sa.get("extrusion_vec") or (0.22, 0.96)),
            "bevel_strength": float(sa.get("bevel_strength", 2.6)),
            "shininess": float(sa.get("shininess", 32.0)),
            "rim_glow_rgb": tuple(sa.get("rim_glow_rgb") or (255, 212, 0)),
            "bounce_rgb": tuple(sa.get("bounce_rgb") or (0, 245, 212)),
            "bounce_from": str(sa.get("bounce_from") or "bottom"),
            "tilt_deg": float(sa.get("tilt_deg", 0.0)),
            "perspective_skew": float(sa.get("perspective_skew", 0.0)),
            "stroke_rgb": tuple(sa.get("stroke_rgb") or (12, 12, 18)),
            "stroke_width": int(sa.get("stroke_width", 5)),
            "effects": list(sa.get("effects") or ["extrusion_3d", "multilayer_shadow"]),
            "per_letter_jitter": bool(sa.get("per_letter_jitter", False)),
            "particle_motif": str(sa.get("particle_motif") or "none"),
            "style_profile": str(sa.get("style_profile") or "PSICOLOGIA_CONFLICTO_MENTAL"),
            "reason": f"Dirección semántica ({sa.get('universe_label', '')}): {sa.get('letter_form', '')}.",
            "lighting": str(sa.get("lighting_summary") or ""),
        }

    if shape == "dual":
        left, right = [p.strip() for p in text.split("|", 1)]
        lw, rw = _orig_words(left), _orig_words(right)
        lcls = max((_word_class(w) for w in lw), key=lambda c: CLASS_W.get(c, 0)) if lw else "CAOS_RUIDO"
        rcls = max((_word_class(w) for w in rw), key=lambda c: CLASS_W.get(c, 0)) if rw else "DISCIPLINA_FUERZA"
        if lcls == "NEUTRO":
            lcls = "CAOS_RUIDO"
        if rcls == "NEUTRO":
            rcls = "DISCIPLINA_FUERZA"
        if slot_art is not None:
            lrec = _from_slot_art(slot_art, side="primary")
            rrec = _from_slot_art(slot_art, side="right")
            motif = str(slot_art.get("particle_motif") or "none")
            fx_reason = str(slot_art.get("effects_reason") or "")
        else:
            lrec, rrec = RECIPES[lcls], RECIPES[rcls]
            if lrec["material"] == rrec["material"] and lrec["font_family"] == rrec["font_family"]:
                lrec = RECIPES["CAOS_RUIDO"]
                rrec = RECIPES["DISCIPLINA_FUERZA"] if rrec["material"] != "brushed_titanium" else RECIPES["CIENCIA"]
                lcls, rcls = "CAOS_RUIDO", ("DISCIPLINA_FUERZA" if rrec is RECIPES["DISCIPLINA_FUERZA"] else "CIENCIA")
            motif = lrec["particle_motif"] if lcls == "CAOS_RUIDO" else "chaos_embers_vs_calm_glints"
            fx_reason = "Oposición visual entre estado problema y estado solución."
        segments.append(_seg("left", left, "split_left", 1.0, lrec, lcls, left))
        m_num = re.match(r"^(\d+)\s+(.+)$", right)
        if m_num:
            segments.append(_seg("right_num", m_num.group(1), "split_right_num", 1.18, rrec, "TIEMPO_NUMERO", m_num.group(1)))
            segments.append(_seg("right_unit", m_num.group(2), "split_right_unit", 0.64, _tone_down(rrec), rcls, m_num.group(2)))
        else:
            segments.append(_seg("right", right, "split_right", 0.98, rrec, rcls, right))
        dominant = left
        secondary = [right]
        hier = {"dominant_word": left, "layout": "contraste_dual", "ratio": 1.0, "nota": "Dos polos claros: izquierda = conflicto/costo, derecha = contraste/salida; cada lado con material coherente al tema."}
        meaning.append(f"Oposición formal semántica ({(slot_art or {}).get('universe_label', 'REINICIA')}): «{left}» ({lrec['material']}) vs «{right}» ({rrec['material']}).")
        primary_style, secondary_style = lrec["style_profile"], rrec["style_profile"]
        layout_mode = "dual_world_contrast"
        composition = "Franja superior dividida en alto contraste: ambos polos claros sobre las coronas sin tocar rostros ni ojos."
        lighting = str((slot_art or {}).get("lighting_summary") or f"Izquierda: {lrec['lighting']} Derecha: {rrec['lighting']}")
        palette = [lrec["rim_glow_rgb"], rrec["rim_glow_rgb"]]
    else:
        is_q = text.startswith("¿") or text.endswith("?")
        words = _orig_words(text)
        n = len(words)
        sal = [_salience(w, i, n) for i, w in enumerate(words)]
        d = max(range(n), key=lambda i: sal[i]) if n else 0
        for i, w in enumerate(words):
            word_analysis.append({"word": w, "class": _word_class(w), "salience": round(sal[i], 2)})
        pre, hero, post = words[:d], words[d], words[d + 1:]
        if hero.isdigit() and post and _fold(post[0]) in (set(UNIT_NORM) | {"am", "pm"}):
            hero, post = f"{hero} {post[0]}", post[1:]
        elif pre and pre[-1].isdigit() and _fold(hero) in (set(UNIT_NORM) | {"am", "pm"}):
            hero, pre = f"{pre[-1]} {hero}", pre[:-1]
        if len(pre) == 1 and _fold(pre[0]) in (ARTICLES | POSSESSIVES):
            hero = f"{pre[0]} {hero}"
            pre = []
        if pre and post:
            if len(pre) <= len(post):
                hero = f"{' '.join(pre)} {hero}"
                pre = []
            else:
                hero = f"{hero} {' '.join(post)}"
                post = []
        if pre and len(pre) == 1 and _fold(pre[0]) in (ARTICLES | POSSESSIVES):
            hero = f"{pre[0]} {hero}"
            pre = []
        hero_words = [w for w in _orig_words(hero) if _fold(w) not in NONCONTENT]
        hcls = max((_word_class(w) for w in hero_words), key=lambda c: CLASS_W.get(c, 0)) if hero_words else "NEUTRO"
        if hcls == "NEUTRO":
            others = [(_word_class(w), CLASS_W.get(_word_class(w), 0)) for w in words if _word_class(w) != "NEUTRO"]
            if others:
                hcls = max(others, key=lambda x: x[1])[0]
        if any(p in _fold(text) for p in HIDDEN_PHRASES) and hcls in ("NEUTRO", "ENERGIA_ESPERANZA", "DINERO_COSTO"):
            hcls = "OCULTO_SILENCIOSO"

        if slot_art is not None:
            hrec = _from_slot_art(slot_art, side="primary")
            comp_font = str(slot_art.get("font_complement") or "modern_grotesk")
            motif = str(slot_art.get("particle_motif") or "none")
            fx_reason = str(slot_art.get("effects_reason") or "")
        else:
            hrec = RECIPES[hcls]
            comp_font = hrec["font_family"]
            motif = hrec["particle_motif"]
            fx_reason = hrec["reason"].replace("{w}", hero)

        rows = []
        if pre:
            rows.append(("pre", " ".join(pre), 0.52))
        rows.append(("hero", hero, 1.35 if (pre or post) else 1.2))
        if post:
            rows.append(("post", " ".join(post), 0.56))
        if is_q and rows:
            r0_id, r0_t, r0_w = rows[0]
            rows[0] = (r0_id, f"¿{r0_t}", r0_w)
            rl_id, rl_t, rl_w = rows[-1]
            rows[-1] = (rl_id, f"{rl_t}?", rl_w)
        for sid, t, w in rows:
            if sid == "hero":
                segments.append(_seg("hero", t, "dominant", w, hrec, hcls, t))
            else:
                comp_rec = _tone_down(hrec)
                comp_rec["font_family"] = comp_font
                # Crisp neutral-ivory/clean complement so dominant word owns color & material contrast
                comp_rec["material"] = "matte_editorial_ink" if hrec["material"] != "matte_editorial_ink" else "brushed_titanium"
                comp_rec["gradient_stops"] = [(250, 250, 248), (222, 226, 232), (168, 174, 186)]
                comp_rec["tilt_deg"] = hrec["tilt_deg"] * 0.5
                comp_rec["perspective_skew"] = hrec["perspective_skew"] * 0.4
                segments.append(_seg(sid, t, "complement_" + sid, w, comp_rec, "COMPLEMENTO_SEMANTICO", t))
        dominant = hero
        secondary = [r[1] for r in rows if r[0] != "hero"]
        ratio = round(1.35 / 0.5, 2) if (pre or post) else 1.0
        hier = {"dominant_word": hero, "layout": "+".join(r[0] for r in rows), "ratio": ratio,
                "nota": "La palabra dominante fija la lectura en <1 s; complementos sobrios en contraste limpio."}
        meaning.append(hrec["reason"].replace("{w}", hero))
        if fx_reason:
            meaning.append(f"Justificación conceptual de efectos: {fx_reason}")
        primary_style = hrec["style_profile"]
        secondary_style = (
            "CIENCIA_CURIOSIDAD" if primary_style == "PSICOLOGIA_CONFLICTO_MENTAL"
            else ("DISCIPLINA_MOTIVACION" if primary_style != "DISCIPLINA_MOTIVACION" else "CIENCIA_CURIOSIDAD")
        )
        layout_mode = "vertical_cinematic_monolith" if arch == "centered_hero_metaphor" else "kinetic_anchor_stack"
        composition = {
            "focal_left_object_right": "Pila tipográfica en el espacio limpio superior derecho dialogando con el elemento narrativo; rostro y reloj 100% libres.",
            "centered_hero_metaphor": "Monolito tipográfico en el vacío atmosférico izquierdo con margen de seguridad frente al rostro y props orbitales.",
        }.get(arch, "Bloque tipográfico en el mayor espacio negativo disponible.")
        lighting = str((slot_art or {}).get("lighting_summary") or hrec["lighting"])
        palette = [hrec["rim_glow_rgb"], hrec["bounce_rgb"]]

    obj_rel = ""
    if objs:
        obj_rel = f"Objetos del guion que anclan escena y luz: {', '.join(objs[:4])}."
    pers = ", ".join(slot.get("personajes") or []) or "personaje del Trío"
    scene_relations = f"Personajes en escena: {pers}. Entorno semántico: {(slot_art or {}).get('scene_world', 'focus_desk_timer')}. {obj_rel}".strip()

    all_effects = sorted({e for s in segments for e in s["effects"]})
    letter_form = str((slot_art or {}).get("letter_form") or "tipografía jerárquica con contraste de material")
    vol_depth = max((int(s.get("extrusion_depth") or 0) for s in segments), default=12)
    return {
        "phrase": text, "shape": shape, "approach": approach, "architecture": arch, "layout_mode": layout_mode,
        "semantic_universe_id": str((slot_art or {}).get("universe_id") or "HABITOS_PRODUCTIVIDAD"),
        "semantic_universe_label": str((slot_art or {}).get("universe_label") or ""),
        "scene_world": str((slot_art or {}).get("scene_world") or "focus_desk_timer"),
        "font_family": segments[0]["font_family"] if segments else "heavy_block",
        "letter_form": letter_form,
        "volume_depth_px": vol_depth,
        "dominant_word": dominant, "secondary_words": secondary, "size_hierarchy": hier, "word_analysis": word_analysis,
        "segments": segments,
        "materials": sorted({s["material"] for s in segments}),
        "colors_rgb": [list(c) for c in palette],
        "effects_3d": all_effects,
        "effects_conceptual_reason": fx_reason,
        "lighting": lighting, "composition": composition,
        "scene_relations": scene_relations, "meaning_reinforcement": meaning,
        "primary_style": primary_style, "secondary_style": secondary_style,
        "hybrid_style_label": f"{primary_style} + {secondary_style}" if secondary_style != primary_style else primary_style,
        "particle_motif": motif,
        "narrative_justifications": meaning + [composition, lighting],
    }


# ---------------------------------------------------------------- selection

SLOT_AFFINITY = {
    "focal_left_object_right": {"IDENTIFICACION": 4, "CONFLICTO": 4, "URGENCIA": 3, "CONSECUENCIA_INESPERADA": 3, "DOLOR_OCULTO": 1, "CURIOSIDAD": 1, "REVELACION": 1},
    "diagonal_split_duel": {"CONTRASTE": 4},
    "centered_hero_metaphor": {"CURIOSIDAD": 4, "DOLOR_OCULTO": 4, "REVELACION": 3, "CONSECUENCIA_INESPERADA": 2, "IDENTIFICACION": 1, "CONFLICTO": 1},
}
DEFAULT_SLOTS = [
    {"id": "M1", "architecture": "focal_left_object_right"},
    {"id": "M2", "architecture": "diagonal_split_duel"},
    {"id": "M3", "architecture": "centered_hero_metaphor"},
]


def _dedupe_and_split(evals: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ordered = sorted(evals, key=lambda e: (-e["heuristic_score_0_100"], len(e["text"])))
    kept: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []
    for e in ordered:
        if e["discard_reasons"]:
            dropped.append(e)
            continue
        dup = next((k for k in kept if _sim(k["text"], e["text"]) >= 0.6), None)
        if dup:
            e = dict(e)
            e["discard_reasons"] = ["repetitiva"]
            e["duplicate_of"] = dup["text"]
            dropped.append(e)
            continue
        kept.append(e)
    return kept, dropped


def _select(kept: list[dict[str, Any]], all_evals: list[dict[str, Any]], slots: list[dict[str, Any]], prior: dict[str, int], excluded: set[str], ctx: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    editorial_types = {
        "screen_label", "screen_contrast", "screen_contrast_compact",
        "template_hidden", "template_hidden_noun", "template_number", "template_question",
        "template_revelation", "template_warning", "template_tension", "template_cost_number",
        "contrast_pair", "contrast_pair_num", "contrast_pair_sol", "contrast_time", "contrast_cost_paradox",
    }
    pools: list[list[tuple[float, dict[str, Any], bool, str]]] = []
    for s in slots:
        arch = s.get("architecture", "focal_left_object_right")
        need_dual = arch == "diagonal_split_duel"
        pool = []
        for e in kept:
            if (e["shape"] == "dual") != need_dual or _fold(e["text"]) in excluded:
                continue
            aff = SLOT_AFFINITY.get(arch, {}).get(e["approach"], 0)
            src_type = str((e.get("source") or {}).get("type") or "")
            ed_bonus = 5.0 if src_type in editorial_types else 0.0
            d_preview = design_typography_directive(e["text"], e["shape"], s, ctx, e["approach"])
            vis_sig = f"{d_preview.get('primary_style')}|{d_preview.get('font_family')}|{','.join(d_preview.get('materials') or [])}"
            pool.append((e["heuristic_score_0_100"] + aff + ed_bonus + prior.get(e["approach"], 0), e, False, vis_sig))
        pool.sort(key=lambda x: -x[0])
        # Keep top 12 PLUS best candidate of any additional psychological approach so 3-approach diversity is always reachable
        top_pool = pool[:12]
        seen_ap = {x[1]["approach"] for x in top_pool}
        for item in pool[12:]:
            ap = item[1]["approach"]
            if ap not in seen_ap:
                top_pool.append(item)
                seen_ap.add(ap)
        pool = top_pool
        if not pool:  # low-confidence fallback: best available of right shape even if discarded for soft reasons
            soft = {"abstracta_sin_contexto", "sin_promesa_o_conflicto", "repite_titulo"}
            cand = [e for e in all_evals if (e["shape"] == "dual") == need_dual and set(e["discard_reasons"]) <= soft and e["text"]]
            cand.sort(key=lambda e: -e["heuristic_score_0_100"])
            for e in cand[:6]:
                d_preview = design_typography_directive(e["text"], e["shape"], s, ctx, e["approach"])
                vis_sig = f"{d_preview.get('primary_style')}|{d_preview.get('font_family')}|{','.join(d_preview.get('materials') or [])}"
                pool.append((e["heuristic_score_0_100"] - 20, e, True, vis_sig))
        pools.append(pool)
    if any(not p for p in pools):
        raise ValueError("No se pudieron generar propuestas de copy suficientes para todos los slots.")
    best, best_val = None, -1e9
    for combo in itertools.product(*pools):
        approaches = [c[1]["approach"] for c in combo]
        vis_sigs = [c[3] for c in combo]
        dup_approaches = len(approaches) - len(set(approaches))
        # Strict priority: 3 distinct psychological approaches ALWAYS outweigh style/lexical tie-breakers!
        penalty = 120.0 * dup_approaches
        dup_styles = len(vis_sigs) - len(set(vis_sigs))
        if dup_styles > 0:
            penalty += 28.0 * dup_styles
        # Enforce lexical & conceptual diversity across the 3 proposals: penalise shared content roots AND similar text!
        for (_, a, _, _), (_, b, _, _) in itertools.combinations(combo, 2):
            ea = set((a.get("promise_alignment") or {}).get("evidence_block_ids") or [])
            eb = set((b.get("promise_alignment") or {}).get("evidence_block_ids") or [])
            if ea & eb:
                penalty += 150.0
            ka = {_key(t) for t in _tok(a["text"]) if t not in NONCONTENT and t not in FRAME_WORDS and not t.isdigit()}
            kb = {_key(t) for t in _tok(b["text"]) if t not in NONCONTENT and t not in FRAME_WORDS and not t.isdigit()}
            shared = ka & kb
            if shared:
                penalty += 22.0 * len(shared)
            if _sim(a["text"], b["text"]) > 0.34:
                penalty += 40.0
        val = sum(c[0] for c in combo) - penalty
        if val > best_val:
            best, best_val = combo, val
    out = []
    for s, (sel_score, e, fb, _sl) in zip(slots, best):  # type: ignore[arg-type]
        out.append({"slot": s, "eval": e, "selection_score": round(sel_score, 1), "low_confidence": fb})
    return out


def _build_rationale(e: dict[str, Any]) -> str:
    src = e.get("source") or {}
    ev = str(src.get("evidence") or "")
    return (f"{APPROACH_WHY.get(e['approach'], '')} Evidencia en el guion ({src.get('beat') or 'n/d'}): «{ev}». "
            f"Puntuación heurística interna {e['heuristic_score_0_100']}/100 (no es CTR real).")


# ---------------------------------------------------------------- registry & learning

MIN_VIDEOS_PER_ARM = 8
MIN_IMPRESSIONS_PER_VIDEO = 1000
Z_THRESHOLD = 2.58
VALID_DECISIONS = ("selected", "approved", "rejected", "published")


def default_registry_path() -> str:
    return os.environ.get("F13_COPY_REGISTRY_PATH") or os.path.join(D, "work", "f13_copy_registry", "copy_registry.json")


def _load_registry(path: str) -> dict[str, Any]:
    doc = _read_json(path, None)
    if not isinstance(doc, dict) or "episodes" not in doc:
        doc = {"schema_version": 1, "engine_version": ENGINE_VERSION, "episodes": {}}
    return doc


def _save_registry(path: str, doc: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".copy_registry_", suffix=".tmp", dir=os.path.dirname(os.path.abspath(path)))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=2, ensure_ascii=False)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def record_proposals(result: dict[str, Any], registry_path: str | None = None) -> str:
    path = registry_path or default_registry_path()
    doc = _load_registry(path)
    pid = result["project_id"]
    ep = doc["episodes"].setdefault(pid, {"decisions": [], "real_results": [], "published": None, "previous_proposals": []})
    snap = {
        "recorded_at": _now_iso(), "script_hash": result.get("script_hash", ""), "title": result.get("title", ""),
        "candidates_generated": result["candidates_generated"], "candidates_kept": result["candidates_kept"],
        "discarded_by_reason": result["discarded_by_reason"], "top_candidates": result["top_candidates"][:30],
        "discarded_examples": result["discarded_examples"][:20],
        "selected": [{
            "variant_id": s["slot_id"], "text": s["text"], "approach": s["approach"],
            "heuristic_score_0_100": s["heuristic_score_0_100"], "axes": s["axes"], "score_kind": "heuristic_internal",
            "low_confidence": s["low_confidence"],
            "typography": {"primary_style": s["typography_directive"]["primary_style"], "hybrid_style_label": s["typography_directive"]["hybrid_style_label"],
                           "dominant_word": s["typography_directive"]["dominant_word"], "materials": s["typography_directive"]["materials"],
                           "effects_3d": s["typography_directive"]["effects_3d"]},
        } for s in result["selected"]],
    }
    if result.get("editorial_intelligence"):
        from thumbnail_editorial_intelligence import digest, write_artifact
        editorial = result["editorial_intelligence"]
        snap["editorial_script_sha256"] = editorial["brief"]["script_sha256"]
        snap["editorial_selected"] = result["selected"]
        history = ep.setdefault("editorial_history", [])
        revision = {"script_sha256": snap["editorial_script_sha256"], "title": result["title"],
                    "selected": result["selected"], "engine_version": editorial["brief"]["engine_version"]}
        revision_id = digest(revision)
        if not any(r["revision_id"] == revision_id for r in history):
            history.append({"revision_id": revision_id, "recorded_at": _now_iso(), **revision})
    if ep.get("proposals") and ep["proposals"].get("script_hash") != snap["script_hash"]:
        ep["previous_proposals"] = (ep.get("previous_proposals") or [])[-2:] + [ep["proposals"]]
    ep["proposals"] = snap
    ep["updated_at"] = _now_iso()
    if result.get("editorial_intelligence"):
        write_artifact(path, doc)
    else:
        _save_registry(path, doc)
    return path


def _episode(doc: dict[str, Any], project_id: str) -> dict[str, Any]:
    ep = doc["episodes"].get(project_id)
    if not ep or not ep.get("proposals"):
        raise KeyError(f"Episodio sin propuestas registradas: {project_id}")
    return ep


def record_decision(project_id: str, variant_id: str, decision: str, note: str = "", registry_path: str | None = None) -> dict[str, Any]:
    if decision not in VALID_DECISIONS:
        raise ValueError(f"Decisión inválida: {decision} (válidas: {VALID_DECISIONS})")
    path = registry_path or default_registry_path()
    doc = _load_registry(path)
    ep = _episode(doc, project_id)
    sel = next((s for s in ep["proposals"]["selected"] if s["variant_id"] == variant_id), None)
    if not sel:
        raise KeyError(f"Variante no registrada: {variant_id}")
    entry = {"ts": _now_iso(), "variant_id": variant_id, "text": sel["text"], "approach": sel["approach"], "decision": decision, "note": note, "by": "human",
             "script_hash": ep["proposals"].get("script_hash"), "title": ep["proposals"].get("title"),
             "editorial_revision_id": (ep.get("editorial_history") or [{}])[-1].get("revision_id")}
    ep["decisions"].append(entry)
    if decision == "published":
        ep["published"] = {"variant_id": variant_id, "text": sel["text"], "approach": sel["approach"], "published_at": _now_iso()}
    from thumbnail_editorial_intelligence import write_artifact
    write_artifact(path, doc)
    return entry


def record_real_ctr(project_id: str, variant_id: str, impressions: int, clicks: int, source: str = "youtube_analytics",
                    measured_at: str = "", registry_path: str | None = None) -> dict[str, Any]:
    if impressions <= 0 or clicks < 0 or clicks > impressions:
        raise ValueError("Datos de CTR inválidos (impressions>0 y 0<=clicks<=impressions).")
    path = registry_path or default_registry_path()
    doc = _load_registry(path)
    ep = _episode(doc, project_id)
    sel = next((s for s in ep["proposals"]["selected"] if s["variant_id"] == variant_id), None)
    if not sel:
        raise KeyError(f"Variante no registrada: {variant_id}")
    entry = {"variant_id": variant_id, "text": sel["text"], "approach": sel["approach"],
             "primary_style": sel["typography"]["primary_style"], "impressions": int(impressions), "clicks": int(clicks),
             "ctr": round(clicks / impressions, 5), "source": source, "real": source == "youtube_analytics",
             "measured_at": measured_at or _now_iso()}
    ep["real_results"].append(entry)
    _save_registry(path, doc)
    return entry


def learning_summary(registry_path: str | None = None) -> dict[str, Any]:
    path = registry_path or default_registry_path()
    doc = _load_registry(path)
    arms: dict[str, list[dict[str, Any]]] = {}
    n_prop = n_dec = 0
    dec_counts: dict[str, int] = {}
    for ep in doc["episodes"].values():
        if ep.get("proposals"):
            n_prop += 1
        for d in ep.get("decisions") or []:
            n_dec += 1
            dec_counts[d["decision"]] = dec_counts.get(d["decision"], 0) + 1
        for r in ep.get("real_results") or []:
            if r.get("real") and r["impressions"] >= MIN_IMPRESSIONS_PER_VIDEO:
                arms.setdefault(r["approach"], []).append(r)
    stats = {}
    for a, rs in arms.items():
        imp = sum(r["impressions"] for r in rs)
        clk = sum(r["clicks"] for r in rs)
        stats[a] = {"videos": len(rs), "impressions": imp, "clicks": clk, "pooled_ctr": round(clk / imp, 5) if imp else 0.0}
    eligible = {a: s for a, s in stats.items() if s["videos"] >= MIN_VIDEOS_PER_ARM}
    prior: dict[str, int] = {}
    notes = []
    if len(eligible) >= 2:
        tot_i = sum(s["impressions"] for s in eligible.values())
        tot_c = sum(s["clicks"] for s in eligible.values())
        for a, s in eligible.items():
            o_i, o_c = tot_i - s["impressions"], tot_c - s["clicks"]
            p = tot_c / tot_i if tot_i else 0
            se = math.sqrt(max(1e-12, p * (1 - p) * (1 / s["impressions"] + 1 / max(1, o_i))))
            z = (s["pooled_ctr"] - (o_c / max(1, o_i))) / se
            stats[a]["z_vs_rest"] = round(z, 2)
            if z >= Z_THRESHOLD:
                prior[a] = 2
            elif z <= -Z_THRESHOLD:
                prior[a] = -2
        notes.append("Prior acotado (±2 pts) solo como desempate; asociación observacional, no causalidad (episodios distintos).")
    else:
        notes.append(f"Datos insuficientes: se requieren >= {MIN_VIDEOS_PER_ARM} videos con >= {MIN_IMPRESSIONS_PER_VIDEO} impresiones por enfoque en al menos 2 enfoques. No se ajusta ningún criterio.")
    return {
        "registry_path": path, "episodes_with_proposals": n_prop, "human_decisions": n_dec, "decision_counts": dec_counts,
        "real_ctr_by_approach": stats, "min_videos_per_arm": MIN_VIDEOS_PER_ARM,
        "min_impressions_per_video": MIN_IMPRESSIONS_PER_VIDEO, "z_threshold": Z_THRESHOLD,
        "data_sufficient": bool(prior) or len(eligible) >= 2, "prior_adjustments": prior, "notes": notes,
        "score_disclaimer": "heuristic_score_0_100 es una puntuación interna; el CTR real proviene solo de YouTube Analytics.",
    }


# ---------------------------------------------------------------- public entry point

def generate_copy_proposals(
    project_dir: str = "",
    slots: list[dict[str, Any]] | None = None,
    analysis: dict[str, Any] | None = None,
    title_override: str = "",
    registry_path: str | None = None,
    record: bool = False,
    ctx: dict[str, Any] | None = None,
    editorial: bool = True,
    **ctx_kwargs: Any,
) -> dict[str, Any]:
    """Full pipeline: context -> >=10 candidates -> evaluate/discard -> diverse selection -> typography directives."""
    ctx = ctx or load_script_context(project_dir, title_override=title_override, **ctx_kwargs)
    slots = list(slots or DEFAULT_SLOTS)
    cands = generate_candidates(ctx)
    editorial_report = None
    if editorial:
        import thumbnail_editorial_intelligence as intelligence
        from thumbnail_audience_intelligence import analyze_audience
        brief = intelligence.build_from_context(ctx)
        comments = os.path.join(project_dir, "youtube_comments.json") if project_dir else None
        audience = analyze_audience(brief, comments_path=comments)
        evals = intelligence.enrich_candidates(cands, ctx, brief, audience)
        editorial_report = {"brief": brief, "audience": audience,
                            "approach_coverage": intelligence.approach_coverage(brief),
                            "concepts": [{**e["editorial_concept"], "alignment": e["promise_alignment"],
                                          "evaluation": e["click_potential"], "discard_reasons": e["discard_reasons"]} for e in evals]}
    else:
        evals = [evaluate_copy(c, ctx) for c in cands]
    kept, dropped = _dedupe_and_split(evals)

    reg_path = registry_path or default_registry_path()
    learning = learning_summary(reg_path)
    if editorial:
        # Legacy aggregates lack title/traffic/window controls. Preserve their
        # history, but don't use them as a prior in the new editorial pipeline.
        from thumbnail_audience_intelligence import reviewed_priors
        cohort = (ctx.get("source_script", {}).get("idea") or {}).get("analytics_cohort")
        learning["prior_adjustments"] = reviewed_priors(cohort, reg_path)
        learning["notes"] = learning["notes"] + ["Inteligencia editorial: priors históricos no aplicados sin contexto comparable."]
        from f13_editorial_analytics import comparable_feedback, summarize
        idea = (ctx.get("source_script") or {}).get("idea") or {}
        category = idea.get("categoria") or idea.get("enfoque_id")
        editorial_report["observational_feedback"] = comparable_feedback(
            summarize(), category, fields={"copy", "title", "approach", "composition", "emotion", "promise", "guard_originality"}
        ) if category else []
    excluded: set[str] = set()
    doc = _load_registry(reg_path)
    ep_prev = (doc["episodes"].get(ctx["project_id"]) or {})
    for d in ep_prev.get("decisions") or []:
        if d["decision"] == "rejected":
            excluded.add(_fold(d["text"]))

    chosen = _select(kept, evals, slots, learning["prior_adjustments"], excluded, ctx=ctx)
    selected = []
    for ch in chosen:
        e, s = ch["eval"], ch["slot"]
        directive = design_typography_directive(e["text"], e["shape"], {**s, "personajes": s.get("personajes")}, ctx, e["approach"])
        selected.append({
            "slot_id": s["id"], "text": e["text"], "shape": e["shape"], "approach": e["approach"],
            "heuristic_score_0_100": e["heuristic_score_0_100"], "score_kind": "heuristic_internal", "axes": e["axes"],
            "rationale": _build_rationale(e), "why_click": APPROACH_WHY.get(e["approach"], ""),
            "evidence": e.get("source"), "low_confidence": ch["low_confidence"],
            "learned_prior_bonus": learning["prior_adjustments"].get(e["approach"], 0),
            "typography_directive": directive,
        })
        if editorial_report:
            selected[-1].update({k: e[k] for k in ("promise_alignment", "click_potential", "editorial_concept", "legacy_heuristic_score_0_100", "legacy_copy_axes")})
            selected[-1]["art_handoff"] = intelligence.art_handoff(selected[-1], brief, s, ctx["semantic_art_direction"])
            directive["editorial_promise"] = selected[-1]["art_handoff"]
    if editorial_report:
        resolved_art = tsad.apply_editorial_promises(ctx["semantic_art_direction"], selected)
        directed_ctx = {**ctx, "semantic_art_direction": resolved_art}
        for selection, slot in zip(selected, slots):
            final_directive = design_typography_directive(selection["text"], selection["shape"], slot, directed_ctx, selection["approach"])
            final_directive["editorial_promise"] = selection["art_handoff"]
            final_directive["narrative_justifications"].append(f"Promesa respaldada por {', '.join(selection['promise_alignment']['evidence_ids'])}.")
            selection["typography_directive"] = final_directive
    reasons: dict[str, int] = {}
    for e in dropped:
        for r in e["discard_reasons"]:
            reasons[r] = reasons.get(r, 0) + 1
    result = {
        "ok": True, "engine_version": ENGINE_VERSION, "project_id": ctx["project_id"], "script_hash": (analysis or {}).get("script_hash", ""),
        "title": ctx["title"],
        "semantic_art_direction": ctx.get("semantic_art_direction"),
        "context_summary": {
            "viewer_problem": ctx["viewer_problem"], "conflict": ctx["conflict"], "transformation": ctx["transformation"],
            "promesa": ctx["promesa"], "numbers": [n["label"] for n in ctx["numbers"]][:8], "objects": ctx["objects"][:8],
            "named_terms": ctx["named_terms"][:6], "concept_heads": [h["head"] for h in ctx["heads"]][:8],
            "impact_moments": [{"beat": s["beat"], "impact": s["impact"], "text": s["text"][:140]} for s in ctx["top_sentences"][:5]],
            "characters": ctx["characters"], "audience": ctx["audience"],
        },
        "candidates_generated": len(evals), "candidates_kept": len(kept), "meets_min_10_candidates": len(evals) >= 10,
        "discarded_by_reason": reasons,
        "top_candidates": [{"text": e["text"], "approach": e["approach"], "heuristic_score_0_100": e["heuristic_score_0_100"], "axes": e["axes"]} for e in kept[:30]],
        "discarded_examples": [{"text": e["text"], "reasons": e["discard_reasons"], "heuristic_score_0_100": e["heuristic_score_0_100"]} for e in dropped[:40]],
        "selected": selected,
        "learning": {k: learning[k] for k in ("data_sufficient", "prior_adjustments", "notes", "episodes_with_proposals", "human_decisions")},
        "score_disclaimer": "Las puntuaciones son HEURÍSTICAS internas; no predicen ni miden CTR real.",
        "external_calls": 0,
    }
    if editorial_report:
        editorial_report["selection_status"] = "awaiting_human_approval"
        editorial_report["diverse_approaches"] = len({s["approach"] for s in selected}) == len(slots)
        editorial_report["distinct_content_ideas"] = len({s["editorial_concept"]["content_idea"] for s in selected}) == len(slots)
        editorial_report["meets_min_10_concepts"] = len(evals) >= 10
        if not all(editorial_report[k] for k in ("diverse_approaches", "distinct_content_ideas", "meets_min_10_concepts")):
            editorial_report["selection_status"] = "needs_editorial_review_insufficient_diversity_or_evidence"
        result["editorial_intelligence"] = editorial_report
        result["semantic_art_direction"] = tsad.apply_editorial_promises(ctx["semantic_art_direction"], selected)
        if project_dir and record:
            intelligence.write_artifact(os.path.join(project_dir, "thumbnail_editorial_brief.json"), brief)
            intelligence.write_artifact(os.path.join(project_dir, "thumbnail_audience_brief.json"), audience)
            intelligence.write_artifact(os.path.join(project_dir, "thumbnail_editorial_proposals.json"), editorial_report)
    if record:
        result["registry_path"] = record_proposals(result, reg_path)
    return result
