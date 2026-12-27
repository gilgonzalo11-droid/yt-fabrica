"""Deep channel-aware 24/7 YouTube Niche Trend Radar, Mega-Viral (<3m, 1M+) Radar & contextual search."""

from __future__ import annotations

import base64
import concurrent.futures
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone

import requests

import media_tools
import radar
import vidiq_mcp

D = os.path.dirname(os.path.abspath(__file__))
SEEN_POOL_PATH = os.path.join(D, "work", "radar_seen_pool.json")
MEGA_VIRAL_CACHE_PATH = os.path.join(D, "work", "mega_viral_pool_cache.json")
QUERY_CACHE_PATH = os.path.join(D, "work", "trends_query_cache.json")

MIN_VIEWS_FLOOR = 2_000
YELLOW_MIN_VIEWS = 500_000
RED_MIN_VIEWS = 1_000_000
RED_MAX_DAYS = 90.0

_SEARCH_API_BLOCKED_UNTIL = 0.0

_ISO_DUR_RE = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")
_PT_PHRASE_RE = re.compile(
    r"ç[ãa]o\b|ções\b|\be\s+a\s+base\b|\bpara\s+o\b|\bno\s+seu\b|\bna\s+sua\b|\bseu\s+c[eé]rebro\b|\bcom\s+o\b"
)

_DEFAULT_EXCLUDE_TERMS = {
    "masterchef", "telefe", "gran hermano", "tinelli", "bailando", "cocina", "receta",
    "hornear", "reality", "farándula", "farandula", "bukele", "milei", "petro", "maduro",
    "política", "politica", "elecciones", "congreso", "noticiero", "noticias", "cnn",
    "c5n", "tn en vivo", "prédica", "predica", "pastor evangélico", "pastor cristiano",
    "iglesia", "evangelio", "sermón", "sermon", "biblia", "dios te", "alegría en cristo",
    "camionero", "trailero", "gameplay", "minecraft", "roblox", "free fire", "fifa",
    "fútbol", "futbol", "goles", "reggaeton", "videoclip", "official video", "lyrics",
    "karaoke", "joyería", "joyeria", "compras en usa", "#shorts", "unboxing", "araña",
    "tarántula", "netflix", "cien años de soledad", "canciones infantiles", "la vaca lola",
    "letra ||", "(letra)", "conmebol", "messi",
}

_EXCLUDED_CATEGORIES = {"10", "17", "20", "25", "44"}

_NICHE_POSITIVE_STEMS = (
    "psicolog", "neuro", "cerebr", "hábit", "habit", "disciplin", "procrastin",
    "dopamin", "estoic", "mental", "ansied", "productiv", "enfoq", "atenci",
    "volunt", "adicc", "celular", "pantall", "miedo", "autoestim", "desarroll",
    "perez", "rutin", "éxito", "exito", "mente", "estrés", "estres", "silencio",
    "soledad", "fracas", "constanc", "cambio", "pensamiento", "emoci",
    "psycholog", "procrastinat", "self improvement", "focus", "mindset", "overthink",
)

_CONTEXT_MODIFIERS = [
    ("psicología hábitos neurociencia", "cómo funciona tu cerebro explicación"),
    ("neurociencia dopamina enfoque mental", "desarrollo personal mentalidad estoica"),
    ("psicología de la mente hábitos reales", "por qué falla tu cerebro ciencia"),
    ("autodisciplina vencer procrastinación", "neurobiología motivación diaria"),
    ("ciencia del comportamiento humano", "control mental hábitos diarios"),
]

_MEGA_NICHE_QUERIES_ES = [
    "como vencer la procrastinacion",
    "psicologia procrastinacion disciplina",
    "psicologia habitos mente cerebro",
    "sobrepensar ruido mental psicologia",
    "soledad infancia psicologia",
    "dopamina cerebro adiccion celular",
    "estoicismo disciplina mentalidad",
    "psicologia humana comportamiento",
    "como cambiar tu vida habitos",
    "disciplina mental brian tracy adria sola",
]

_MEGA_NICHE_QUERIES_GLOBAL = [
    "how to never procrastinate psychology",
    "neuroscientist focus discipline habits",
    "dopamine discipline brain science",
    "overthinking psychology self improvement",
]

_HIGH_VIEW_ES_QUERIES = [
    "psicologia disciplina habitos",
    "como vencer la procrastinacion",
    "neurociencia cerebro dopamina",
    "habitos atomicos desarrollo personal",
    "estoicismo fortaleza mental",
    "sobrepensar ansiedad psicologia",
]


def _make_yt_sp(
    sort_view: bool = True,
    upload_date: int | None = None,
    duration: int | None = None,
    sort_mode: str = "",
) -> str:
    """Build YouTube protobuf `sp` search filter (upload_date: 2=today,3=week,4=month,5=year; duration: 1=<4m,2=>20m,3=4-20m)."""
    inner = bytearray()
    if upload_date:
        inner.extend([0x08, upload_date])
    inner.extend([0x10, 0x01])  # type = video
    if duration:
        inner.extend([0x18, duration])
    sort_byte = {
        "relevance": 0x00,
        "relevancia": 0x00,
        "date": 0x02,
        "upload_date": 0x02,
        "recientes": 0x02,
        "views": 0x03,
        "viewcount": 0x03,
        "vph": 0x03,
    }.get(str(sort_mode or "").strip().lower(), 0x03 if sort_view else 0x00)
    outer = bytearray([0x08, sort_byte, 0x12, len(inner), *inner])
    return base64.urlsafe_b64encode(bytes(outer)).decode("ascii")


def rj(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return d if d is not None else {}


def env_local():
    valores = {}
    try:
        with open(os.path.join(D, ".env"), encoding="utf-8-sig") as f:
            for linea in f:
                linea = linea.strip()
                if linea and not linea.startswith("#") and "=" in linea:
                    clave, valor = linea.split("=", 1)
                    valores[clave.strip()] = valor.strip().strip("\"'")
    except OSError:
        pass
    return valores


def es(t, description: str = "") -> bool:
    """Return True if title/description looks like Spanish (rejecting English & Portuguese)."""
    txt = f"{t or ''} {description[:220] if description else ''}".strip()
    low = txt.lower()
    if not low or _PT_PHRASE_RE.search(low):
        return False

    w = re.findall(r"[^\W\d_]+", low)
    if not w:
        return False

    pt_tokens = {
        "você", "vocês", "voce", "voces", "seu", "sua", "seus", "suas",
        "não", "nao", "pra", "muito", "muita", "muitos", "muitas",
        "cérebro", "hábito", "prosperidade", "fazer", "coisas", "pessoas",
        "isso", "então", "entao", "tudo", "pela", "pelo", "das", "dos",
    }
    if any(x in pt_tokens for x in w):
        return False

    es_tokens = {
        "el", "la", "los", "las", "de", "que", "en", "un", "una", "por", "para",
        "con", "como", "cómo", "qué", "y", "se", "tu", "tus", "no", "es", "del",
        "al", "lo", "su", "sus", "sin", "sobre", "entre", "más", "mas", "pero",
        "cuando", "porque", "porqué", "hábitos", "disciplina", "cerebro", "dopamina",
        "estoicismo", "mente", "psicología", "neurociencia",
    }
    en_tokens = {
        "the", "and", "of", "to", "in", "is", "are", "how", "why", "what",
        "you", "your", "for", "with", "this", "that", "from", "will", "habits",
        "brain", "psychology", "self", "improvement",
    }
    s = sum(x in es_tokens for x in w)
    e = sum(x in en_tokens for x in w)
    if e >= 2 and e >= s:
        return False
    if s > e:
        return True
    if e == 0 and (any(ch in low for ch in "áéíóúüñ¿¡") or any(stem in low for stem in _NICHE_POSITIVE_STEMS)):
        return True
    return False


def _iso_duration_to_sec(iso: str) -> int:
    m = _ISO_DUR_RE.match(str(iso or "").strip())
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def _fmt_duration(seconds: int) -> str:
    sec = max(0, int(seconds or 0))
    if not sec:
        return ""
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _fmt_millions_short(views: int) -> str:
    v = int(views or 0)
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f}M"
    return f"{v:,}".replace(",", ".")


def detalle_error_api(response):
    try:
        error = response.json().get("error", {})
        message = str(error.get("message", "")).strip()
        reasons = error.get("errors", [])
        reason = str(reasons[0].get("reason", "")).strip() if reasons else ""
        extra = f" {reason}" if reason else ""
        if message:
            return f"HTTP {response.status_code}{extra}: {message[:220]}"
    except (ValueError, AttributeError, TypeError, IndexError):
        pass
    return f"HTTP {response.status_code}. Revisá permisos y cuota de YouTube Data API v3."


def _get_connected_channel_profile(force_refresh: bool = False) -> dict:
    try:
        import youtube_oauth
        st = youtube_oauth.get_oauth_status()
        if st.get("connected"):
            return youtube_oauth.get_channel_niche_profile(force_refresh=force_refresh)
    except Exception:
        pass
    return {}


def _get_oauth_headers() -> dict:
    try:
        import youtube_oauth
        st = youtube_oauth.get_oauth_status()
        if st.get("connected"):
            tok = youtube_oauth.get_valid_access_token()
            if tok:
                return {"Authorization": f"Bearer {tok}"}
    except Exception:
        pass
    return {}


import unicodedata


def _fold_text(txt: str) -> str:
    s = unicodedata.normalize("NFD", str(txt or "").lower())
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


_Q_STOPWORDS = {
    "como", "para", "sobre", "entre", "desde", "hasta", "porque", "cuando", "donde",
    "todo", "toda", "todos", "todas", "unos", "unas", "este", "esta", "estos", "estas",
    "with", "from", "that", "this", "what", "when", "your", "into", "about", "how",
}

_Q_SOFT_INTENT = {
    "aprender", "entender", "mejorar", "hacer", "tener", "saber", "usar", "ver",
    "conseguir", "lograr", "evitar", "vencer", "superar", "empezar", "comenzar",
    "explicacion", "guia", "curso", "tutorial", "mejores", "completo",
    "learn", "build", "make", "improve", "understand", "guide", "course", "best",
}


def _extract_query_terms(query: str) -> tuple[str, list[str]]:
    folded = re.sub(r"\s+", " ", _fold_text(query)).strip()
    raw_words = [w for w in re.findall(r"[a-z0-9ñ]+", folded) if len(w) >= 3]
    meaningful = [w for w in raw_words if w not in _Q_STOPWORDS]
    core_nouns = [w for w in meaningful if w not in _Q_SOFT_INTENT]
    return folded, (core_nouns or meaningful or raw_words)


def _query_match_metrics(txt: str, q_folded: str, q_terms: list[str]) -> tuple[int, int]:
    if not q_terms and not q_folded:
        return 0, 0
    tf = _fold_text(txt)
    exact = 1 if (q_folded and len(q_folded) >= 4 and q_folded in tf) else 0
    words = set(re.findall(r"[a-z0-9ñ]+", tf))
    hits = 0
    for qt in q_terms:
        if qt in words or qt in tf:
            hits += 1
        elif len(qt) >= 5 and any(w.startswith(qt[:5]) for w in words):
            hits += 1
    return exact, hits


def _parse_deep_filters(
    clean_query: str,
    search_mode: str = "auto",
    sort_by: str = "relevance",
    duration_filter: str = "any",
    period_days: int = 0,
    lang_filter: str = "es",
) -> dict:
    sm_raw = str(search_mode or "auto").strip().lower()
    if sm_raw not in ("auto", "youtube", "niche"):
        sm_raw = "auto"
    effective_mode = ("youtube" if clean_query else "niche") if sm_raw == "auto" else sm_raw

    sb_raw = str(sort_by or ("relevance" if effective_mode == "youtube" else "vph")).strip().lower()
    if sb_raw not in ("relevance", "views", "vph", "date"):
        sb_raw = "relevance" if effective_mode == "youtube" else "vph"

    df_raw = str(duration_filter or "any").strip().lower()
    if df_raw not in ("any", "short", "medium", "ideal", "long"):
        df_raw = "any"
    dur_bounds = {
        "any": (65, 0),
        "short": (1, 240),
        "medium": (240, 1200),
        "ideal": (480, 1500),
        "long": (1200, 0),
    }[df_raw]

    try:
        pd = max(0, int(period_days or 0))
    except (TypeError, ValueError):
        pd = 0

    lf_raw = str(lang_filter or "es").strip().lower()
    if lf_raw not in ("es", "all", "en"):
        lf_raw = "es"
    if lf_raw == "es" and clean_query and re.search(r"[a-zA-Z]{3,}", clean_query):
        # Allow bilingual search automatically if query clearly looks English
        if not es(clean_query) and any(w in _fold_text(clean_query).split() for w in ("how", "why", "the", "best", "guide", "tutorial", "course", "focus", "podcast", "mindset", "science")):
            lf_raw = "all"

    return {
        "search_mode_req": sm_raw,
        "effective_mode": effective_mode,
        "sort_by": sb_raw,
        "duration_filter": df_raw,
        "min_dur": dur_bounds[0],
        "max_dur": dur_bounds[1],
        "period_days": pd,
        "lang_filter": lf_raw,
        "allow_english": lf_raw in ("all", "en"),
    }


def _normalize_title_tokens(txt: str) -> set[str]:
    return {w for w in re.findall(r"\w+", _fold_text(txt)) if len(w) >= 4}


def _load_seen_pool() -> dict:
    data = rj(SEEN_POOL_PATH, {})
    if not isinstance(data, dict):
        data = {}
    q_seen_raw = data.get("query_seen") if isinstance(data.get("query_seen"), dict) else {}
    q_seen = {
        str(k): [str(x).strip() for x in (v or []) if str(x).strip()][-300:]
        for k, v in list(q_seen_raw.items())[-30:]
        if isinstance(v, list)
    }
    return {
        "seen_ids": [str(x).strip() for x in (data.get("seen_ids") or []) if str(x).strip()][-400:],
        "query_seen": q_seen,
        "batch_step": max(0, int(data.get("batch_step") or 0)),
        "query_steps": dict(data.get("query_steps") or {}),
        "page_tokens": dict(data.get("page_tokens") or {}),
    }


def _save_seen_pool(pool: dict) -> None:
    q_seen_raw = pool.get("query_seen") if isinstance(pool.get("query_seen"), dict) else {}
    q_seen = {
        str(k): [str(x).strip() for x in (v or []) if str(x).strip()][-300:]
        for k, v in list(q_seen_raw.items())[-30:]
        if isinstance(v, list)
    }
    clean = {
        "seen_ids": [str(x).strip() for x in (pool.get("seen_ids") or []) if str(x).strip()][-400:],
        "query_seen": q_seen,
        "batch_step": max(0, int(pool.get("batch_step") or 0)),
        "query_steps": dict(list((pool.get("query_steps") or {}).items())[-40:]),
        "page_tokens": dict(list((pool.get("page_tokens") or {}).items())[-80:]),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    os.makedirs(os.path.dirname(SEEN_POOL_PATH), exist_ok=True)
    media_tools.atomic_write_json(SEEN_POOL_PATH, clean, indent=2)


def _passes_domain_and_format_guards(
    title: str,
    description: str,
    channel_title: str,
    category_id: str,
    dur_sec: int,
    audio_lang: str,
    exclude_terms: set[str],
    own_channel_id: str = "",
    channel_id: str = "",
    allow_english: bool = False,
) -> bool:
    if own_channel_id and channel_id and channel_id == own_channel_id:
        return False
    if str(category_id or "") in _EXCLUDED_CATEGORIES:
        return False
    lang_low = str(audio_lang or "").strip().lower()
    if allow_english:
        if lang_low and not (lang_low.startswith("es") or lang_low.startswith("en")):
            return False
        if not es(title, description) and not lang_low.startswith("en"):
            # Reject Portuguese/other non-EN/non-ES scripts when metadata language missing
            if _PT_PHRASE_RE.search(f"{title} {description[:200]}".lower()):
                return False
    else:
        if lang_low and not lang_low.startswith("es"):
            return False
        if not es(title, description):
            return False
    if dur_sec > 0 and dur_sec < 180:
        return False
    blob = f" {title} {description[:300]} {channel_title} ".lower()
    if any(term in blob for term in exclude_terms):
        return False
    return True


def _build_contextual_queries(
    clean_query: str,
    channel_profile: dict,
    base_queries: list[str],
    step: int,
) -> list[str]:
    """Expand short user searches into deep Reinicia-scoped Spanish queries or rotate niche slices."""
    dna = channel_profile.get("niche_dna") or {}
    angles = [str(a).strip() for a in (dna.get("search_angles") or []) if str(a).strip()]
    if not angles:
        angles = [str(q).strip() for q in (channel_profile.get("suggested_queries") or []) if str(q).strip()]
    pool = list(dict.fromkeys([*angles, *base_queries]))

    if not clean_query:
        if not pool:
            return ["psicología de la procrastinación neurociencia", "cómo construir disciplina hábitos cerebro"]
        n = len(pool)
        start = (step * 3) % n
        return [pool[(start + i) % n] for i in range(min(3, n))]

    words = clean_query.split()
    mod_a, mod_b = _CONTEXT_MODIFIERS[step % len(_CONTEXT_MODIFIERS)]
    if len(words) <= 2:
        if step % 2 == 0:
            return [
                f"{clean_query} {mod_a}",
                f"cómo construir {clean_query} psicología cerebro",
                f"{clean_query} {mod_b}",
            ]
        return [
            f"psicología de la {clean_query} neurociencia",
            f"{clean_query} {mod_b}",
            f"por qué no tengo {clean_query} cerebro dopamina",
        ]

    if step == 0:
        return [
            clean_query,
            f"{clean_query} psicología neurociencia",
            f"{clean_query} hábitos mentalidad",
        ]
    return [
        f"{clean_query} {mod_a}",
        f"{clean_query} {mod_b}",
        clean_query,
    ]


def _search_window_profile(base_dias: int, step: int) -> tuple[int, str, str]:
    cycle = step % 5
    if cycle == 0:
        return max(base_dias, 180), "viewCount", "medium"
    if cycle == 1:
        return max(base_dias, 365), "viewCount", "medium"
    if cycle == 2:
        return max(base_dias, 180), "relevance", "medium"
    if cycle == 3:
        return max(base_dias, 365), "viewCount", "any"
    return max(base_dias, 365), "relevance", "any"


def _yt_web_search_ids(query: str, sp: str = "", accept_lang: str = "es-419,es;q=0.9") -> list[tuple[str, str]]:
    """Extract real search result IDs from YouTube HTML `ytInitialData` without using search.list quota."""
    try:
        params = {"search_query": query}
        if sp:
            params["sp"] = sp
        resp = requests.get(
            "https://www.youtube.com/results",
            params=params,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
                "Accept-Language": accept_lang,
            },
            timeout=7,
        )
        if not resp.ok:
            return []
        m = re.search(r"var ytInitialData = (\{.*?\});</script>", resp.text)
        if not m:
            return []
        data = json.loads(m.group(1))
        secs = (
            data.get("contents", {})
            .get("twoColumnSearchResultsRenderer", {})
            .get("primaryContents", {})
            .get("sectionListRenderer", {})
            .get("contents", [])
        )
        out: list[tuple[str, str]] = []
        seen_local: set[str] = set()

        def _walk_vr(node) -> None:
            if isinstance(node, dict):
                vr = node.get("videoRenderer")
                if isinstance(vr, dict):
                    vid = str(vr.get("videoId") or "").strip()
                    if vid and vid not in seen_local:
                        seen_local.add(vid)
                        out.append((vid, query))
                    return
                for v in node.values():
                    if isinstance(v, (dict, list)):
                        _walk_vr(v)
            elif isinstance(node, list):
                for it in node:
                    if isinstance(it, (dict, list)):
                        _walk_vr(it)

        _walk_vr(secs)
        return out
    except Exception:
        return []


def _hydrate_video_ids(
    id_query_pairs: list[tuple[str, str]],
    yt_key: str,
    oauth_headers: dict,
    vistas_ids: dict,
    errores: list[str],
    exclude_terms: set[str],
    seen_ids: set[str],
    own_channel_id: str,
    max_dias: int,
    min_views: int = 0,
    allow_english: bool = False,
    fuente_label: str = "YouTube",
) -> bool:
    """Batch-hydrate video IDs using `youtube/v3/videos` (only 1 quota unit per 50 videos)."""
    if not oauth_headers and not yt_key:
        return False
    now = datetime.now(timezone.utc)
    q_map: dict[str, str] = {}
    unique_ids: list[str] = []
    for vid, q in id_query_pairs:
        if vid and vid not in seen_ids and vid not in vistas_ids and vid not in q_map:
            q_map[vid] = q
            unique_ids.append(vid)
    if not unique_ids:
        return True

    ok_any = False
    for i in range(0, len(unique_ids), 50):
        batch = unique_ids[i : i + 50]
        v_params: dict[str, str] = {"part": "statistics,snippet,contentDetails", "id": ",".join(batch)}
        headers_to_use = oauth_headers
        if not headers_to_use and yt_key:
            v_params["key"] = yt_key
        try:
            r2 = requests.get("https://www.googleapis.com/youtube/v3/videos", params=v_params, headers=headers_to_use, timeout=15)
            if r2.status_code == 401 and yt_key and headers_to_use:
                v_params["key"] = yt_key
                r2 = requests.get("https://www.googleapis.com/youtube/v3/videos", params=v_params, timeout=15)
            if r2.status_code != 200:
                errores.append(f"YouTube Videos API: {detalle_error_api(r2)}")
                continue
            ok_any = True
            for v in r2.json().get("items", []):
                vid = v.get("id", "")
                if not vid or vid in seen_ids or vid in vistas_ids:
                    continue
                sn = v.get("snippet", {})
                st = v.get("statistics", {})
                cd = v.get("contentDetails", {})
                views = int(st.get("viewCount", 0) or 0)
                if min_views > 0 and views < min_views:
                    continue
                pub_dt = datetime.fromisoformat(sn.get("publishedAt", "").replace("Z", "+00:00"))
                horas = max(1.0, (now - pub_dt).total_seconds() / 3600.0)
                dias = horas / 24.0
                if dias > max_dias:
                    continue
                title = str(sn.get("title") or "").strip()
                desc = str(sn.get("description") or "").strip()
                ch_title = str(sn.get("channelTitle") or "").strip()
                ch_id = str(sn.get("channelId") or "").strip()
                dur_sec = _iso_duration_to_sec(cd.get("duration", ""))
                audio_lang = str(sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "")
                if not _passes_domain_and_format_guards(
                    title=title,
                    description=desc,
                    channel_title=ch_title,
                    category_id=str(sn.get("categoryId") or ""),
                    dur_sec=dur_sec,
                    audio_lang=audio_lang,
                    exclude_terms=exclude_terms,
                    own_channel_id=own_channel_id,
                    channel_id=ch_id,
                    allow_english=allow_english,
                ):
                    continue
                likes = int(st.get("likeCount", 0) or 0)
                vph = round(views / horas, 2)
                thumbs = sn.get("thumbnails") or {}
                thumb_url = (
                    (thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url")
                    or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
                )
                is_en = bool(audio_lang.lower().startswith("en") or (allow_english and not es(title, desc)))
                vistas_ids[vid] = {
                    "video_id": vid,
                    "title": title,
                    "description": desc[:240],
                    "canal": ch_title,
                    "channel": ch_title,
                    "views": views,
                    "likes": likes,
                    "dias": round(dias, 1),
                    "views_por_hora": vph,
                    "duration_sec": dur_sec,
                    "duration_str": _fmt_duration(dur_sec),
                    "thumbnail": thumb_url,
                    "keyword": q_map.get(vid, ""),
                    "lang": "en" if is_en else "es",
                    "fuente": fuente_label,
                }
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            errores.append(f"Error hidratando videos ({type(exc).__name__}).")
    return ok_any


def _youtube_api_search(
    queries: list[str],
    yt_key: str,
    max_dias: int,
    oauth_headers: dict,
    vistas_ids: dict,
    errores: list[str],
    exclude_terms: set[str],
    seen_ids: set[str],
    own_channel_id: str = "",
    per_query_max: int = 15,
    order: str = "viewCount",
    video_duration: str = "medium",
    page_tokens: dict | None = None,
    use_page_token: bool = False,
    min_views: int = MIN_VIEWS_FLOOR,
) -> bool:
    """Search YouTube Data API v3, falling back cleanly to zero-quota web discovery + videos.list on 429/403."""
    global _SEARCH_API_BLOCKED_UNTIL
    now = datetime.now(timezone.utc)
    publicado_desde = (now - timedelta(days=max_dias)).isoformat(timespec="seconds").replace("+00:00", "Z")
    pairs: list[tuple[str, str]] = []
    need_web_fallback = time.time() < _SEARCH_API_BLOCKED_UNTIL

    if not need_web_fallback:
        def _fetch_api_one(q):
            tok_key = f"{q.lower()}|{max_dias}|{order}|{video_duration}"
            params = {
                "part": "snippet",
                "q": q,
                "type": "video",
                "relevanceLanguage": "es",
                "publishedAfter": publicado_desde,
                "maxResults": max(5, min(25, per_query_max)),
                "order": order,
            }
            if video_duration in ("medium", "long", "short"):
                params["videoDuration"] = video_duration
            if use_page_token and page_tokens and page_tokens.get(tok_key):
                params["pageToken"] = page_tokens[tok_key]
            if not oauth_headers and yt_key:
                params["key"] = yt_key
            r = requests.get("https://www.googleapis.com/youtube/v3/search", params=params, headers=oauth_headers, timeout=8)
            return q, tok_key, r

        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, max(1, len(queries)))) as ex:
            futs = [ex.submit(_fetch_api_one, q) for q in queries]
            for fut in concurrent.futures.as_completed(futs):
                try:
                    q, tok_key, r = fut.result()
                except requests.RequestException:
                    need_web_fallback = True
                    continue
                if r.status_code in (403, 429):
                    _SEARCH_API_BLOCKED_UNTIL = time.time() + 1800
                    need_web_fallback = True
                    continue
                if r.status_code != 200:
                    errores.append(f"YouTube Search API: {detalle_error_api(r)}")
                    need_web_fallback = True
                    continue
                search_json = r.json()
                if page_tokens is not None:
                    nxt = str(search_json.get("nextPageToken") or "").strip()
                    if nxt:
                        page_tokens[tok_key] = nxt
                    elif tok_key in page_tokens:
                        page_tokens.pop(tok_key, None)
                for it in search_json.get("items", []):
                    vid = (it.get("id") or {}).get("videoId")
                    if vid:
                        pairs.append((vid, q))

    if need_web_fallback:
        upload_code = 4 if max_dias <= 31 else 5
        dur_code = 3 if video_duration == "medium" else (2 if video_duration == "long" else None)
        sp_main = _make_yt_sp(sort_view=(order == "viewCount"), upload_date=upload_code, duration=dur_code)
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, max(1, len(queries)))) as ex:
            for res_pairs in ex.map(lambda q: _yt_web_search_ids(q, sp=sp_main), queries):
                pairs.extend(res_pairs)
        if len(pairs) < 25 and use_page_token:
            sp_alt = _make_yt_sp(sort_view=not (order == "viewCount"), upload_date=5, duration=dur_code)
            with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, max(1, len(queries)))) as ex:
                for res_pairs in ex.map(lambda q: _yt_web_search_ids(q, sp=sp_alt), queries[:3]):
                    pairs.extend(res_pairs)

    fuente = "YouTube Web + Videos API" if need_web_fallback else ("YouTube Data API v3 (OAuth)" if oauth_headers else "YouTube Data API v3")
    return _hydrate_video_ids(
        pairs, yt_key=yt_key, oauth_headers=oauth_headers, vistas_ids=vistas_ids,
        errores=errores, exclude_terms=exclude_terms, seen_ids=seen_ids,
        own_channel_id=own_channel_id, max_dias=max_dias, min_views=min_views, allow_english=False,
        fuente_label=fuente,
    )


def _deterministic_niche_filter(items: list[dict], custom_query: str = "") -> list[dict]:
    """Fallback filter when Gemini is unavailable: enforce positive niche/query alignment."""
    q_tokens = _normalize_title_tokens(custom_query) if custom_query else set()
    kept = []
    for raw in items:
        v = dict(raw)
        blob = f"{v.get('title', '')} {v.get('description', '')}".lower()
        niche_hits = sum(1 for st in _NICHE_POSITIVE_STEMS if st in blob)
        if niche_hits == 0:
            continue
        if q_tokens and not any(tok in blob for tok in q_tokens) and niche_hits < 2:
            continue
        v["niche_fit"] = min(10, 6 + niche_hits)
        v["fit_reason"] = "Afinidad temática con psicología, hábitos y desarrollo personal."
        kept.append(v)
    return kept


def _semantic_filter_items(
    items: list[dict],
    channel_profile: dict,
    env: dict,
    custom_query: str = "",
    allow_english: bool = False,
) -> list[dict]:
    """Use fast Gemini Flash-Lite JSON classification to drop TV/politics/sermons/off-niche videos."""
    if not items:
        return []
    # Asegura que los candidatos >= 500K (Amarillos) y > 1M (Rojos) nunca queden recortados fuera de la ventana
    prioritized = sorted(
        items,
        key=lambda x: (1 if int(x.get("views") or 0) >= YELLOW_MIN_VIEWS else 0, int(x.get("views") or 0)),
        reverse=True,
    )
    candidates = prioritized[:45]
    dna = channel_profile.get("niche_dna") or {}
    niche_summary = str(dna.get("niche_summary") or "").strip() or (
        "Psicología práctica, neurociencia de los hábitos, disciplina, superación de la procrastinación, "
        "control de la dopamina, salud mental, foco y filosofía estoica para jóvenes."
    )
    # Fast deterministic path for interactive Spanish queries when enough clear matches already pass
    if custom_query and not allow_english:
        det_fast = _deterministic_niche_filter(candidates, custom_query=custom_query)
        if len(det_fast) >= 8:
            return det_fast

    gk = env.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY", "")
    if not gk:
        return _deterministic_niche_filter(candidates, custom_query=custom_query)

    compact = [
        {
            "video_id": v.get("video_id", ""),
            "title": str(v.get("title") or "")[:120],
            "channel": str(v.get("canal") or v.get("channel") or "")[:50],
            "desc": str(v.get("description") or "")[:160],
            "lang": v.get("lang", "es"),
            "dur": v.get("duration_str", ""),
            "views": int(v.get("views") or 0),
        }
        for v in candidates
    ]
    if allow_english:
        lang_rule = "Se permiten videos en español O inglés SOLO si son directamente del nicho (neurociencia, psicología, disciplina, procrastinación, hábitos, dopamina, mentalidad). Rechazar portugués u otros idiomas."
        query_rule = "Para el radar viral millonario: mantener SOLO videos profundos y enfocados directamente en psicología, neurociencia, hábitos, disciplina, procrastinación, foco o mentalidad."
    else:
        lang_rule = "Mantener SOLO español (rechazar inglés, portugués y otros)."
        query_rule = (
            f'El usuario buscó específicamente: "{custom_query}". Mantener SOLO videos que traten ese tema '
            "DENTRO del nicho del canal (psicología/neurociencia/hábitos/desarrollo personal)."
            if custom_query
            else "Mantener SOLO videos de alto valor del mismo nicho que el canal para inspirar o recrear videos."
        )

    prompt = (
        "Sos el curador editorial estricto del canal de YouTube Reinicia.\n"
        f"ADN DEL NICHO:\n{niche_summary}\n\n"
        f"IDIOMA:\n{lang_rule}\n"
        f"REGLA DE BÚSQUEDA:\n{query_rule}\n\n"
        "RECHAZAR SIEMPRE (keep=false, fit<=3): realities o TV (MasterChef, Telefe, Gran Hermano), cocina/recetas/salud física de dieta o grasa visceral, "
        "finanzas/inversiones/cripto, política/noticias, sermones/religión, animales/naturaleza, literatura/Netflix, canciones/música, vlogs personales/entretenimiento (ej. Ibai), dibujos animados, deportes o videojuegos.\n"
        "Evaluá estos candidatos y devolvé SOLO JSON válido con el formato:\n"
        '{"results":[{"video_id":"...","keep":true,"fit":9,"reason":"máx 10 palabras"}]}\n\n'
        f"CANDIDATOS:\n{json.dumps(compact, ensure_ascii=False)}"
    )
    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=gk, http_options=types.HttpOptions(timeout=7_500))
        resp = None
        for model_name in ("gemini-flash-lite-latest", "gemini-3.1-flash-lite"):
            try:
                resp = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.1),
                )
                if getattr(resp, "text", None):
                    break
            except Exception:
                resp = None
        if not resp or not getattr(resp, "text", None):
            return _deterministic_niche_filter(candidates, custom_query=custom_query)
        parsed = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip()))
        rows = parsed.get("results") if isinstance(parsed, dict) else parsed
        if not isinstance(rows, list):
            return _deterministic_niche_filter(candidates, custom_query=custom_query)

        min_fit = 7 if allow_english else 6
        verdicts = {str(r.get("video_id") or "").strip(): r for r in rows if isinstance(r, dict)}
        kept: list[dict] = []
        for raw in candidates:
            vid = str(raw.get("video_id") or "").strip()
            v = dict(raw)
            verdict = verdicts.get(vid)
            if verdict:
                fit = int(verdict.get("fit") or 0)
                if not bool(verdict.get("keep")) or fit < min_fit:
                    continue
                v["niche_fit"] = min(10, max(1, fit))
                v["fit_reason"] = str(verdict.get("reason") or "")[:90]
                kept.append(v)
            elif not allow_english and _deterministic_niche_filter([v], custom_query=custom_query):
                v["niche_fit"] = 6
                v["fit_reason"] = "Coincidencia directa con el nicho."
                kept.append(v)
        return kept
    except Exception:
        return _deterministic_niche_filter(candidates, custom_query=custom_query)


def _collect_mega_viral_niche(
    clean_query: str,
    channel_profile: dict,
    env: dict,
    yt_key: str,
    oauth_headers: dict,
    exclude_terms: set[str],
    seen_ids: set[str],
    own_channel_id: str,
    step: int = 0,
) -> list[dict]:
    """Parallel search for Reinicia-niche videos uploaded < 90 days ago with >= 1,000,000 views."""
    now_ts = time.time()
    cached = rj(MEGA_VIRAL_CACHE_PATH, {})
    cache_key = clean_query.lower() if clean_query else "__default__"

    pool_verified: list[dict] = []
    if (
        isinstance(cached, dict)
        and (now_ts - float(cached.get("ts") or 0)) < 900.0
        and isinstance(cached.get("buckets"), dict)
        and isinstance(cached["buckets"].get(cache_key), list)
    ):
        pool_verified = [dict(x) for x in cached["buckets"][cache_key]]
    else:
        buckets_existing = dict(cached.get("buckets") or {}) if isinstance(cached, dict) else {}
        default_fresh = (
            isinstance(cached, dict)
            and (now_ts - float(cached.get("ts") or 0)) < 1800.0
            and isinstance(buckets_existing.get("__default__"), list)
            and bool(buckets_existing.get("__default__"))
        )
        if clean_query and default_fresh:
            q_es = [f"{clean_query} psicologia", clean_query]
            q_global = [f"{clean_query} psychology"]
        else:
            q_es = list(_MEGA_NICHE_QUERIES_ES)
            q_global = list(_MEGA_NICHE_QUERIES_GLOBAL)
            if clean_query:
                q_es = [f"{clean_query} psicologia", f"{clean_query} habitos", clean_query, *q_es[:3]]
                q_global = [f"{clean_query} psychology", *q_global[:2]]

        sp_year_all = _make_yt_sp(sort_view=True, upload_date=5, duration=None)
        sp_year_med = _make_yt_sp(sort_view=True, upload_date=5, duration=3)

        es_tasks = [(q, sp) for q in q_es for sp in (sp_year_all, sp_year_med)]
        gl_tasks = [(q, sp) for q in q_global for sp in (sp_year_all, sp_year_med)]

        es_pairs: list[tuple[str, str]] = []
        global_pairs: list[tuple[str, str]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            es_futs = [ex.submit(_yt_web_search_ids, q, sp, "es-419,es;q=0.9") for q, sp in es_tasks]
            gl_futs = [ex.submit(_yt_web_search_ids, q, sp, "en-US,en;q=0.9") for q, sp in gl_tasks]
            for fut in es_futs:
                es_pairs.extend(fut.result())
            for fut in gl_futs:
                global_pairs.extend(fut.result())

        raw_map: dict[str, dict] = {}
        err_tmp: list[str] = []
        _hydrate_video_ids(
            es_pairs, yt_key=yt_key, oauth_headers=oauth_headers, vistas_ids=raw_map,
            errores=err_tmp, exclude_terms=exclude_terms, seen_ids=set(),
            own_channel_id=own_channel_id, max_dias=89, min_views=1_000_000,
            allow_english=False, fuente_label="Radar Millonario (< 3 meses)",
        )
        _hydrate_video_ids(
            global_pairs, yt_key=yt_key, oauth_headers=oauth_headers, vistas_ids=raw_map,
            errores=err_tmp, exclude_terms=exclude_terms, seen_ids=set(),
            own_channel_id=own_channel_id, max_dias=89, min_views=1_000_000,
            allow_english=True, fuente_label="Radar Millonario (< 3 meses)",
        )

        # Keep strictly < 90 days & >= 1,000,000 views
        filtered_raw = [
            v for v in raw_map.values()
            if float(v.get("dias") or 999) < 90.0 and int(v.get("views") or 0) >= 1_000_000
        ]
        if clean_query and default_fresh:
            q_folded, q_terms = _extract_query_terms(clean_query)
            pool_verified = _deterministic_niche_filter(filtered_raw, custom_query=clean_query)
            seen_m = {v.get("video_id") for v in pool_verified}
            for base_v in buckets_existing["__default__"]:
                if not isinstance(base_v, dict) or base_v.get("video_id") in seen_m:
                    continue
                ex_q, hits_q = _query_match_metrics(
                    f"{base_v.get('title', '')} {base_v.get('description', '')[:260]}", q_folded, q_terms
                )
                if ex_q >= 1 or hits_q >= 1:
                    pool_verified.append(dict(base_v))
                    seen_m.add(base_v.get("video_id"))
        else:
            pool_verified = _semantic_filter_items(
                filtered_raw, channel_profile=channel_profile, env=env,
                custom_query=clean_query, allow_english=True,
            )
        buckets = dict(cached.get("buckets") or {}) if isinstance(cached, dict) else {}
        buckets[cache_key] = pool_verified
        os.makedirs(os.path.dirname(MEGA_VIRAL_CACHE_PATH), exist_ok=True)
        media_tools.atomic_write_json(
            MEGA_VIRAL_CACHE_PATH, {"ts": now_ts, "buckets": dict(list(buckets.items())[-10:])}, indent=2
        )

    out: list[dict] = []
    seen_out: set[str] = set()
    q_folded, q_terms = _extract_query_terms(clean_query) if clean_query else ("", [])

    def _push_mega(items_src: list[dict], check_seen: bool) -> None:
        for raw in items_src:
            v = dict(raw)
            vid = str(v.get("video_id") or "").strip()
            if not vid or vid in seen_out:
                continue
            if check_seen and vid in seen_ids:
                continue
            views = int(v.get("views") or 0)
            dias = float(v.get("dias") or 999)
            if views < 1_000_000 or dias >= 90.0:
                continue
            ex_q, hits_q = _query_match_metrics(f"{v.get('title', '')} {v.get('description', '')[:260]}", q_folded, q_terms)
            if q_terms and ex_q == 0 and hits_q == 0:
                continue
            seen_out.add(vid)
            v["is_mega_viral"] = True
            lang_tag = " · 🌐 EN adaptable a ES" if v.get("lang") == "en" else ""
            vph_fmt = f"{round(float(v.get('views_por_hora') or 0)):,}".replace(",", ".")
            v["mega_viral_reason"] = f"🔥 {_fmt_millions_short(views)} vistas en solo {max(1, int(round(dias)))} días ({vph_fmt} VPH){lang_tag}"
            v["_q_match"] = ex_q * 2 + hits_q
            out.append(v)

    _push_mega(pool_verified, check_seen=True)
    out.sort(
        key=lambda x: (
            int(x.get("_q_match", 0)),
            float(x.get("views_por_hora", 0.0)),
            1 if float(x.get("dias", 999)) <= 35.0 else 0,
            1 if x.get("lang", "es") == "es" else 0,
            int(x.get("views", 0)),
        ),
        reverse=True,
    )
    # Si el usuario ya vio los Rojos del pool o pidió Otra Tanda, rotar el orden por `step` para no mostrar siempre los mismos 2 arriba
    if len(out) < 2 and pool_verified:
        all_reds: list[dict] = []
        seen_tmp = set(seen_out)
        _push_mega(pool_verified, check_seen=False)
        extras = [v for v in out if v.get("video_id") not in seen_tmp]
        unseen_head = [v for v in out if v.get("video_id") in seen_tmp]
        extras.sort(
            key=lambda x: (
                int(x.get("_q_match", 0)),
                float(x.get("views_por_hora", 0.0)),
                int(x.get("views", 0)),
            ),
            reverse=True,
        )
        if extras and step > 0:
            rot = (step * 2) % len(extras)
            extras = extras[rot:] + extras[:rot]
        all_reds.extend(unseen_head)
        all_reds.extend(extras)
        out = all_reds
    elif len(out) > 2 and step > 0:
        rot = (step * 2) % len(out)
        out = out[rot:] + out[:rot]

    for v in out:
        v.pop("_q_match", None)
    return out


def _rank_and_flag_recommended(
    items: list[dict],
    mega_items: list[dict],
    channel_profile: dict,
    min_views: int = MIN_VIEWS_FLOOR,
    custom_query: str = "",
    sort_by: str = "vph",
    duration_filter: str = "any",
    period_days: int = 0,
    lang_filter: str = "es",
    search_mode: str = "niche",
    limit: int = 48,
) -> tuple[list[dict], dict | None]:
    """Filter, sort, and rank candidates cleanly for both strict Reinicia Niche and deep YouTube Catalog mode."""
    import math

    is_yt_mode = str(search_mode or "niche") == "youtube"
    floor_val = 0 if is_yt_mode else MIN_VIEWS_FLOOR
    effective_min = max(floor_val, int(min_views or 0))
    dur_bounds = {
        "any": (65, 0),
        "short": (1, 240),
        "medium": (240, 1200),
        "ideal": (480, 1500),
        "long": (1200, 0),
    }.get(str(duration_filter or "any").lower(), (65, 0))
    min_dur_sec, max_dur_sec = dur_bounds
    max_period = max(0, int(period_days or 0))
    max_results = max(12, min(60, int(limit or 48)))
    sort_key_mode = str(sort_by or ("relevance" if is_yt_mode else "vph")).strip().lower()

    remembered: list[set[str]] = []
    try:
        import memoria_studio
        remembered = [_normalize_title_tokens(x) for x in memoria_studio.remembered_titles_and_topics(limit=150)]
    except Exception:
        pass

    ch_tokens: set[str] = set()
    dna = channel_profile.get("niche_dna") or {}
    for t in (channel_profile.get("top_tags") or []) + (dna.get("must_match_topics") or []):
        ch_tokens |= _normalize_title_tokens(t)
    q_folded, q_terms = _extract_query_terms(custom_query) if custom_query else ("", [])

    def _enrich_base(raw: dict, force_mega: bool = False, src_idx: int = 999) -> dict | None:
        v = dict(raw)
        vid = str(v.get("video_id") or "").strip()
        title = str(v.get("title") or "").strip()
        if not vid or not title:
            return None
        views = int(v.get("views") or 0)
        if views < effective_min:
            return None
        dur_sec = int(v.get("duration_sec") or 0)
        if min_dur_sec > 0 and dur_sec > 0 and dur_sec < min_dur_sec:
            return None
        if duration_filter != "any" and dur_sec <= 0:
            return None
        if max_dur_sec > 0 and dur_sec > max_dur_sec:
            return None
        dias = float(v.get("dias") or 999)
        if max_period > 0 and dias > (max_period + 2.0):
            return None
        if lang_filter == "en" and str(v.get("lang") or "") != "en":
            return None

        vph = float(v.get("views_por_hora") or 0.0)
        if not v.get("duration_str") and dur_sec > 0:
            v["duration_str"] = _fmt_duration(dur_sec)
        if not v.get("thumbnail"):
            v["thumbnail"] = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        if not v.get("url"):
            v["url"] = f"https://www.youtube.com/watch?v={vid}"

        t_tokens = _normalize_title_tokens(title)
        already_mem = any(len(t_tokens & mem_t) >= 4 for mem_t in remembered if mem_t)
        v["ya_en_memoria"] = already_mem

        exact_t, hits_t = _query_match_metrics(title, q_folded, q_terms) if q_terms else (0, 0)
        exact_q, hits_q = _query_match_metrics(
            f"{title} {v.get('description', '')[:240]} {v.get('canal', '')}", q_folded, q_terms
        ) if q_terms else (0, 0)
        q_rel = (exact_t * 5) + (exact_q * 2) + (hits_t * 3) + hits_q
        q_any = 1 if (not q_terms or q_rel > 0) else 0
        if is_yt_mode and q_terms and not q_any and len(q_terms) <= 2:
            # Allow multi-angle discovery tail only lightly; strong matches always rank first
            q_rel = 0

        v["_q_any"] = q_any
        v["_q_rel"] = q_rel
        v["_exact_t"] = exact_t
        v["_src_bonus"] = float(v.get("_catalog_rank", max(0.0, 200.0 - src_idx)))

        overlap_ch = len(t_tokens & ch_tokens)
        niche_fit = int(v.get("niche_fit") or 0)
        if is_yt_mode and niche_fit == 0:
            v.pop("niche_fit", None)
        dur_bonus = 1.35 if dur_sec >= 240 or dur_sec == 0 else 1.0
        fit_bonus = 0.75 + 0.06 * (niche_fit or 7)
        view_bonus = (views ** 0.5) * 2.2
        score = (vph * 1.4 + view_bonus) * dur_bonus * fit_bonus * (1.0 + 0.1 * overlap_ch + 0.3 * q_rel)
        if not is_yt_mode:
            if views >= YELLOW_MIN_VIEWS:
                score *= 1.45
            elif views >= 50000:
                score *= 1.25
            elif views >= 10000:
                score *= 1.12
        else:
            score = q_rel * 850.0 + v["_src_bonus"] * 1.8 + math.log10(max(10, views)) * 45.0 + min(180.0, vph * 0.15)
        if already_mem and not is_yt_mode:
            score *= 0.2
        v["_score"] = round(score, 2)

        is_mega = bool((force_mega or (views >= RED_MIN_VIEWS and dias < RED_MAX_DAYS)) and (not q_terms or q_any))
        v["is_mega_viral"] = is_mega
        if is_mega and not v.get("mega_viral_reason"):
            lang_tag = " · 🌐 EN adaptable a ES" if v.get("lang") == "en" else ""
            vph_fmt = f"{round(vph):,}".replace(",", ".")
            v["mega_viral_reason"] = f"🔥 {_fmt_millions_short(views)} vistas en solo {max(1, int(round(dias)))} días ({vph_fmt} VPH){lang_tag}"
        v["is_recommended"] = False
        v["recommend_reason"] = ""
        return v

    def _sort_key(x: dict):
        if sort_key_mode == "views":
            return (int(x.get("_q_any", 1)), int(x.get("_exact_t", 0)), int(x.get("views") or 0), int(x.get("_q_rel", 0)))
        if sort_key_mode == "date":
            return (int(x.get("_q_any", 1)), -float(x.get("dias") or 999999.0), int(x.get("views") or 0))
        if sort_key_mode == "relevance":
            views_n = max(10, int(x.get("views") or 10))
            vph_n = float(x.get("views_por_hora") or 0.0)
            rel_blend = (
                int(x.get("_q_rel", 0)) * 24.0
                + float(x.get("_src_bonus", 0.0)) * 0.65
                + math.log10(views_n) * 26.0
                + (14.0 if vph_n >= 40.0 else 0.0)
            )
            return (
                int(x.get("_q_any", 1)),
                1 if (not q_terms or int(x.get("_exact_t", 0)) > 0 or int(x.get("_q_rel", 0)) >= max(1, len(q_terms))) else 0,
                round(rel_blend, 2),
                views_n,
            )
        # default: "vph" / velocity-balanced
        return (
            int(x.get("_q_any", 1)) if q_terms else 1,
            float(x.get("_score", 0.0)),
            float(x.get("views_por_hora") or 0.0),
            int(x.get("views") or 0),
        )

    red_cards: list[dict] = []
    seen_all: set[str] = set()
    for idx, raw in enumerate(mega_items):
        ev = _enrich_base(raw, force_mega=True, src_idx=idx)
        if ev and ev["video_id"] not in seen_all and ev.get("_q_any"):
            seen_all.add(ev["video_id"])
            red_cards.append(ev)

    normal_cards: list[dict] = []
    for idx, raw in enumerate(items):
        ev = _enrich_base(raw, force_mega=False, src_idx=idx)
        if not ev or ev["video_id"] in seen_all:
            continue
        seen_all.add(ev["video_id"])
        if ev["is_mega_viral"] and not is_yt_mode:
            red_cards.append(ev)
        else:
            normal_cards.append(ev)

    if is_yt_mode:
        all_yt = [*red_cards, *normal_cards]
        all_yt.sort(key=_sort_key, reverse=True)
        yellow_marked = 0
        rec = None
        for v in all_yt:
            views = int(v.get("views") or 0)
            if not v.get("is_mega_viral") and views >= YELLOW_MIN_VIEWS and v.get("_q_any") and yellow_marked < 4:
                v["is_recommended"] = True
                views_fmt = f"{views:,}".replace(",", ".")
                vph_fmt = f"{round(float(v.get('views_por_hora') or 0)):,}".replace(",", ".")
                v["recommend_reason"] = f"+500K vistas ({views_fmt} · {vph_fmt} VPH)"
                if rec is None:
                    rec = v
                yellow_marked += 1
        combined = all_yt[:max_results]
        if rec is None and combined:
            rec = combined[0]
        for v in combined:
            for k in ("_score", "_q_any", "_q_rel", "_exact_t", "_src_bonus", "_catalog_rank"):
                v.pop(k, None)
        return combined, rec

    normal_cards.sort(
        key=lambda x: (
            (1 if int(x.get("views", 0)) >= YELLOW_MIN_VIEWS else 0) if sort_key_mode == "vph" else 0,
            *_sort_key(x),
        ),
        reverse=True,
    )

    yellow_cards: list[dict] = []
    rest_cards: list[dict] = []
    deferred_mem_yellow: list[dict] = []
    for v in normal_cards:
        views = int(v.get("views") or 0)
        eligible_y = views >= YELLOW_MIN_VIEWS and (not q_terms or bool(v.get("_q_any")))
        if eligible_y and not v.get("ya_en_memoria") and len(yellow_cards) < 3:
            v["is_recommended"] = True
            views_fmt = f"{views:,}".replace(",", ".")
            vph_fmt = f"{round(float(v.get('views_por_hora') or 0)):,}".replace(",", ".")
            fit_note = f" · Fit {v.get('niche_fit', 8)}/10" if v.get("niche_fit") else ""
            v["recommend_reason"] = f"+500K en tu nicho ({views_fmt} vistas · {vph_fmt} VPH{fit_note})"
            yellow_cards.append(v)
        elif eligible_y and len(yellow_cards) + len(deferred_mem_yellow) < 3:
            deferred_mem_yellow.append(v)
        else:
            rest_cards.append(v)
    if not yellow_cards and deferred_mem_yellow:
        for v in deferred_mem_yellow[:3]:
            v["is_recommended"] = True
            views = int(v.get("views") or 0)
            views_fmt = f"{views:,}".replace(",", ".")
            vph_fmt = f"{round(float(v.get('views_por_hora') or 0)):,}".replace(",", ".")
            fit_note = f" · Fit {v.get('niche_fit', 8)}/10" if v.get("niche_fit") else ""
            v["recommend_reason"] = f"+500K en tu nicho ({views_fmt} vistas · {vph_fmt} VPH{fit_note})"
            yellow_cards.append(v)

    rec = yellow_cards[0] if yellow_cards else None
    combined: list[dict] = []
    combined.extend(red_cards[:2])
    combined.extend(yellow_cards)
    combined.extend(rest_cards)
    combined = combined[:max_results]

    for v in combined:
        for k in ("_score", "_q_any", "_q_rel", "_exact_t", "_src_bonus", "_catalog_rank"):
            v.pop(k, None)
    return combined, rec


def _collect_filtered_candidates(
    queries: list[str],
    base_dias: int,
    step: int,
    yt_key: str,
    oauth_headers: dict,
    vidiq_key: str,
    vidiq_enabled: bool,
    channel_profile: dict,
    env: dict,
    exclude_terms: set[str],
    seen_ids: set[str],
    own_channel_id: str,
    page_tokens: dict,
    errores: list[str],
    usados: list[str],
    clean_query: str = "",
    background_mode: bool = False,
    min_views: int = MIN_VIEWS_FLOOR,
) -> tuple[list[dict], int, int]:
    """Gather unseen >=2K candidates + >=500K Spanish winners, expand if scarce, and filter with AI."""
    effective_min = max(MIN_VIEWS_FLOOR, int(min_views or 0))
    vistas_ids: dict[str, dict] = {}
    consultas_correctas = 0
    max_dias, order, dur_mode = _search_window_profile(base_dias, step)

    if vidiq_enabled and step == 0:
        try:
            live = vidiq_mcp.buscar_tendencias(vidiq_key, queries[:3], dias=max_dias, limite=20)
            for item in live.get("videos", []):
                vid = str(item.get("video_id") or "").strip()
                if not vid or vid in seen_ids or int(item.get("views") or 0) < effective_min:
                    continue
                if _passes_domain_and_format_guards(
                    title=str(item.get("title") or ""),
                    description=str(item.get("description") or ""),
                    channel_title=str(item.get("canal") or item.get("channel") or ""),
                    category_id="",
                    dur_sec=int(item.get("duration_sec") or 0),
                    audio_lang="",
                    exclude_terms=exclude_terms,
                    own_channel_id=own_channel_id,
                ):
                    vistas_ids[vid] = item
            if live.get("videos"):
                consultas_correctas += 1
                usados.append("vidIQ MCP")
        except Exception as exc:
            errores.append(f"vidIQ MCP: {str(exc).replace(vidiq_key, '[clave oculta]')[:260]}")

    if oauth_headers or yt_key:
        max_q = 2 if background_mode else min(3, len(queries))
        use_pt = step >= 5
        if _youtube_api_search(
            queries[:max_q], yt_key, max_dias, oauth_headers, vistas_ids, errores,
            exclude_terms=exclude_terms, seen_ids=seen_ids, own_channel_id=own_channel_id,
            per_query_max=20, order=order, video_duration=dur_mode,
            page_tokens=page_tokens, use_page_token=use_pt, min_views=effective_min,
        ):
            consultas_correctas += 1
            usados.append("YouTube Data API v3")

        # Dedicated Spanish >=500K niche sweep so Yellow highlight (>500K views) appears reliably (incluso en refresh automático)
        has_yellow_cand = any(int(v.get("views") or 0) >= YELLOW_MIN_VIEWS for v in vistas_ids.values())
        if not has_yellow_cand:
            sp_year_med = _make_yt_sp(sort_view=True, upload_date=5, duration=3)
            hi_queries = ([clean_query, f"{clean_query} psicologia"] if clean_query else []) + [
                _HIGH_VIEW_ES_QUERIES[(step * 2 + k) % len(_HIGH_VIEW_ES_QUERIES)] for k in range(3)
            ]
            hi_pairs: list[tuple[str, str]] = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                for res_pairs in ex.map(
                    lambda hq: _yt_web_search_ids(hq, sp=sp_year_med, accept_lang="es-419,es;q=0.9"),
                    hi_queries[: (2 if background_mode else 4)],
                ):
                    hi_pairs.extend(res_pairs)
            _hydrate_video_ids(
                hi_pairs, yt_key=yt_key, oauth_headers=oauth_headers, vistas_ids=vistas_ids,
                errores=errores, exclude_terms=exclude_terms, seen_ids=seen_ids,
                own_channel_id=own_channel_id, max_dias=365, min_views=YELLOW_MIN_VIEWS,
                allow_english=False, fuente_label="YouTube Web + Videos API",
            )
            # Si todavía no hay Amarillos nuevos (ej. muchos ya están en seen_ids), ampliar ventana a históricos evergreen del nicho
            if not any(int(v.get("views") or 0) >= YELLOW_MIN_VIEWS for v in vistas_ids.values()):
                sp_all_med = _make_yt_sp(sort_view=True, upload_date=None, duration=3)
                ever_pairs: list[tuple[str, str]] = []
                ever_pool = list(_HIGH_VIEW_ES_QUERIES) + list(_MEGA_NICHE_QUERIES_ES[:4])
                ever_q = [clean_query] if clean_query else [ever_pool[(step * 2 + k) % len(ever_pool)] for k in range(3)]
                with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                    for res_pairs in ex.map(
                        lambda eq: _yt_web_search_ids(eq, sp=sp_all_med, accept_lang="es-419,es;q=0.9"),
                        ever_q,
                    ):
                        ever_pairs.extend(res_pairs)
                # Primero sin repetir seen_ids; si ya se vieron todos, rotar el catálogo +500K igual
                _hydrate_video_ids(
                    ever_pairs, yt_key=yt_key, oauth_headers=oauth_headers, vistas_ids=vistas_ids,
                    errores=errores, exclude_terms=exclude_terms, seen_ids=seen_ids,
                    own_channel_id=own_channel_id, max_dias=1825, min_views=YELLOW_MIN_VIEWS,
                    allow_english=False, fuente_label="YouTube Web + Videos API",
                )
                if not any(int(v.get("views") or 0) >= YELLOW_MIN_VIEWS for v in vistas_ids.values()):
                    _hydrate_video_ids(
                        ever_pairs, yt_key=yt_key, oauth_headers=oauth_headers, vistas_ids=vistas_ids,
                        errores=errores, exclude_terms=exclude_terms, seen_ids=set(),
                        own_channel_id=own_channel_id, max_dias=1825, min_views=YELLOW_MIN_VIEWS,
                        allow_english=False, fuente_label="YouTube Web + Videos API",
                    )

    verified = _semantic_filter_items(
        list(vistas_ids.values()), channel_profile=channel_profile, env=env, custom_query=clean_query
    )

    if len(verified) < 5 and not background_mode and (oauth_headers or yt_key):
        deeper_dias = max(365, max_dias)
        deeper_order = "viewCount"
        extra_raw: dict[str, dict] = {}
        extra_q = [clean_query] if clean_query else _HIGH_VIEW_ES_QUERIES[(step + 1) % len(_HIGH_VIEW_ES_QUERIES) : (step + 1) % len(_HIGH_VIEW_ES_QUERIES) + 2]
        if not extra_q:
            extra_q = _HIGH_VIEW_ES_QUERIES[:2]
        if _youtube_api_search(
            extra_q, yt_key, deeper_dias, oauth_headers, extra_raw, errores,
            exclude_terms=exclude_terms, seen_ids=seen_ids | set(vistas_ids.keys()),
            own_channel_id=own_channel_id, per_query_max=20, order=deeper_order,
            video_duration="medium", page_tokens=page_tokens, use_page_token=True, min_views=effective_min,
        ):
            max_dias = max(max_dias, deeper_dias)
            extra_kept = _semantic_filter_items(
                list(extra_raw.values()), channel_profile=channel_profile, env=env, custom_query=clean_query
            )
            seen_v = {v.get("video_id") for v in verified}
            for item in extra_kept:
                if item.get("video_id") not in seen_v:
                    verified.append(item)

    if len(verified) < 3:
        try:
            dl_raw = []
            for item in radar._fetch_yt_dlp_fallback(queries[:2], duration_mode="medium", max_candidates=16):
                vid = str(item.get("video_id") or "").strip()
                if not vid or vid in seen_ids or vid in vistas_ids or int(item.get("views") or 0) < effective_min:
                    continue
                if _passes_domain_and_format_guards(
                    title=str(item.get("title") or ""),
                    description=str(item.get("description") or ""),
                    channel_title=str(item.get("canal") or item.get("channel") or ""),
                    category_id="",
                    dur_sec=int(item.get("duration_sec") or 0),
                    audio_lang="",
                    exclude_terms=exclude_terms,
                    own_channel_id=own_channel_id,
                ):
                    dl_raw.append(item)
            if dl_raw:
                dl_kept = _semantic_filter_items(
                    dl_raw, channel_profile=channel_profile, env=env, custom_query=clean_query
                )
                seen_v = {v.get("video_id") for v in verified}
                for item in dl_kept:
                    if item.get("video_id") not in seen_v:
                        verified.append(item)
                usados.append("yt-dlp")
        except Exception:
            pass

    return [v for v in verified if int(v.get("views") or 0) >= effective_min], consultas_correctas, max_dias


_CATALOG_EXPLORE_TAILS = [
    ("completo", "explicacion"),
    ("conferencia charla", "documental"),
    ("guia paso a paso", "entrevista"),
    ("historia real", "analisis profundo"),
    ("mejores consejos", "curso clase"),
    ("errores comunes", "resumen libro"),
]


def _collect_youtube_catalog_candidates(
    clean_query: str,
    step: int,
    yt_key: str,
    oauth_headers: dict,
    channel_profile: dict,
    base_queries: list[str],
    seen_ids: set[str],
    own_channel_id: str,
    page_tokens: dict,
    errores: list[str],
    usados: list[str],
    sort_by: str = "relevance",
    duration_filter: str = "any",
    period_days: int = 0,
    lang_filter: str = "es",
    min_views: int = 0,
) -> tuple[list[dict], list[str], int, int]:
    """Fetch a broad, deep, YouTube-like catalog (up to ~60-100 hydrated candidates) respecting deep filters."""
    global _SEARCH_API_BLOCKED_UNTIL

    dur_bounds = {
        "any": (65, 0),
        "short": (1, 240),
        "medium": (240, 1200),
        "ideal": (480, 1500),
        "long": (1200, 0),
    }.get(duration_filter, (65, 0))
    min_dur_sec, max_dur_sec = dur_bounds

    api_order = {
        "relevance": "relevance",
        "views": "viewCount",
        "vph": "viewCount",
        "date": "date",
    }.get(sort_by, "relevance")
    api_dur = (
        "short" if duration_filter == "short"
        else ("medium" if duration_filter == "medium"
              else ("long" if duration_filter == "long" else "any"))
    )
    upload_code = (
        3 if 0 < period_days <= 7
        else (4 if 0 < period_days <= 31
              else (5 if 0 < period_days <= 366 else None))
    )
    web_dur_code = (
        1 if duration_filter == "short"
        else (3 if duration_filter in ("medium", "ideal")
              else (2 if duration_filter == "long" else None))
    )

    if clean_query:
        tail_a, tail_b = _CATALOG_EXPLORE_TAILS[step % len(_CATALOG_EXPLORE_TAILS)]
        if step == 0:
            active_queries = [
                clean_query,
                f"{clean_query} {tail_a}",
                f"{clean_query} {tail_b}",
            ]
        else:
            tail_c, tail_d = _CATALOG_EXPLORE_TAILS[(step + 2) % len(_CATALOG_EXPLORE_TAILS)]
            active_queries = [
                clean_query,
                f"{clean_query} {tail_a}",
                f"{clean_query} {tail_b}",
                f"{clean_query} {tail_c}",
                f"{clean_query} {tail_d}",
            ]
    else:
        sugg = [str(q).strip() for q in (channel_profile.get("suggested_queries") or []) if str(q).strip()]
        pool_q = list(dict.fromkeys([
            *sugg, *base_queries,
            "como aprender cualquier habilidad rapido",
            "documental psicologia mente humana",
            "conferencia neurociencia habitos concentracion",
            "como funciona el cerebro dopamina",
        ]))
        start = (step * 4) % max(1, len(pool_q))
        active_queries = [pool_q[(start + i) % len(pool_q)] for i in range(min(4, len(pool_q)))]

    primary_q = active_queries[0]
    web_specs: list[tuple[str, str, str]] = [
        (primary_q, _make_yt_sp(upload_date=upload_code, duration=web_dur_code, sort_mode=sort_by), "es-419,es;q=0.9"),
        (primary_q, _make_yt_sp(upload_date=upload_code, duration=web_dur_code, sort_mode="relevance" if sort_by != "relevance" else "views"), "es-419,es;q=0.9"),
    ]
    if duration_filter == "ideal":
        # Cover both medium (8-20m) and long (20-25m) on YouTube web
        web_specs.append((primary_q, _make_yt_sp(upload_date=upload_code, duration=2, sort_mode=sort_by), "es-419,es;q=0.9"))
    for extra_q in active_queries[1:3]:
        web_specs.append((extra_q, _make_yt_sp(upload_date=upload_code, duration=web_dur_code, sort_mode=sort_by), "es-419,es;q=0.9"))
    if lang_filter == "all":
        web_specs.append((primary_q, _make_yt_sp(upload_date=upload_code, duration=web_dur_code, sort_mode=sort_by), "en-US,en;q=0.9"))

    api_pairs: list[tuple[str, str]] = []
    web_pairs: list[tuple[str, str]] = []

    def _run_data_api_catalog(q: str) -> list[tuple[str, str]]:
        global _SEARCH_API_BLOCKED_UNTIL
        if time.time() < _SEARCH_API_BLOCKED_UNTIL or not (oauth_headers or yt_key):
            return []
        tok_key = f"cat|{q.lower()}|{period_days}|{api_order}|{api_dur}|{lang_filter}"
        params: dict = {
            "part": "snippet",
            "q": q,
            "type": "video",
            "maxResults": 50,
            "order": api_order,
        }
        if lang_filter == "es":
            params["relevanceLanguage"] = "es"
        elif lang_filter == "en":
            params["relevanceLanguage"] = "en"
        if period_days > 0:
            pub_after = (datetime.now(timezone.utc) - timedelta(days=period_days)).isoformat(timespec="seconds").replace("+00:00", "Z")
            params["publishedAfter"] = pub_after
        if api_dur in ("short", "medium", "long"):
            params["videoDuration"] = api_dur
        if step > 0 and page_tokens and page_tokens.get(tok_key):
            params["pageToken"] = page_tokens[tok_key]
        if not oauth_headers and yt_key:
            params["key"] = yt_key
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/search", params=params, headers=oauth_headers, timeout=8)
            if r.status_code in (403, 429):
                _SEARCH_API_BLOCKED_UNTIL = time.time() + 1800
                return []
            if r.status_code != 200:
                return []
            sj = r.json()
            if page_tokens is not None:
                nxt = str(sj.get("nextPageToken") or "").strip()
                if nxt:
                    page_tokens[tok_key] = nxt
                else:
                    page_tokens.pop(tok_key, None)
            out_p: list[tuple[str, str]] = []
            for it in sj.get("items", []):
                vid = (it.get("id") or {}).get("videoId")
                if vid:
                    out_p.append((vid, q))
            return out_p
        except requests.RequestException:
            return []

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        api_futs = [ex.submit(_run_data_api_catalog, primary_q)]
        if step > 0 and len(active_queries) > 1:
            api_futs.append(ex.submit(_run_data_api_catalog, active_queries[1]))
        web_futs = [ex.submit(_yt_web_search_ids, q, sp, al) for q, sp, al in web_specs]
        for fut in api_futs:
            try:
                res = fut.result()
                if res:
                    api_pairs.extend(res)
            except Exception:
                pass
        for fut in web_futs:
            try:
                web_pairs.extend(fut.result())
            except Exception:
                pass

    if api_pairs:
        usados.append("YouTube Data API v3")
    if web_pairs:
        usados.append("YouTube Web + Videos API")

    ordered_pairs: list[tuple[str, str, int]] = []
    seen_order: set[str] = set()
    rank_idx = 0
    # Put primary literal query hits ahead of secondary query variations
    for vid, q in [*api_pairs, *web_pairs]:
        if not vid or vid in seen_order or vid in seen_ids:
            continue
        seen_order.add(vid)
        bonus = 180 if q == primary_q else 90
        ordered_pairs.append((vid, q, max(0, bonus - rank_idx)))
        rank_idx += 1

    if not ordered_pairs or not (oauth_headers or yt_key):
        return [], active_queries, (1 if (api_pairs or web_pairs) else 0), (period_days or 3650)

    q_map = {vid: q for vid, q, _ in ordered_pairs}
    rank_map = {vid: r for vid, _, r in ordered_pairs}
    unique_ids = [vid for vid, _, _ in ordered_pairs[:120]]
    now = datetime.now(timezone.utc)
    hydrated_raw: list[dict] = []

    def _fetch_videos_batch(batch_ids: list[str]) -> list[dict]:
        params: dict = {"part": "snippet,contentDetails,statistics", "id": ",".join(batch_ids)}
        if not oauth_headers and yt_key:
            params["key"] = yt_key
        try:
            rv = requests.get("https://www.googleapis.com/youtube/v3/videos", params=params, headers=oauth_headers, timeout=9)
            if rv.status_code != 200:
                errores.append(f"YouTube Videos API: {detalle_error_api(rv)}")
                return []
            return rv.json().get("items", []) or []
        except (requests.RequestException, ValueError) as exc:
            errores.append(f"Error hidratando catálogo ({type(exc).__name__}).")
            return []

    chunks = [unique_ids[i : i + 50] for i in range(0, len(unique_ids), 50)]
    raw_yt_items: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(3, max(1, len(chunks)))) as ex:
        for batch_res in ex.map(_fetch_videos_batch, chunks):
            raw_yt_items.extend(batch_res)

    query_wants_music = any(w in _fold_text(clean_query) for w in ("musica", "music", "cancion", "song", "remix", "album"))
    for it in raw_yt_items:
        vid = str(it.get("id") or "").strip()
        if not vid:
            continue
        sn = it.get("snippet", {})
        st = it.get("statistics", {})
        cd = it.get("contentDetails", {})
        ch_id = str(sn.get("channelId") or "").strip()
        if own_channel_id and ch_id and ch_id == own_channel_id:
            continue
        dur_sec = _iso_duration_to_sec(cd.get("duration", ""))
        if min_dur_sec > 0 and dur_sec > 0 and dur_sec < min_dur_sec:
            continue
        if duration_filter != "any" and dur_sec <= 0:
            continue
        if max_dur_sec > 0 and dur_sec > max_dur_sec:
            continue

        title = str(sn.get("title") or "").strip()
        desc = str(sn.get("description") or "").strip()
        low_td = _fold_text(f"{title} {desc[:200]}")
        if not query_wants_music and any(bad in low_td for bad in ("official music video", "video oficial", "lyric video", "(letra)")):
            continue

        pub_raw = sn.get("publishedAt") or ""
        try:
            pub = datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
            horas = max(1.0, (now - pub).total_seconds() / 3600)
            dias = round(horas / 24, 1)
        except Exception:
            horas = 24.0
            dias = 1.0
        if period_days > 0 and dias > (period_days + 2.0):
            continue

        vistas = int(st.get("viewCount") or 0)
        if vistas < max(0, int(min_views or 0)):
            continue

        audio_lang = str(sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "").strip().lower()
        is_es_text = es(title, desc)
        is_en_hint = audio_lang.startswith("en") or (
            bool(re.search(r"[a-zA-Z]{3,}", title)) and not _PT_PHRASE_RE.search(low_td)
        )
        item_lang = "en" if (audio_lang.startswith("en") or (not is_es_text and not audio_lang.startswith("es") and is_en_hint)) else "es"

        thumbs = sn.get("thumbnails") or {}
        thumb_url = (
            (thumbs.get("maxres") or {}).get("url")
            or (thumbs.get("high") or {}).get("url")
            or (thumbs.get("medium") or {}).get("url")
            or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        )
        hydrated_raw.append({
            "video_id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "title": title,
            "description": desc[:400],
            "canal": sn.get("channelTitle", ""),
            "channel_id": ch_id,
            "category_id": str(sn.get("categoryId") or ""),
            "views": vistas,
            "likes": int(st.get("likeCount") or 0),
            "comentarios": int(st.get("commentCount") or 0),
            "views_por_hora": round(vistas / max(horas, 1.0), 1),
            "dias": dias,
            "duration_sec": dur_sec,
            "duration_str": _fmt_duration(dur_sec),
            "thumbnail": thumb_url,
            "keyword": q_map.get(vid, clean_query),
            "lang": item_lang,
            "_audio_lang": audio_lang,
            "_is_es_text": is_es_text,
            "_is_pt_text": bool(_PT_PHRASE_RE.search(low_td)),
            "_catalog_rank": rank_map.get(vid, 0),
            "fuente": "Catálogo YouTube",
        })

    # Apply requested language filter (with automatic bilingual safety net if ES returns very little for an EN/technical query)
    if lang_filter == "en":
        filtered_cat = [v for v in hydrated_raw if v.get("lang") == "en"]
    elif lang_filter == "all":
        filtered_cat = [v for v in hydrated_raw if not v.get("_is_pt_text") or v.get("lang") == "es"]
    else:
        es_only = [
            v for v in hydrated_raw
            if not v.get("_is_pt_text") and (v.get("_audio_lang", "").startswith("es") or v.get("_is_es_text"))
        ]
        if len(es_only) >= 8 or not hydrated_raw:
            filtered_cat = es_only
        else:
            # Query was likely English or international; broaden cleanly instead of returning empty
            filtered_cat = [v for v in hydrated_raw if not v.get("_is_pt_text")]

    for v in filtered_cat:
        v.pop("_audio_lang", None)
        v.pop("_is_es_text", None)
        v.pop("_is_pt_text", None)

    return filtered_cat, active_queries, (1 if filtered_cat or api_pairs or web_pairs else 0), (period_days or 3650)


def tendencias(
    guardar: bool = True,
    force: bool = False,
    custom_query: str = "",
    min_views: int = 0,
    background_mode: bool = False,
    dismiss_ids: list[str] | set[str] | tuple[str, ...] | None = None,
    next_batch: bool = False,
    reset_seen: bool = False,
    search_mode: str = "auto",
    sort_by: str = "",
    duration_filter: str = "any",
    period_days: int = 0,
    lang_filter: str = "es",
    limit: int = 48,
):
    """Fetch deep niche trends OR wide YouTube catalog with multi-dimensional depth filters."""
    c = rj(os.path.join(D, "config.json"), {})
    env = env_local()
    yt_key = c.get("youtube_key") or c.get("yt_key") or os.environ.get("YOUTUBE_API_KEY", "") or env.get("YOUTUBE_API_KEY", "")
    vidiq_key = os.environ.get("VIDIQ_MCP_API_KEY", "") or env.get("VIDIQ_MCP_API_KEY", "")
    vidiq_enabled = bool(vidiq_key and env.get("VIDIQ_MCP_ENABLED", "0") == "1")
    cache_path = os.path.join(D, "tendencias.json")
    clean_query = re.sub(r"\s+", " ", str(custom_query or "").strip())[:140]
    q_norm = clean_query.lower()

    f_cfg = _parse_deep_filters(
        clean_query=clean_query,
        search_mode=search_mode,
        sort_by=sort_by,
        duration_filter=duration_filter,
        period_days=period_days,
        lang_filter=lang_filter,
    )
    eff_mode = f_cfg["effective_mode"]
    eff_sort = f_cfg["sort_by"]
    eff_dur = f_cfg["duration_filter"]
    eff_period = f_cfg["period_days"]
    eff_lang = f_cfg["lang_filter"]
    eff_limit = max(12, min(60, int(limit or 48)))
    is_default_radar_filters = (
        eff_mode == "niche" and eff_dur == "any" and eff_period == 0 and eff_lang == "es" and eff_sort in ("", "vph") and int(min_views or 0) == 0
    )

    pool = _load_seen_pool()
    if reset_seen:
        if clean_query:
            pool["query_seen"].pop(q_norm, None)
            pool["query_steps"].pop(q_norm, None)
        else:
            pool = {"seen_ids": [], "query_seen": {}, "batch_step": 0, "query_steps": {}, "page_tokens": {}}
            if os.path.isfile(MEGA_VIRAL_CACHE_PATH):
                try:
                    os.remove(MEGA_VIRAL_CACHE_PATH)
                except OSError:
                    pass
        _save_seen_pool(pool)

    user_exploring = (bool(dismiss_ids) or bool(next_batch)) and not background_mode and not reset_seen
    if user_exploring:
        added = [str(x).strip() for x in (dismiss_ids or []) if str(x).strip()]
        if not added and not clean_query and os.path.isfile(cache_path):
            prev = rj(cache_path, {}) or {}
            added = [
                str(v.get("video_id") or "").strip()
                for v in (prev.get("radar_velocidad") or [])
                if v.get("video_id") and not v.get("is_mega_viral")
            ]
        if clean_query:
            prev_qs = list(pool.get("query_seen", {}).get(q_norm) or [])
            pool.setdefault("query_seen", {})[q_norm] = list(dict.fromkeys([*prev_qs, *added]))[-300:]
            pool["query_steps"][q_norm] = int(pool["query_steps"].get(q_norm, 0)) + 1
        else:
            pool["seen_ids"] = list(dict.fromkeys([*pool["seen_ids"], *added]))[-400:]
            pool["batch_step"] = int(pool.get("batch_step", 0)) + 1
        _save_seen_pool(pool)

    channel_profile = _get_connected_channel_profile(force_refresh=bool(force and not clean_query and not user_exploring))
    dna = channel_profile.get("niche_dna") or {}

    if not clean_query and is_default_radar_filters and not force and not user_exploring and not reset_seen and os.path.isfile(cache_path):
        cache_age = datetime.now().timestamp() - os.path.getmtime(cache_path)
        cached = rj(cache_path, {})
        if 0 <= cache_age < 1500 and cached.get("schema_version") == 6 and cached.get("radar_velocidad"):
            if channel_profile and not cached.get("channel_profile"):
                cached["channel_profile"] = {
                    "channel_title": channel_profile.get("channel_title", ""),
                    "subscribers": channel_profile.get("subscribers", 0),
                    "views_total": channel_profile.get("views_total", 0),
                    "top_tags": channel_profile.get("top_tags", [])[:8],
                    "niche_summary": dna.get("niche_summary", ""),
                }
            return cached

    cache_filter_key = f"{q_norm or '__radar__'}|{eff_mode}|{eff_sort}|{eff_dur}|{eff_period}|{eff_lang}|{int(min_views or 0)}"
    if not user_exploring and not reset_seen and (clean_query or not is_default_radar_filters):
        qcache = rj(QUERY_CACHE_PATH, {}) or {}
        qentry = (qcache.get("queries") or {}).get(cache_filter_key)
        if isinstance(qentry, dict) and (time.time() - float(qentry.get("ts") or 0)) < 600.0:
            cpayload = qentry.get("payload")
            if isinstance(cpayload, dict) and cpayload.get("radar_velocidad"):
                return {**cpayload, "cached": True}

    base_queries = [str(q).strip() for q in c.get("queries", []) if str(q).strip()] or [
        "cómo construir disciplina sin motivación cerebro",
        "psicología de la procrastinación neurociencia",
        "controlar la dopamina hábitos diarios",
        "mentalidad estoica superación personal",
    ]
    step = int(pool["query_steps"].get(q_norm, 0)) if clean_query else int(pool.get("batch_step", 0))
    exclude_terms = set(_DEFAULT_EXCLUDE_TERMS) | {
        str(t).strip().lower() for t in (dna.get("exclude_domains") or []) if len(str(t).strip()) >= 3
    }
    exclude_terms.discard("pastor")
    exclude_terms.discard("pastor ")

    seen_set = set(pool.get("query_seen", {}).get(q_norm) or []) if clean_query else set(pool["seen_ids"])
    own_ch_id = str(channel_profile.get("channel_id") or "").strip()
    base_dias = eff_period if eff_period > 0 else int(c.get("dias", 30))
    oauth_headers = _get_oauth_headers()
    errores: list[str] = []
    usados: list[str] = []

    if eff_mode == "youtube":
        verified, queries, consultas_correctas, max_dias_used = _collect_youtube_catalog_candidates(
            clean_query=clean_query, step=step, yt_key=yt_key, oauth_headers=oauth_headers,
            channel_profile=channel_profile, base_queries=base_queries, seen_ids=seen_set,
            own_channel_id=own_ch_id, page_tokens=pool["page_tokens"], errores=errores,
            usados=usados, sort_by=eff_sort, duration_filter=eff_dur,
            period_days=eff_period, lang_filter=eff_lang, min_views=int(min_views or 0),
        )
        mega_items = []
    else:
        queries = _build_contextual_queries(clean_query, channel_profile, base_queries, step=step)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            f_cand = ex.submit(
                _collect_filtered_candidates,
                queries=queries, base_dias=base_dias, step=step, yt_key=yt_key,
                oauth_headers=oauth_headers, vidiq_key=vidiq_key, vidiq_enabled=vidiq_enabled,
                channel_profile=channel_profile, env=env, exclude_terms=exclude_terms,
                seen_ids=seen_set, own_channel_id=own_ch_id, page_tokens=pool["page_tokens"],
                errores=errores, usados=usados, clean_query=clean_query, background_mode=background_mode,
                min_views=max(MIN_VIEWS_FLOOR, int(min_views or 0)),
            )
            f_mega = (
                ex.submit(
                    _collect_mega_viral_niche,
                    clean_query=clean_query, channel_profile=channel_profile, env=env,
                    yt_key=yt_key, oauth_headers=oauth_headers, exclude_terms=exclude_terms,
                    seen_ids=seen_set, own_channel_id=own_ch_id, step=step,
                )
                if (oauth_headers or yt_key)
                else None
            )
            verified, consultas_correctas, max_dias_used = f_cand.result()
            mega_items = []
            if f_mega is not None:
                try:
                    mega_items = f_mega.result()
                except Exception:
                    mega_items = []
    if user_exploring:
        _save_seen_pool(pool)

    resultados, recommended = _rank_and_flag_recommended(
        verified, mega_items=mega_items, channel_profile=channel_profile,
        min_views=int(min_views or 0), custom_query=clean_query,
        sort_by=eff_sort, duration_filter=eff_dur, period_days=eff_period,
        lang_filter=eff_lang, search_mode=eff_mode, limit=eff_limit,
    )
    if resultados:
        errores = []
    mega_viral_count = sum(1 for v in resultados if v.get("is_mega_viral"))
    yellow_count = sum(1 for v in resultados if v.get("is_recommended"))
    proveedor = " + ".join(dict.fromkeys(usados)) if usados else ("Catálogo YouTube" if (resultados and eff_mode == "youtube") else ("YouTube Web + Videos API" if resultados else "sin datos"))

    payload = {
        "schema_version": 6,
        "fecha": datetime.now().isoformat(),
        "updated_at": datetime.now().strftime("%H:%M:%S"),
        "radar_velocidad": resultados,
        "recommended_video": recommended,
        "mega_viral_count": mega_viral_count,
        "yellow_count": yellow_count,
        "min_views_applied": max(0 if eff_mode == "youtube" else MIN_VIEWS_FLOOR, int(min_views or 0)),
        "keywords_nicho": [{"keyword": query} for query in queries[:10]],
        "active_angles": queries[:5],
        "nicho": str(c.get("nicho", "")),
        "niche_summary": "" if eff_mode == "youtube" else str(dna.get("niche_summary") or ""),
        "custom_query": clean_query,
        "search_mode": eff_mode,
        "filters_applied": {
            "search_mode": f_cfg["search_mode_req"],
            "effective_mode": eff_mode,
            "sort_by": eff_sort,
            "duration_filter": eff_dur,
            "period_days": eff_period,
            "lang_filter": eff_lang,
            "min_views": int(min_views or 0),
        },
        "batch_number": step + 1,
        "dismissed_count": len(seen_set),
        "channel_profile": {
            "channel_id": own_ch_id,
            "channel_title": channel_profile.get("channel_title", ""),
            "subscribers": channel_profile.get("subscribers", 0),
            "views_total": channel_profile.get("views_total", 0),
            "analytics_28d": channel_profile.get("analytics_28d", {}),
            "top_tags": channel_profile.get("top_tags", [])[:10],
            "niche_summary": str(dna.get("niche_summary") or ""),
        } if channel_profile else {},
        "proveedor": proveedor,
        "youtube_api_configurada": bool(yt_key or oauth_headers),
        "youtube_oauth_activo": bool(oauth_headers),
        "vidiq_mcp_configurada": bool(vidiq_key),
        "vidiq_mcp_habilitada": vidiq_enabled,
        "consultas_correctas": consultas_correctas,
        "errores": list(dict.fromkeys(errores)),
        "dias_analizados": max_dias_used,
    }
    if resultados and (clean_query or not is_default_radar_filters):
        qcache = rj(QUERY_CACHE_PATH, {}) or {}
        qmap = dict(qcache.get("queries") or {})
        qmap[cache_filter_key] = {"ts": time.time(), "payload": payload}
        media_tools.atomic_write_json(QUERY_CACHE_PATH, {"queries": dict(list(qmap.items())[-24:])}, indent=2)
    elif guardar and not clean_query and is_default_radar_filters and (resultados or not os.path.isfile(cache_path)):
        media_tools.atomic_write_json(cache_path, payload, indent=2)
    return payload
