"""Real-Time YouTube Packaging Lab: Video Approval SEO, Title/Thumbnail 24/7 Radar, Deep Visual Research & 1-100 Scorer."""

from __future__ import annotations

import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import math
import os
import re
import shutil
import uuid
from urllib.parse import quote_plus

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
import requests

import flow_integration
import hookscore
import media_tools
import memoria_studio
import reference_assets
import youtube_oauth

D = os.path.dirname(os.path.abspath(__file__))
SEO_THUMBS_DIR = os.path.join(D, "work", "seo_thumbnails")
SEO_FLOW_JOBS_DIR = os.path.join(D, "work", "seo_flow_jobs")
SEO_CACHE_PATH = os.path.join(D, "work", "seo_last_research.json")
SEO_RADAR_CACHE_PATH = os.path.join(D, "work", "seo_thumb_radar_cache.json")
SEO_RADAR_SEEN_PATH = os.path.join(D, "work", "seo_thumb_radar_seen.json")

_ART_TZ = timezone(timedelta(hours=-3))
_WEEKDAYS_ES = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")
_ISO_DUR_RE = re.compile(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")
_PT_PHRASE_RE = re.compile(
    r"ç[ãa]o\b|ções\b|\be\s+a\s+base\b|\bpara\s+o\b|\bno\s+seu\b|\bna\s+sua\b|\bseu\s+c[eé]rebro\b|\bcom\s+o\b"
)

MIN_VIEWS_FLOOR = 2_000
YELLOW_MIN_VIEWS = 500_000
RED_MIN_VIEWS = 1_000_000
RED_MAX_DAYS = 90.0

_CHAR_STYLES = {
    "EL_AHORA": {"name": "El Ahora (#FFD60A)", "hex": "#FFD60A", "rgb": (255, 214, 10), "ref_idx": 0},
    "EL_MANANA": {"name": "El Mañana (#9D4EDD)", "hex": "#9D4EDD", "rgb": (157, 78, 221), "ref_idx": 1},
    "EL_HOY": {"name": "El Hoy (#00F5D4)", "hex": "#00F5D4", "rgb": (0, 245, 212), "ref_idx": 2},
}
_ACCENT_RGB = {
    "yellow": ("#FFD60A", (255, 214, 10), (15, 18, 24)),
    "red": ("#EF4444", (239, 68, 68), (255, 255, 255)),
    "teal": ("#00F5D4", (0, 245, 212), (8, 12, 18)),
    "violet": ("#9D4EDD", (157, 78, 221), (255, 255, 255)),
}
_VISUAL_STYLES = ("before_after", "emotional_stakes", "curiosity_gap", "authority_minimal", "spotlight", "split_contrast", "alarm_badge", "cinema_minimal")
_NON_LATIN_SCRIPT_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff\u0600-\u06ff\u0e00-\u0e7f]")
_VALID_LATIN_TAG_RE = re.compile(r"^[0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ .,'&+:!?/_-]+$")

_AUTO_NOISE = (
    "meme", "lali", "letra", "cancion", "canción", "tiktok", "free fire",
    "reggaeton", "roblox", "minecraft", "masterchef", "gran hermano", "tinelli",
    "como dice el dicho", "rosa de guadalupe", "short drama", "cdrama", "chucky",
)
_EXCLUDED_DOMAINS = (
    "masterchef", "telefe", "gran hermano", "tinelli", "cocina", "receta",
    "reality", "farándula", "bukele", "milei", "petro", "política", "noticiero",
    "prédica", "pastor", "iglesia", "evangelio", "sermón", "biblia", "gameplay",
    "minecraft", "roblox", "free fire", "fifa", "fútbol", "reggaeton", "videoclip",
    "karaoke", "joyería", "#shorts", "unboxing", "la vaca lola", "netflix",
    "como dice el dicho", "rosa de guadalupe", "short drama", "chinese drama",
    "cdrama", "telenovela", "genoveva martinez", "geneveva martinez", "sergio corona",
    "chucky", "muñeco asesino", "killer doll", "horror", "terror", "gore", "creepypasta",
    "película completa", "trailer", "tráiler", "anime", "dorama", "k-drama",
)
_NICHE_STEMS = (
    "psicolog", "neuro", "cerebr", "hábit", "habit", "disciplin", "procrastin",
    "dopamin", "estoic", "mental", "ansied", "productiv", "enfoq", "atenci",
    "volunt", "adicc", "celular", "pantall", "miedo", "autoestim", "desarroll",
    "perez", "rutin", "éxito", "exito", "mente", "estrés", "estres", "silencio",
    "soledad", "fracas", "constanc", "cambio", "pensamiento", "emoci",
    "psycholog", "procrastinat", "self improvement", "focus", "mindset",
    "dopamine", "discipline", "brain", "habit", "atomic", "overthink", "stoic",
)
_BLOCKED_YT_CATS = {"10", "17", "20", "25", "44"}


def _iso_to_sec(iso: str) -> int:
    m = _ISO_DUR_RE.match(str(iso or "").strip())
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def _fmt_dur(sec: int) -> str:
    s = max(0, int(sec or 0))
    if not s:
        return ""
    h, r = divmod(s, 3600)
    m, s2 = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s2:02d}" if h else f"{m:02d}:{s2:02d}"


def _make_sp(sort_view: bool = False, upload_date: int | None = None, duration: int | None = None) -> str:
    inner = bytearray()
    if upload_date:
        inner.extend([0x08, upload_date])
    inner.extend([0x10, 0x01])
    if duration:
        inner.extend([0x18, duration])
    outer = bytearray([0x08, 0x03 if sort_view else 0x00, 0x12, len(inner), *inner])
    return base64.urlsafe_b64encode(bytes(outer)).decode("ascii")


def _norm_tokens(txt: str) -> set[str]:
    return {w for w in re.findall(r"[^\W\d_]+", str(txt or "").lower()) if len(w) >= 3}


def _detect_lang(title: str, desc: str = "", meta_lang: str = "") -> str:
    """Return 'es', 'en', or 'other' (rejecting Portuguese & non-Latin CJK/Cyrillic/etc.)."""
    raw_sample = f"{title} {desc[:220]}"
    if _NON_LATIN_SCRIPT_RE.search(raw_sample):
        return "other"
    low = raw_sample.lower()
    if not low or _PT_PHRASE_RE.search(low):
        return "other"
    words = re.findall(r"[^\W\d_]+", low)
    if not words:
        return "other"
    pt = {"você", "vocês", "não", "nao", "seu", "sua", "pra", "muito", "fazer", "tudo", "cérebro", "prosperidade", "isso", "então"}
    if any(w in pt for w in words):
        return "other"
    ml = str(meta_lang or "").lower()
    if ml.startswith("es"):
        return "es"
    if ml.startswith("pt"):
        return "other"
    es = {"el", "la", "los", "las", "de", "que", "en", "un", "una", "por", "para", "con", "como", "cómo", "y", "tu", "tus", "es", "no", "sin", "del"}
    en = {"the", "and", "of", "to", "in", "is", "are", "how", "why", "what", "you", "your", "for", "with", "this", "stop", "brain", "why"}
    es_hits = sum(w in es for w in words)
    en_hits = sum(w in en for w in words)
    if es_hits > en_hits:
        return "es"
    if en_hits > 0 or ml.startswith("en"):
        return "en"
    return "es"


def _passes_niche_filter(title: str, desc: str, tags: list[str], cat_id: str, channel_profile: dict) -> tuple[bool, int]:
    """Verify Reinicia niche fit (returns accepted bool and 1-10 fit score)."""
    if str(cat_id or "") in _BLOCKED_YT_CATS:
        return False, 0
    blob = f"{title} {desc[:250]} {' '.join(tags[:15])}".lower()
    dna = channel_profile.get("niche_dna") or {}
    excluded = tuple(dict.fromkeys([*_EXCLUDED_DOMAINS, *(dna.get("exclude_domains") or [])]))
    if any(term and term in blob for term in excluded):
        return False, 0

    stem_hits = sum(1 for st in _NICHE_STEMS if st in blob)
    dna_hits = sum(1 for t in (dna.get("must_match_topics") or []) if len(str(t)) >= 4 and str(t).lower() in blob)
    if stem_hits == 0 and dna_hits == 0:
        return False, 0
    fit = min(10, 4 + stem_hits + min(3, dna_hits))
    return True, fit


def _read_json(path: str, default):
    if not os.path.isfile(path) or os.path.getsize(path) <= 0:
        return default
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _get_yt_auth() -> tuple[dict, str]:
    env = youtube_oauth._read_env()
    yt_key = str(os.environ.get("YOUTUBE_API_KEY") or env.get("YOUTUBE_API_KEY") or "").strip()
    try:
        st = youtube_oauth.get_oauth_status()
        if st.get("connected"):
            tok = youtube_oauth.get_valid_access_token()
            if tok:
                return {"Authorization": f"Bearer {tok}"}, yt_key
    except Exception:
        pass
    return {}, yt_key


def _yt_web_video_ids(query: str, sp: str, accept_lang: str = "es-419,es;q=0.9") -> list[str]:
    try:
        r = requests.get(
            "https://www.youtube.com/results",
            params={"search_query": query, "sp": sp},
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36",
                "Accept-Language": accept_lang,
            },
            timeout=14,
        )
        if not r.ok:
            return []
        m = re.search(r"var ytInitialData = (\{.*?\});</script>", r.text)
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
        ids: list[str] = []
        for sec in secs:
            for it in (sec.get("itemSectionRenderer") or {}).get("contents") or []:
                vid = (it.get("videoRenderer") or {}).get("videoId")
                if vid:
                    ids.append(str(vid).strip())
        return ids
    except Exception:
        return []


_TOPIC_STOPWORDS = {
    "como", "cómo", "para", "por", "qué", "que", "con", "sin", "los", "las", "del", "una", "uno",
    "tus", "sus", "este", "esta", "eso", "todo", "toda", "más", "mas", "muy", "cuando", "donde",
    "porque", "sobre", "entre", "hacia", "desde", "video", "youtube", "hoy", "vez", "día", "dia",
}


def _core_topic_tokens(topic: str) -> list[str]:
    """Extract real topic identifiers including short acronyms + numbers like 'gta 6', 'gta', '3am', 'tdah'."""
    low = re.sub(r"\s+", " ", str(topic or "").strip().lower())
    if not low:
        return []
    tokens: list[str] = []
    # Capture alphanumeric pairs like "gta 6", "3 am", "dia 1"
    for m in re.finditer(r"\b([a-záéíóúüñ]{2,}\s+\d{1,3}|\d{1,2}\s*(?:am|pm))\b", low):
        ph = m.group(1).strip()
        if ph not in tokens:
            tokens.append(ph)
    for w in re.findall(r"[a-záéíóúüñ0-9]+", low):
        if len(w) >= 3 and w not in _TOPIC_STOPWORDS and not w.isdigit() and w not in tokens:
            tokens.append(w)
    return tokens[:8]


def _topics_are_related(topic_a: str, topic_b: str) -> bool:
    """Return True if two topics/titles actually share core subject keywords (prevents stale title bleed)."""
    ta = set(_core_topic_tokens(topic_a))
    tb = set(_core_topic_tokens(topic_b))
    if not ta or not tb:
        return False
    if ta & tb:
        return True
    # Substring stem overlap for longer stems (e.g. "nocturno" vs "nocturna", "procrastinar" vs "procrastinación")
    for a in ta:
        if len(a) >= 5 and any((len(b) >= 5 and (a[:5] == b[:5])) for b in tb):
            return True
    return False


_NON_REPEAT_PUNCH_FALLBACKS = (
    "LA GRAN MENTIRA",
    "QUÉ DESPERDICIO",
    "ESTÁS ATRAPADO",
    "EL ERROR REAL",
    "NO ES ESO",
)


def sanitize_thumb_text_against_title(
    thumb_text: str,
    title: str = "",
    fallback: str = "LA GRAN MENTIRA",
    allow_empty: bool = False,
) -> str:
    """Block vidIQ-flagged errors: conflicting numbers (Día 1 vs DÍA 119) & repeating >55% of title words."""
    raw = re.sub(r"\s+", " ", str(thumb_text or "").strip()).upper()
    if not raw:
        return "" if allow_empty else fallback
    # Hard limit: max 3 words (<=28 chars) for 168x94 mobile readability
    words = raw.split()[:3]
    clean = " ".join(words)[:28].strip()
    if not title:
        return clean

    t_low = str(title or "").lower()
    c_low = clean.lower()

    # 1) Anti-contradiction check: if title has an explicit unit+number (e.g. "día 1", "gta 6", "30 días"),
    # never allow a DIFFERENT number on the same unit in the thumbnail (e.g. "DÍA 119" vs "Día 1").
    unit_num_re = re.compile(r"\b(d[ií]a|d[ií]as|gta|paso|pasos|hora|horas|minuto|minutos|min)\s*(\d+)\b|\b(\d+)\s*(d[ií]as|horas|minutos|min|am|pm)\b", re.I)
    title_units: dict[str, set[str]] = {}
    for m in unit_num_re.finditer(t_low):
        u = (m.group(1) or m.group(4) or "").lower().replace("í", "i").rstrip("s")
        n = m.group(2) or m.group(3) or ""
        if u and n:
            title_units.setdefault(u, set()).add(n)
    for m in unit_num_re.finditer(c_low):
        u = (m.group(1) or m.group(4) or "").lower().replace("í", "i").rstrip("s")
        n = m.group(2) or m.group(3) or ""
        if u in title_units and n not in title_units[u]:
            # Replace conflicting number with the title's true number!
            true_n = sorted(title_units[u])[0]
            clean = re.sub(rf"\b{re.escape(n)}\b", true_n, clean)
            c_low = clean.lower()

    # 2) Anti-repetition check: never repeat >55% of meaningful words directly from the title
    c_meaningful = [w for w in re.findall(r"[a-záéíóúüñ0-9]+", c_low) if len(w) >= 3 and w not in _TOPIC_STOPWORDS]
    t_meaningful = set(w for w in re.findall(r"[a-záéíóúüñ0-9]+", t_low) if len(w) >= 3 and w not in _TOPIC_STOPWORDS)
    if len(c_meaningful) >= 2 and t_meaningful:
        overlap = sum(1 for w in c_meaningful if w in t_meaningful)
        if (overlap / float(len(c_meaningful))) > 0.55:
            # Pick a punchy non-repeating contrast phrase (still allowing explicit "VS" contrasts like "3 AM VS 7 AM")
            if " vs " not in c_low and "vs." not in c_low:
                return fallback
    return clean


def _apply_subtle_film_grain_and_matte(img_rgba: Image.Image, grain_sigma: float = 5.2, vignette_strength: float = 0.24) -> Image.Image:
    """Kill plastic glossy AI sheen with monochrome 35mm film grain + subtle dark chiaroscuro edge vignette."""
    try:
        import numpy as np
    except Exception:
        return img_rgba
    try:
        arr = np.array(img_rgba.convert("RGB"), dtype=np.float32)
        h, w, _ = arr.shape
        # Deterministic monochrome film grain (zero ugly chroma noise)
        rng = np.random.default_rng(seed=int(arr.mean() * 1000) % 99991 + 17)
        noise = rng.normal(0.0, float(grain_sigma), size=(h, w, 1)).astype(np.float32)
        # Gentle radial vignette (slightly darkens corners while keeping center crisp)
        yy, xx = np.ogrid[:h, :w]
        ny = (yy - h * 0.5) / max(1.0, h * 0.5)
        nx = (xx - w * 0.5) / max(1.0, w * 0.5)
        dist2 = np.clip(nx * nx + ny * ny, 0.0, 2.0)
        vig = (1.0 - float(vignette_strength) * np.clip((dist2 - 0.35) / 1.4, 0.0, 1.0))[:, :, None]
        out = np.clip(arr * vig + noise, 0.0, 255.0).astype(np.uint8)
        return Image.fromarray(out, mode="RGB").convert("RGBA")
    except Exception:
        return img_rgba


def _hydrate_yt_videos_oauth(
    raw_ids: list[str],
    channel_profile: dict,
    allow_english: bool = False,
    min_views: int = 0,
    enforce_niche: bool = False,
    topic_tokens: list[str] | None = None,
) -> tuple[list[dict], list[str]]:
    """Hydrate YouTube video IDs in batches of 50 via OAuth Bearer youtube/v3/videos."""
    oauth_headers, yt_key = _get_yt_auth()
    if not oauth_headers and not yt_key:
        return [], ["Conectá YouTube OAuth o agregá YOUTUBE_API_KEY para hidratar videos reales."]

    now = datetime.now(timezone.utc)
    videos: list[dict] = []
    errors: list[str] = []
    t_tokens = [str(t).lower().strip() for t in (topic_tokens or []) if str(t).strip()]
    for i in range(0, min(100, len(raw_ids)), 50):
        batch = raw_ids[i : i + 50]
        params: dict[str, str] = {"part": "snippet,statistics,contentDetails", "id": ",".join(batch)}
        if not oauth_headers and yt_key:
            params["key"] = yt_key
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/videos", params=params, headers=oauth_headers, timeout=15)
            if r.status_code == 401 and yt_key and oauth_headers:
                params["key"] = yt_key
                r = requests.get("https://www.googleapis.com/youtube/v3/videos", params=params, timeout=15)
            if not r.ok:
                errors.append(f"YouTube Videos API HTTP {r.status_code}")
                continue

            for v in r.json().get("items", []):
                sn = v.get("snippet") or {}
                st = v.get("statistics") or {}
                cd = v.get("contentDetails") or {}
                cat_id = str(sn.get("categoryId") or "")
                title = str(sn.get("title") or "").strip()
                desc = str(sn.get("description") or "").strip()
                title_low = title.lower()
                # Check if video explicitly matches user's typed topic (e.g., "gta 6" / "gta")
                topic_match = bool(t_tokens) and any(tok in title_low for tok in t_tokens)
                if cat_id in _BLOCKED_YT_CATS and not topic_match:
                    continue
                meta_lang = str(sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "")
                lang = _detect_lang(title, desc, meta_lang)
                if lang == "other" or (not allow_english and lang != "es"):
                    continue

                dur_sec = _iso_to_sec(cd.get("duration", ""))
                if dur_sec > 0 and dur_sec < 120:
                    continue
                views = int(st.get("viewCount", 0) or 0)
                if views < min_views:
                    continue
                tags = [str(t).strip() for t in (sn.get("tags") or []) if str(t).strip()]
                blob_low = f"{title_low} {desc[:250].lower()} {' '.join(tags[:12]).lower()}"
                # Always enforce hard safety exclusion (CJK/horror/gore/drama trash)
                if any(term and term in blob_low for term in _EXCLUDED_DOMAINS):
                    continue
                fit_ok, fit_score = _passes_niche_filter(title, desc, tags, cat_id, channel_profile)
                if topic_match:
                    fit_ok = True
                    fit_score = max(fit_score, 9)
                if enforce_niche and not fit_ok:
                    continue

                likes = int(st.get("likeCount", 0) or 0)
                comments = int(st.get("commentCount", 0) or 0)
                pub_raw = str(sn.get("publishedAt") or "")
                pub_dt = datetime.fromisoformat(pub_raw.replace("Z", "+00:00"))
                horas = max(1.0, (now - pub_dt).total_seconds() / 3600.0)
                dias = round(horas / 24.0, 1)
                vph = round(views / horas, 2)
                art_dt = pub_dt.astimezone(_ART_TZ)
                thumbs = sn.get("thumbnails") or {}
                thumb_url = (thumbs.get("maxres") or thumbs.get("high") or thumbs.get("medium") or {}).get("url") or f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg"

                is_red = (views >= RED_MIN_VIEWS and dias <= RED_MAX_DAYS) or (vph >= 950 and dias <= 45.0)
                is_yellow = views >= YELLOW_MIN_VIEWS
                videos.append({
                    "video_id": v["id"],
                    "url": f"https://www.youtube.com/watch?v={v['id']}",
                    "title": title,
                    "channel": str(sn.get("channelTitle") or ""),
                    "language": lang,
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "dias": dias,
                    "views_por_hora": vph,
                    "duration_sec": dur_sec,
                    "duration_str": _fmt_dur(dur_sec),
                    "thumbnail": thumb_url,
                    "tags": tags[:30],
                    "tags_count": len(tags),
                    "niche_fit": fit_score or 5,
                    "is_mega_viral": is_red,
                    "is_recommended": is_yellow,
                    "mega_viral_reason": f"🔥 {round(views / 1_000_000, 1)}M vistas en {int(round(dias))}d" if is_red else "",
                    "recommend_reason": "+500K en tu nicho" if is_yellow else "",
                    "published_at_utc": pub_raw,
                    "published_art": art_dt.strftime("%d/%m/%Y %H:%M"),
                    "weekday_art": _WEEKDAYS_ES[art_dt.weekday()],
                    "hour_art": art_dt.hour,
                    "description_preview": desc[:260],
                })
        except Exception as exc:
            errors.append(f"Error OAuth hidratando videos: {exc}")
    return videos, errors


def fetch_youtube_autocomplete(topic: str) -> list[str]:
    """Fetch live Spanish YouTube search autocomplete suggestions."""
    clean = re.sub(r"\s+", " ", str(topic or "").strip())[:100]
    if not clean:
        return []
    core_words = [w for w in re.findall(r"[^\W\d_]+", clean) if len(w) >= 4]
    variants = [clean, f"como {clean}", f"{clean} psicologia"]
    for cw in core_words[:2]:
        variants.extend([cw, f"como {cw}"])
    variants = list(dict.fromkeys(variants))

    out: list[str] = []
    seen: set[str] = set()
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for q in variants:
        try:
            r = requests.get(
                f"http://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=es&q={quote_plus(q)}",
                headers=headers,
                timeout=8,
            )
            if r.ok:
                arr = r.json()
                suggs = arr[1] if isinstance(arr, list) and len(arr) > 1 and isinstance(arr[1], list) else []
                for s in suggs:
                    txt = str(s).strip()
                    low = txt.lower()
                    if txt and low not in seen and not any(n in low for n in _AUTO_NOISE):
                        seen.add(low)
                        out.append(txt)
        except Exception:
            continue
        if len(out) >= 18:
            break
    return out[:18]


# -------------------- Real Pixel Telemetry & Deep Visual Attention Research --------------------

def _download_thumb_bytes(url: str) -> bytes | None:
    if not url:
        return None
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=7)
        if r.ok and len(r.content) > 1200:
            return r.content
    except Exception:
        pass
    return None


def analyze_thumbnail_image_pixels(source: str | bytes | Image.Image) -> dict:
    """Measure luminance contrast, HSV color pop, chiaroscuro, left/right focal separation & corner safety."""
    try:
        if isinstance(source, Image.Image):
            im = source.convert("RGB")
        elif isinstance(source, (bytes, bytearray)):
            im = Image.open(io.BytesIO(source)).convert("RGB")
        else:
            im = Image.open(str(source)).convert("RGB")
    except Exception:
        return {
            "visual_score": 55,
            "contrast_score": 55,
            "color_pop_score": 50,
            "dark_pct": 40.0,
            "highlight_pct": 12.0,
            "focal_asymmetry": 50,
            "corner_br_safe": True,
            "corner_safe_score": 80,
            "badges": ["Sin telemetría de imagen"],
        }

    small = im.resize((320, 180), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    p10, p90 = np.percentile(lum, [10, 90])
    lum_std = float(np.std(lum))
    contrast_score = int(max(10, min(100, round((float(p90 - p10)) * 0.42 + lum_std * 0.45))))

    hsv = np.asarray(small.convert("HSV"), dtype=np.float32)
    sat = hsv[:, :, 1]
    sat_p85 = float(np.percentile(sat, 85))
    sat_mean = float(np.mean(sat))
    color_pop_score = int(max(8, min(100, round((sat_p85 / 255.0) * 66.0 + (sat_mean / 255.0) * 34.0))))

    dark_pct = round(float(np.mean(lum < 58.0) * 100.0), 1)
    highlight_pct = round(float(np.mean(lum > 180.0) * 100.0), 1)
    chiaroscuro_ok = (25.0 <= dark_pct <= 82.0) and (4.0 <= highlight_pct <= 40.0)
    chiaroscuro_pts = 95 if chiaroscuro_ok else (72 if dark_pct >= 15.0 or highlight_pct >= 3.0 else 48)

    gx = np.abs(np.diff(lum, axis=1))
    gy = np.abs(np.diff(lum, axis=0))
    edge_map = gx[:179, :] + gy[:, :319]
    left_e = float(np.mean(edge_map[:, :150]))
    right_e = float(np.mean(edge_map[:, 170:]))
    hi, lo = max(left_e, right_e, 1e-3), min(left_e, right_e)
    focal_asymmetry = int(min(100, max(35, round(55 + ((hi - lo) / hi) * 45))))

    # Check bottom-right YouTube timestamp overlay zone (lower 22%, right 24%)
    br_lum = lum[140:, 242:]
    br_bright_ratio = float(np.mean(br_lum > 205.0))
    br_edge = float(np.mean(edge_map[140:, 242:]))
    corner_br_safe = br_bright_ratio < 0.22 and br_edge < float(np.mean(edge_map)) * 1.45
    corner_safe_score = 98 if corner_br_safe else 54

    visual_score = int(
        max(
            1,
            min(
                100,
                round(
                    0.32 * contrast_score
                    + 0.24 * color_pop_score
                    + 0.18 * chiaroscuro_pts
                    + 0.16 * focal_asymmetry
                    + 0.10 * corner_safe_score
                ),
            ),
        )
    )

    badges = []
    if contrast_score >= 76:
        badges.append(f"Alto Contraste {contrast_score}%")
    if color_pop_score >= 68:
        badges.append(f"Color Focal {color_pop_score}%")
    if dark_pct >= 35.0:
        badges.append("Fondo Oscuro CTR")
    if not corner_br_safe:
        badges.append("⚠️ Esquina Der. Cargada")
    else:
        badges.append("Esquina Reloj Limpia")

    return {
        "visual_score": visual_score,
        "contrast_score": contrast_score,
        "color_pop_score": color_pop_score,
        "dark_pct": dark_pct,
        "highlight_pct": highlight_pct,
        "focal_asymmetry": focal_asymmetry,
        "corner_br_safe": bool(corner_br_safe),
        "corner_safe_score": corner_safe_score,
        "badges": badges[:4],
    }


def evaluate_thumbnail_rubric_0_100(
    source: str | bytes | Image.Image,
    title: str = "",
    thumb_text: str = "",
    pattern_key: str = "curiosity_gap",
    has_stakes: bool = False,
    badge_top: str = "",
) -> dict:
    """Evaluate a thumbnail 1-100 across the 5 YouTube CTR criteria (168x94 mobile test included)."""
    base_tel = analyze_thumbnail_image_pixels(source)
    try:
        if isinstance(source, Image.Image):
            im = source.convert("RGB")
        elif isinstance(source, (bytes, bytearray)):
            im = Image.open(io.BytesIO(source)).convert("RGB")
        else:
            im = Image.open(str(source)).convert("RGB")
    except Exception:
        im = None

    words = [w for w in re.findall(r"[^\s]+", str(thumb_text or "").strip()) if w]
    w_cnt = len(words)
    title_toks = _norm_tokens(title)
    thumb_toks = _norm_tokens(thumb_text)
    overlap_ratio = (len(thumb_toks & title_toks) / max(1, len(thumb_toks))) if thumb_toks else 0.0

    # Criterion 1: Test del 10% (lectura en 1s a 168x94 en celular) -> max 25
    mobile_edge_ok = 72
    flat_red_penalty = 0
    if im is not None:
        m_im = im.resize((168, 94), Image.Resampling.LANCZOS)
        m_arr = np.asarray(m_im, dtype=np.float32)
        m_lum = 0.299 * m_arr[:, :, 0] + 0.587 * m_arr[:, :, 1] + 0.114 * m_arr[:, :, 2]
        mp10, mp90 = np.percentile(m_lum, [10, 90])
        m_gx = np.abs(np.diff(m_lum, axis=1))
        m_gy = np.abs(np.diff(m_lum, axis=0))
        m_edge = float(np.mean(m_gx[:93, :] + m_gy[:, :167]))
        mobile_edge_ok = int(max(35, min(100, round((mp90 - mp10) * 0.36 + m_edge * 2.2))))
        # Penalizar exceso de rojo plano puro que se funde con UI de YouTube
        r_ch, g_ch, b_ch = m_arr[:, :, 0], m_arr[:, :, 1], m_arr[:, :, 2]
        flat_red_ratio = float(np.mean((r_ch > 175) & (g_ch < 65) & (b_ch < 65)))
        if flat_red_ratio > 0.24:
            flat_red_penalty = min(8, int(round((flat_red_ratio - 0.24) * 28)))

    readability_mult = 1.0 if w_cnt <= 3 else (0.88 if w_cnt == 4 else 0.62)
    pts_test10 = max(4, min(25, int(round((mobile_edge_ok / 100.0) * 25.0 * readability_mult))))

    # Criterion 2: Foco y Jerarquía Visual (1 protagonista, <=3 elementos, fondo limpio) -> max 18
    clean_bg_bonus = 1.0 if 24.0 <= float(base_tel["dark_pct"]) <= 84.0 else 0.78
    asym = float(base_tel.get("focal_asymmetry") or 65) / 100.0
    pts_foco = max(4, min(18, int(round((0.58 * asym + 0.42 * clean_bg_bonus) * 18.0))))

    # Criterion 3: Contraste y Color (separación sujeto/fondo sin rojo plano UI) -> max 17
    c_mix = 0.58 * (float(base_tel["contrast_score"]) / 100.0) + 0.42 * (float(base_tel["color_pop_score"]) / 100.0)
    pts_contraste = max(3, min(17, int(round(c_mix * 17.0)) - flat_red_penalty))

    # Criterion 4: Sinergia con Título, <= 4 palabras y Esquina Reloj Limpia -> max 15
    if w_cnt == 0:
        w_pts = 5  # minimalismo de autoridad puro
    elif 1 <= w_cnt <= 3:
        w_pts = 7
    elif w_cnt == 4:
        w_pts = 5
    else:
        w_pts = 2
    no_dup_pts = 4 if (w_cnt == 0 or overlap_ratio < 0.65) else 1
    br_pts = 4 if base_tel.get("corner_br_safe", True) else 1
    pts_sinergia = max(3, min(15, w_pts + no_dup_pts + br_pts))

    # Criterion 5: Carga Emocional / Curiosidad (tensión, contraste o pregunta) -> max 25
    pk = str(pattern_key or "").lower()
    pat_base = {
        "before_after": 12,
        "split_contrast": 12,
        "emotional_stakes": 12,
        "alarm_badge": 11,
        "curiosity_gap": 12,
        "spotlight": 11,
        "authority_minimal": 10,
        "cinema_minimal": 10,
    }.get(pk, 10)
    stakes_bonus = 4 if (has_stakes or re.search(r"\d", f"{thumb_text} {badge_top}")) else 2
    gap_bonus = 4 if (w_cnt == 0 or (1 <= w_cnt <= 4 and overlap_ratio < 0.65)) else 1
    dramatic_light = 5 if float(base_tel["contrast_score"]) >= 70 and float(base_tel["highlight_pct"]) >= 4.0 else 3
    pts_emocion = max(6, min(25, pat_base + stakes_bonus + gap_bonus + dramatic_light))

    total = max(1, min(100, pts_test10 + pts_foco + pts_contraste + pts_sinergia + pts_emocion))
    return {
        "score_1_100": total,
        "mobile_readability": mobile_edge_ok,
        "flat_red_penalty": flat_red_penalty,
        "word_count": w_cnt,
        "title_overlap_pct": int(round(overlap_ratio * 100)),
        "rubric": [
            {"key": "test_10", "label": "Test del 10% (móvil 168×94)", "weight": "Muy alto", "score": pts_test10, "max": 25},
            {"key": "emocion", "label": "Carga Emocional / Curiosidad", "weight": "Muy alto", "score": pts_emocion, "max": 25},
            {"key": "foco", "label": "Foco y Jerarquía (<=3 elem.)", "weight": "Alto", "score": pts_foco, "max": 18},
            {"key": "contraste", "label": "Contraste y Color", "weight": "Alto", "score": pts_contraste, "max": 17},
            {"key": "sinergia", "label": "Sinergia Título + Zona Reloj", "weight": "Medio-alto", "score": pts_sinergia, "max": 15},
        ],
        "telemetry": base_tel,
    }


def latest_generated_thumb_telemetry(filename: str | None = None) -> dict | None:
    """Inspect a specific (or latest) generated PNG in SEO_THUMBS_DIR for live pixel scoring."""
    if not os.path.isdir(SEO_THUMBS_DIR):
        return None
    if filename:
        safe = os.path.basename(str(filename))
        cand = os.path.realpath(os.path.join(SEO_THUMBS_DIR, safe))
        base = os.path.realpath(SEO_THUMBS_DIR)
        if os.path.commonpath([base, cand]) == base and os.path.isfile(cand):
            tel = analyze_thumbnail_image_pixels(cand)
            tel["filename"] = safe
            return tel
    pngs = [
        os.path.join(SEO_THUMBS_DIR, f)
        for f in os.listdir(SEO_THUMBS_DIR)
        if f.lower().endswith(".png")
    ]
    if not pngs:
        return None
    latest = max(pngs, key=os.path.getmtime)
    tel = analyze_thumbnail_image_pixels(latest)
    tel["filename"] = os.path.basename(latest)
    return tel


def _batch_analyze_thumbnails_pixels(videos: list[dict], max_items: int = 10) -> tuple[dict[str, dict], dict[str, bytes]]:
    """Download top competitor thumbnails in parallel and measure empirical pixel telemetry."""
    targets = [v for v in videos[:max_items] if v.get("thumbnail") and v.get("video_id")]
    tel_map: dict[str, dict] = {}
    bytes_map: dict[str, bytes] = {}
    if not targets:
        return tel_map, bytes_map

    def _job(v: dict):
        raw = _download_thumb_bytes(v["thumbnail"])
        if not raw:
            return v["video_id"], None, None
        return v["video_id"], analyze_thumbnail_image_pixels(raw), raw

    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_job, v) for v in targets]
        for fut in as_completed(futs):
            try:
                vid, tel, raw = fut.result()
                if tel and raw:
                    tel_map[vid] = tel
                    bytes_map[vid] = raw
            except Exception:
                continue
    return tel_map, bytes_map


def _detect_title_formula(title: str) -> str:
    low = str(title or "").lower()
    if any(k in low for k in ("por qué", "por que", "why", "razón")):
        return "Pregunta de Mecanismo Oculto"
    if any(k in low for k in ("no ", "nunca", "dejá", "deja", "error", "trampa", "mentira", "stop")):
        return "Contradicción / Ruptura de Creencia"
    if re.search(r"\b\d+\b", low):
        return "Promesa Cuantificada / Protocolo"
    if any(k in low for k in ("cómo", "como", "how")):
        return "Guía Accionable de Cambio"
    return "Diagnóstico Emocional Directo"


def _describe_attention_from_pixels(tel: dict | None, title: str) -> str:
    if not tel:
        return "Composición limpia enfocada en tema principal."
    parts = []
    if tel["contrast_score"] >= 75:
        parts.append(f"contraste fuerte ({tel['contrast_score']}/100)")
    if tel["dark_pct"] >= 35:
        parts.append(f"fondo oscuro ({int(round(tel['dark_pct']))}%) que despega sujeto/texto")
    if tel["color_pop_score"] >= 65:
        parts.append(f"acento saturado ({tel['color_pop_score']}/100) que corta el scroll")
    if tel["focal_asymmetry"] >= 70:
        parts.append("regla de tercios clara (sujeto vs texto)")
    if not parts:
        parts.append("jerarquía visual simple en 1 vistazo")
    return ", ".join(parts[:3]).capitalize() + f" · Fórmula: {_detect_title_formula(title)}"


_GEMINI_VISION_MODELS = (
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
)


def _call_gemini_json(parts, temperature: float = 0.3, timeout_ms: int = 26_000) -> dict | None:
    """Resilient multimodal/text Gemini JSON call across verified active models."""
    env = youtube_oauth._read_env()
    gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    if not gk:
        return None
    try:
        from google import genai
        from google.genai import types
    except Exception:
        return None

    client = genai.Client(api_key=gk, http_options=types.HttpOptions(timeout=timeout_ms))
    for model_name in _GEMINI_VISION_MODELS:
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=parts,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=temperature,
                ),
            )
            raw_txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip())
            parsed = json.loads(raw_txt)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            continue
    return None


def _deep_analyze_thumbnails_visual(
    competitors: list[dict],
    topic: str,
    channel_profile: dict,
) -> dict:
    """Analyze real competitor thumbnail pixels + Gemini Multimodal Vision to learn WHAT captures clicks and HOW."""
    tel_map, bytes_map = _batch_analyze_thumbnails_pixels(competitors, max_items=10)
    for v in competitors:
        vid = v.get("video_id", "")
        tel = tel_map.get(vid)
        if tel:
            v["visual_telemetry"] = tel
            v["attention_how"] = _describe_attention_from_pixels(tel, v.get("title", ""))
        v["title_formula"] = _detect_title_formula(v.get("title", ""))

    tels = list(tel_map.values())
    avg_contrast = round(sum(t["contrast_score"] for t in tels) / len(tels)) if tels else 78
    avg_color = round(sum(t["color_pop_score"] for t in tels) / len(tels)) if tels else 68
    avg_dark = round(sum(t["dark_pct"] for t in tels) / len(tels), 1) if tels else 48.0
    avg_vis = round(sum(t["visual_score"] for t in tels) / len(tels)) if tels else 74

    fallback = {
        "analyzed_count": len(tels),
        "metrics_benchmark": {
            "avg_visual_score": avg_vis,
            "avg_contrast": avg_contrast,
            "avg_color_pop": avg_color,
            "avg_dark_pct": avg_dark,
        },
        "visual_style_recommended": "spotlight" if avg_dark >= 35 else "split_contrast",
        "paleta_ganadora": "Negro abisal (#070A0F) + Amarillo Eléctrico (#FFD60A) o Verde Menta (#00F5D4)",
        "como_llaman_atencion": [
            f"Separación sujeto-fondo brutal: los líderes promedian {avg_contrast}/100 de contraste lumínico.",
            f"Fondo oscuro dominante ({avg_dark:.0f}% del encuadre) para que 2–3 palabras y el rostro brillen en celular.",
            "Complementariedad con el título: la miniatura muestra el síntoma o contraste ('NO ES PEREZA'), nunca repite el título.",
            "Punto focal asimétrico (tercio derecho rostro/emoción, tercio izquierdo bloque de impacto + esquina reloj limpia).",
        ],
        "errores_evitar": [
            "Evitar más de 4 palabras en miniatura o tipografías finas ilegibles en miniatura móvil.",
            "No tapar la esquina inferior derecha donde YouTube coloca la duración del video.",
        ],
        "per_video_insights": [
            {
                "video_id": v["video_id"],
                "title": v["title"][:60],
                "visual_score": (v.get("visual_telemetry") or {}).get("visual_score", 70),
                "how": v.get("attention_how") or "Foco central de alto contraste.",
            }
            for v in competitors[:5]
        ],
    }

    env = youtube_oauth._read_env()
    gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    top_with_bytes = [v for v in competitors if v.get("video_id") in bytes_map][:4]
    if not gk or not top_with_bytes:
        return fallback

    try:
        from google import genai
        from google.genai import types

        lines = []
        parts: list = []
        for idx, v in enumerate(top_with_bytes, 1):
            tel = tel_map.get(v["video_id"], {})
            lines.append(
                f"Imagen {idx}: «{v['title']}» | {v['views']:,} vistas | {v['views_por_hora']} VPH | "
                f"contraste {tel.get('contrast_score', 70)}/100 | oscuro {tel.get('dark_pct', 40)}%"
            )
            parts.append(types.Part.from_bytes(data=bytes_map[v["video_id"]], mime_type="image/jpeg"))

        prompt = (
            f"Sos Director de Arte y Psicólogo de CTR en YouTube (nicho EXCLUSIVO: disciplina, neurociencia y hábitos; canal @ReiniciaHoy).\n"
            f"TEMA OBJETIVO: «{topic}».\n"
            "Acabo de adjuntar miniaturas reales de psicología/hábitos con alto VPH:\n"
            + "\n".join(lines)
            + "\n\nAnalizá los PRINCIPIOS DE COMPOSICIÓN Y PSICOLOGÍA VISUAL (ignorá si hubiera objetos ajenos al nicho; PROHIBIDO proponer muñecos asesinos, armas, sangre, terror o ciencia ficción absurda).\n"
            "Evaluá usando las 5 reglas profesionales de CTR:\n"
            "1) Test del 10% (legibilidad instantánea a 168×94 px)\n"
            "2) Foco y jerarquía (1 protagonista, <=3 elementos, fondo limpio)\n"
            "3) Contraste y separación de color (evitar rojo plano)\n"
            "4) Sinergia con título (<=3 palabras de brecha de curiosidad, esquina inf. derecha libre)\n"
            "5) Carga emocional / stakes visibles\n\n"
            "Devolvé SOLO JSON válido:\n"
            '{"visual_style_recommended":"curiosity_gap","paleta_ganadora":"","como_llaman_atencion":[""],"errores_evitar":[""],"per_video_insights":[{"idx":1,"how":""}]}'
        )
        parts.append(prompt)
        parsed = _call_gemini_json(parts, temperature=0.25, timeout_ms=24_000)
        if isinstance(parsed, dict) and parsed.get("como_llaman_atencion"):
            style_rec = str(parsed.get("visual_style_recommended") or "curiosity_gap").strip().lower()
            if style_rec not in _VISUAL_STYLES:
                style_rec = fallback["visual_style_recommended"]
            pvi_raw = {int(x.get("idx", 0)): str(x.get("how") or "").strip() for x in (parsed.get("per_video_insights") or []) if isinstance(x, dict)}
            per_v = []
            for idx, v in enumerate(top_with_bytes, 1):
                ai_how = pvi_raw.get(idx)
                if ai_how:
                    v["attention_how"] = ai_how
                per_v.append({
                    "video_id": v["video_id"],
                    "title": v["title"][:60],
                    "visual_score": (v.get("visual_telemetry") or {}).get("visual_score", 72),
                    "how": ai_how or v.get("attention_how") or "",
                })
            # Sanitize any off-niche horror leak
            _bad_vis = re.compile(r"muñeco|asesino|cuchillo|sangre|terror|horror|killer|doll|zombie", re.I)
            clean_tactics = [str(x).strip() for x in parsed["como_llaman_atencion"] if str(x).strip() and not _bad_vis.search(str(x))][:5]
            if not clean_tactics:
                clean_tactics = fallback["como_llaman_atencion"]
            vr_out = {
                "analyzed_count": len(tels),
                "multimodal_vision_used": True,
                "metrics_benchmark": fallback["metrics_benchmark"],
                "visual_style_recommended": style_rec,
                "paleta_ganadora": str(parsed.get("paleta_ganadora") or fallback["paleta_ganadora"])[:140],
                "como_llaman_atencion": clean_tactics,
                "errores_evitar": [str(x).strip() for x in (parsed.get("errores_evitar") or fallback["errores_evitar"]) if str(x).strip()][:3],
                "per_video_insights": per_v,
            }
            clone_bp = build_thumbnail_clone_prompt(
                topic=topic,
                source_video=top_with_bytes[0],
                source_bytes=bytes_map.get(top_with_bytes[0]["video_id"]),
                visual_research=vr_out,
                character="EL_HOY",
            )
            vr_out.update({
                "master_flow_prompt": clone_bp["flow_prompt_en"],
                "clone_summary_es": clone_bp["clone_summary_es"],
                "clone_source_title": top_with_bytes[0].get("title", ""),
            })
            return vr_out
    except Exception:
        pass
    clone_fb = build_thumbnail_clone_prompt(
        topic=topic,
        source_video=competitors[0] if competitors else None,
        visual_research=fallback,
        character="EL_HOY",
    )
    fallback.update({
        "master_flow_prompt": clone_fb["flow_prompt_en"],
        "clone_summary_es": clone_fb["clone_summary_es"],
        "clone_source_title": (competitors[0].get("title", "") if competitors else ""),
    })
    return fallback


def _load_char_prompt_en(char_id: str) -> str:
    personaje_db = _read_json(os.path.join(D, "brand_core", "personaje.json"), {}).get("personajes", {})
    defaults = {
        "EL_AHORA": "Stylized 3D CGI animation character, matte yellow skin (#FFD60A), wearing a dark charcoal gray hoodie with subtle tired under-eye circles, anxious overwhelmed expression",
        "EL_MANANA": "Stylized 3D CGI animation character, matte violet-purple skin (#9D4EDD), wearing a relaxed dark slate sweater, charismatic persuasive smirk",
        "EL_HOY": "Stylized 3D CGI animation character, matte mint-teal skin (#00F5D4), wearing a fitted black crew-neck t-shirt, calm sharp determined expression",
    }
    return str((personaje_db.get(char_id) or {}).get("prompt_en") or defaults.get(char_id, defaults["EL_HOY"])).strip()


def build_thumbnail_clone_prompt(
    topic: str,
    source_video: dict | None = None,
    source_bytes: bytes | None = None,
    visual_research: dict | None = None,
    character: str = "EL_HOY",
    accent: str = "auto",
    thumb_text: str = "",
    badge_top: str = "",
) -> dict:
    """Create a deep studio prompt for Google Flow (:5050) cloning a winner's layout into Reinicia's 3D world."""
    char_id = character.upper() if character.upper() in _CHAR_STYLES else "EL_HOY"
    c_meta = _CHAR_STYLES[char_id]
    char_lock = _load_char_prompt_en(char_id)
    src = source_video or {}
    src_title = str(src.get("title") or "").strip()
    vr = visual_research or {}
    tactics = "; ".join((vr.get("como_llaman_atencion") or [])[:3])

    flow_prompt_fallback = (
        f"{char_lock}. High-CTR 16:9 YouTube thumbnail scene for topic '{topic or src_title or 'discipline and focus'}'. "
        f"Composition cloned for maximum scroll-stop attention: character positioned sharply on the right third with intense eye contact "
        f"and expressive body language, dramatic chiaroscuro rim lighting in {c_meta['hex']} over an atmospheric dark #070A0F desk/studio background, "
        f"subtle glowing visual metaphor (clock at 11:47 PM or neural light particles), deep clean dark negative space across the left 48% for bold typography. "
        "3D CGI feature render quality, shallow depth of field, full dark clothing always, NO text in image, NO letters, NO watermarks, 16:9 widescreen."
    )
    clone_summary_fallback = (
        f"Adaptando composición CTR de alto contraste ({c_meta['name']}): encuadre derecho de impacto con luz de borde {c_meta['hex']} "
        f"y tercio izquierdo oscuro despejado para texto gigante."
    )
    if src_title:
        clone_summary_fallback = f"Clonando estructura visual de «{src_title[:58]}» transformada a {c_meta['name']}: " + clone_summary_fallback

    raw_bytes = source_bytes
    if not raw_bytes and src.get("thumbnail"):
        raw_bytes = _download_thumb_bytes(src["thumbnail"])

    env = youtube_oauth._read_env()
    gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    if not gk:
        return {
            "flow_prompt_en": flow_prompt_fallback,
            "clone_summary_es": clone_summary_fallback,
            "character": char_id,
            "thumb_text": thumb_text or "NO ES PEREZA",
            "badge_top": badge_top or "11:47 PM",
            "accent": accent,
            "visual_style": vr.get("visual_style_recommended") or "spotlight",
        }

    try:
        from google import genai
        from google.genai import types

        parts: list = []
        if raw_bytes:
            parts.append(types.Part.from_bytes(data=raw_bytes, mime_type="image/jpeg"))
        prompt = (
            "Sos Director de Arte de Clonación Fiel de Miniaturas para Google Flow (Nano Banana 2.1) en Reinicia (@ReiniciaHoy).\n"
            f"TEMA DEL VIDEO REINICIA: «{topic or 'disciplina y neurociencia'}».\n"
            + (f"MINIATURA ORIGINAL A REPLICAR FIELMENTE (CAMBIANDO SOLO EL PERSONAJE): «{src_title}» ({src.get('views', 0):,} vistas)\n" if src_title else "")
            + f"PERSONAJE REINICIA QUE REEMPLAZA AL ORIGINAL ({char_id}): {char_lock}\n\n"
            "MISIÓN EXACTA (CLONAR LA ORIGINAL CAMBIANDO SOLO EL PERSONAJE):\n"
            "- Describí con precisión fotográfica TODO lo que ves en la miniatura original adjunta: el mismo fondo, escenario, colores exactos, iluminación, ángulo de cámara, encuadre, objetos/props y pose/expresión.\n"
            "- Reemplazá ÚNICAMENTE a la persona/sujeto original por EL PERSONAJE REINICIA elegido manteniendo exactamente la misma pose, ubicación, escala y emoción facial.\n"
            "- Eliminá cualquier texto, logo o marca de agua de la miniatura original para dejar el lienzo 16:9 limpio (el texto en español se agrega aparte si el usuario quiere).\n"
            "- PROHIBIDO inventar monstruos, armas, sangre o terror; prohibido torso desnudo.\n"
            "- Redactá `flow_prompt_en` en INGLÉS ultra descriptivo (70–105 palabras) fiel 1:1 al escenario original con el personaje cambiado, cerrando con: `full dark clothing, no text in image, no letters, no watermarks, 16:9 widescreen`.\n"
            "- Devolvé también `clone_summary_es` (1 línea describiendo la escena original replicada con tu personaje), `thumb_text` (0–3 palabras en español equivalentes al texto original o vacío si no lleva), `badge_top` (<=12 chars o vacío), `accent` (yellow|teal|violet|red) y `visual_style` (before_after|emotional_stakes|curiosity_gap|authority_minimal).\n"
            'Devolvé SOLO JSON válido: {"flow_prompt_en":"","clone_summary_es":"","thumb_text":"","badge_top":"","accent":"yellow","visual_style":"curiosity_gap"}'
        )
        parts.append(prompt)
        parsed = _call_gemini_json(parts, temperature=0.32, timeout_ms=24_000)
        if isinstance(parsed, dict) and parsed.get("flow_prompt_en"):
            fp = str(parsed["flow_prompt_en"]).strip()
            fp = re.sub(r"\b(killer|doll|knife|blood|horror|gore|zombie|weapon|monster|chucky)\b", "", fp, flags=re.I).strip()
            if "no text" not in fp.lower():
                fp += ", no text in image, no letters, no watermarks, 16:9 widescreen"
            ac = str(parsed.get("accent") or accent or "auto").lower()
            vs = str(parsed.get("visual_style") or "spotlight").lower()
            return {
                "flow_prompt_en": fp,
                "clone_summary_es": str(parsed.get("clone_summary_es") or clone_summary_fallback).strip(),
                "character": char_id,
                "thumb_text": str(thumb_text or parsed.get("thumb_text") or "NO ES PEREZA").strip().upper()[:36],
                "badge_top": str(badge_top or parsed.get("badge_top") or "").strip().upper()[:18],
                "accent": ac if ac in _ACCENT_RGB else "auto",
                "visual_style": vs if vs in _VISUAL_STYLES else "spotlight",
            }
    except Exception:
        pass
    return {
        "flow_prompt_en": flow_prompt_fallback,
        "clone_summary_es": clone_summary_fallback,
        "character": char_id,
        "thumb_text": thumb_text or "NO ES PEREZA",
        "badge_top": badge_top or "11:47 PM",
        "accent": accent,
        "visual_style": vr.get("visual_style_recommended") or "spotlight",
    }


# -------------------- Live Spanish Competitors, Windows & Real Tags --------------------

def _fetch_live_seo_competitors(topic: str, autocomplete: list[str], channel_profile: dict) -> tuple[list[dict], list[str]]:
    """Gather & OAuth-hydrate live Spanish YouTube competitors faithfully matched to the user's topic."""
    t_tokens = _core_topic_tokens(topic)
    short_kw = " ".join(t_tokens[:4]) or topic
    q_list = [
        topic,
        f"{short_kw} psicología",
        f"{short_kw} explicación",
    ]
    for s in autocomplete[:2]:
        if s.lower() != topic.lower() and not any(ex in s.lower() for ex in _EXCLUDED_DOMAINS):
            q_list.append(s)

    sp_rel_med = _make_sp(sort_view=False, upload_date=5, duration=3)
    sp_views_med = _make_sp(sort_view=True, upload_date=5, duration=3)
    sp_rel_any = _make_sp(sort_view=False, upload_date=None, duration=None)

    raw_ids: list[str] = []
    seen_ids: set[str] = set()
    for idx, q in enumerate(q_list):
        sps = (sp_views_med, sp_rel_any) if idx == 0 else (sp_rel_med, sp_views_med)
        for sp in sps:
            for vid in _yt_web_video_ids(q, sp=sp):
                if vid not in seen_ids:
                    seen_ids.add(vid)
                    raw_ids.append(vid)

    competitors, errores = _hydrate_yt_videos_oauth(
        raw_ids[:65],
        channel_profile=channel_profile,
        allow_english=False,
        min_views=0,
        enforce_niche=True,
        topic_tokens=t_tokens,
    )
    if len(competitors) < 4 and not t_tokens:
        dna_angles = (channel_profile.get("niche_dna") or {}).get("search_angles") or [
            "neurociencia procrastinación y dopamina explicación",
            "hábitos disciplina cerebro psicología",
        ]
        extra_ids = []
        for aq in dna_angles[:2]:
            for vid in _yt_web_video_ids(aq, sp=sp_views_med):
                if vid not in seen_ids:
                    seen_ids.add(vid)
                    extra_ids.append(vid)
        if extra_ids:
            more, e2 = _hydrate_yt_videos_oauth(
                extra_ids[:40], channel_profile=channel_profile, allow_english=False, min_views=0, enforce_niche=True
            )
            competitors.extend(more)
            errores.extend(e2)
    if not raw_ids and not competitors:
        return [], ["YouTube no devolvió resultados del nicho para esta búsqueda."]

    competitors.sort(key=lambda x: (int(x.get("niche_fit") or 0), float(x.get("views_por_hora") or 0), int(x.get("views") or 0)), reverse=True)
    return competitors[:28], errores


def _compute_upload_windows(competitors: list[dict], channel_profile: dict) -> dict:
    """Compute data-backed ART (UTC-3) upload days and 2h windows from real winning video timestamps."""
    hour_buckets: dict[int, list[float]] = {h: [] for h in range(0, 24, 2)}
    day_buckets: dict[str, list[float]] = {d: [] for d in _WEEKDAYS_ES}

    for v in competitors:
        h = int(v.get("hour_art", 18))
        b = (h // 2) * 2
        day = str(v.get("weekday_art") or "Jueves")
        w_score = math.sqrt(max(1.0, float(v.get("views_por_hora") or 1.0))) + 0.15 * math.sqrt(max(1.0, float(v.get("views") or 1.0)))
        hour_buckets[b].append(w_score)
        if day in day_buckets:
            day_buckets[day].append(w_score)

    hour_rows = []
    for b in range(0, 24, 2):
        vals = hour_buckets[b]
        avg_w = (sum(vals) / len(vals)) if vals else 0.0
        weighted = avg_w * (1.0 + 0.12 * min(6, len(vals)))
        hour_rows.append({
            "hour_start": b,
            "slot": f"{b:02d}:00–{(b + 2) % 24:02d}:00 ART",
            "recommended_hour": f"{(b + 1) % 24:02d}:00",
            "videos_count": len(vals),
            "raw_score": weighted,
        })

    max_h_score = max((r["raw_score"] for r in hour_rows), default=1.0) or 1.0
    for r in hour_rows:
        r["score_pct"] = int(round((r["raw_score"] / max_h_score) * 100)) if r["videos_count"] else 15
    hour_rows_sorted = sorted(hour_rows, key=lambda x: (x["raw_score"], x["videos_count"]), reverse=True)

    day_rows = []
    for d in _WEEKDAYS_ES:
        vals = day_buckets[d]
        avg_w = (sum(vals) / len(vals)) if vals else 0.0
        weighted = avg_w * (1.0 + 0.12 * min(5, len(vals)))
        day_rows.append({"day": d, "videos_count": len(vals), "raw_score": weighted})

    max_d_score = max((r["raw_score"] for r in day_rows), default=1.0) or 1.0
    for r in day_rows:
        r["score_pct"] = int(round((r["raw_score"] / max_d_score) * 100)) if r["videos_count"] else 20
    day_rows_sorted = sorted(day_rows, key=lambda x: (x["raw_score"], x["videos_count"]), reverse=True)

    best_hour = hour_rows_sorted[0] if hour_rows_sorted and hour_rows_sorted[0]["raw_score"] > 0 else {
        "slot": "18:00–20:00 ART", "recommended_hour": "19:00", "videos_count": 0, "score_pct": 85
    }
    best_day = day_rows_sorted[0] if day_rows_sorted and day_rows_sorted[0]["raw_score"] > 0 else {
        "day": "Jueves", "videos_count": 0, "score_pct": 85
    }
    subs = int(channel_profile.get("subscribers") or 0)
    return {
        "timezone": "ART (UTC-3 · Argentina / LatAm Sur)",
        "best_day": best_day["day"],
        "best_hour_slot": best_hour["slot"],
        "recommended_hour_24h": best_hour["recommended_hour"],
        "sample_size": len(competitors),
        "top_slots": hour_rows_sorted[:6],
        "top_days": day_rows_sorted[:7],
        "own_channel_note": f"Canal Reinicia ({subs} subs): publicar 30–60 min antes de las {best_hour['slot'].split('–')[0]} captura el pico sin saturación.",
    }


def _is_valid_niche_tag(tag_str: str) -> bool:
    t = re.sub(r"\s+", " ", str(tag_str or "")).strip()
    if not (2 <= len(t) <= 45) or t.startswith("#"):
        return False
    if _NON_LATIN_SCRIPT_RE.search(t) or not _VALID_LATIN_TAG_RE.match(t):
        return False
    low = t.lower()
    if any(ex in low for ex in _EXCLUDED_DOMAINS):
        return False
    if any(n in low for n in _AUTO_NOISE):
        return False
    return True


def _extract_real_tags(competitors: list[dict], autocomplete: list[str], topic: str, channel_profile: dict) -> dict:
    """Aggregate real niche-vetted snippet.tags from top competitors + autocomplete <= 485 chars."""
    weights: Counter[str] = Counter()
    freq: Counter[str] = Counter()
    canon: dict[str, str] = {}

    for v in competitors[:24]:
        v_weight = max(1.0, math.log10(max(100, int(v.get("views") or 100))))
        for tag in v.get("tags") or []:
            t = re.sub(r"\s+", " ", tag).strip()
            low = t.lower()
            if _is_valid_niche_tag(t):
                canon.setdefault(low, t)
                weights[low] += v_weight
                freq[low] += 1

    for idx, sug in enumerate(autocomplete):
        low = sug.lower()
        if _is_valid_niche_tag(sug):
            canon.setdefault(low, sug)
            weights[low] += max(2.0, 5.0 - idx * 0.25)

    for ch_tag in (channel_profile.get("top_tags") or [])[:8]:
        t = str(ch_tag).strip()
        low = t.lower()
        if _is_valid_niche_tag(t):
            canon.setdefault(low, t)
            weights[low] += 1.8

    ranked_lows = [k for k, _ in weights.most_common(45)]
    if topic.strip():
        t_low = topic.strip().lower()
        if t_low not in ranked_lows:
            ranked_lows.insert(0, t_low)
            canon[t_low] = topic.strip()

    selected: list[dict] = []
    selected_strs: list[str] = []
    char_total = 0
    for low in ranked_lows:
        disp = canon[low]
        add_len = len(disp) + (2 if selected_strs else 0)
        if char_total + add_len > 485:
            continue
        selected_strs.append(disp)
        selected.append({
            "tag": disp,
            "competitors_using": int(freq[low]),
            "weight": round(float(weights[low]), 1),
        })
        char_total += add_len
        if len(selected) >= 22:
            break

    return {
        "ranked_tags": selected,
        "tags_csv": ", ".join(selected_strs),
        "tags_list": selected_strs,
        "chars_used": char_total,
        "max_chars": 500,
    }


# -------------------- 1-100 Transparent Packaging & Visual Scorer --------------------

def score_packaging_0_100(
    topic: str,
    title: str,
    thumb_text: str,
    tags_input: str | list[str],
    upload_day: str = "",
    upload_hour: str = "",
    research_data: dict | None = None,
    thumb_visual: dict | None = None,
) -> dict:
    """Compute a data-backed 1-100 SEO, Thumbnail & Timing score from real YouTube + Pixel telemetry."""
    res = research_data or {}
    autocomplete = [str(x).lower() for x in (res.get("autocomplete") or [])]
    competitors = res.get("competitors") or []
    rec_tags = [str(t.get("tag") or t).lower() for t in (res.get("tags_pack", {}).get("ranked_tags") or [])]
    windows = res.get("upload_windows") or {}
    ch_prof = res.get("channel_profile") or youtube_oauth.get_channel_niche_profile(force_refresh=False) or {}
    dna = ch_prof.get("niche_dna") or {}

    title_clean = re.sub(r"\s+", " ", str(title or "").strip())
    title_toks = _norm_tokens(title_clean)
    topic_toks = _norm_tokens(topic)
    niche_toks = _norm_tokens(" ".join(dna.get("must_match_topics") or ["disciplina", "habitos", "psicologia", "neurociencia", "dopamina"]))

    # 1. Demand & Autocomplete + Connected Channel DNA (0..20)
    auto_toks = set()
    for a in autocomplete[:12]:
        auto_toks |= _norm_tokens(a)
    auto_overlap = len(title_toks & auto_toks)
    exact_auto_hit = any(a in title_clean.lower() for a in autocomplete[:8] if len(a) >= 6)
    niche_hit = len(title_toks & niche_toks)
    topic_hit = len(title_toks & topic_toks)
    pts_demand = min(20, (7 if exact_auto_hit else min(5, auto_overlap * 2)) + min(7, topic_hit * 3) + min(6, max(2, niche_hit * 2))) if title_clean else 0

    # 2. Title CTR Strength vs Winning YouTube Outliers (0..25)
    hk = hookscore.score_hook(title_clean) if title_clean else {"score": 0, "motivos": "sin título"}
    t_len = len(title_clean)
    len_pts = 8 if 42 <= t_len <= 68 else (6 if 28 <= t_len <= 80 else (2 if t_len > 0 else 0))
    hk_pts = round((int(hk.get("score") or 0) / 100.0) * 12)
    lead_toks = _norm_tokens(title_clean[:36])
    front_kw = 3 if (lead_toks & (topic_toks | auto_toks | niche_toks)) else 0
    winner_formulas = {_detect_title_formula(c.get("title", "")) for c in competitors[:6]}
    formula_bonus = 2 if _detect_title_formula(title_clean) in winner_formulas else 1
    pts_title = min(25, len_pts + hk_pts + front_kw + formula_bonus) if title_clean else 0

    # 3. Live YouTube Market Opportunity & Velocity (0..20)
    if competitors:
        vphs = sorted(float(v.get("views_por_hora") or 0) for v in competitors)
        med_vph = vphs[len(vphs) // 2]
        top_views = max(int(v.get("views") or 0) for v in competitors)
        outliers_100k = sum(1 for v in competitors if int(v.get("views") or 0) >= 100_000)
        pts_market = min(
            20,
            int(min(8, math.log10(max(10, med_vph + 1)) * 3.0))
            + (6 if top_views >= 500_000 else (4 if top_views >= 100_000 else 2))
            + min(6, outliers_100k * 2),
        )
    else:
        pts_market = 8

    # 4. Thumbnail CTR Punch + Real Pixel Telemetry Audit (0..20)
    thumb_words = [w for w in re.findall(r"[^\s]+", str(thumb_text or "").strip()) if w]
    tw_cnt = len(thumb_words)
    thumb_word_pts = 7 if 1 <= tw_cnt <= 4 else (4 if tw_cnt <= 6 else 1)
    thumb_toks = _norm_tokens(thumb_text)
    overlap_ratio = (len(thumb_toks & title_toks) / max(1, len(thumb_toks))) if thumb_toks else 0.0
    comp_pts = 4 if (tw_cnt >= 1 and overlap_ratio < 0.75) else (1 if tw_cnt >= 1 else 0)

    active_vis = thumb_visual or res.get("generated_thumb_telemetry")
    if isinstance(active_vis, dict) and active_vis.get("visual_score"):
        vs = int(active_vis["visual_score"])
        pixel_pts = min(9, int(round((vs / 100.0) * 9)))
        thumb_detail = f"{tw_cnt} pal. · PNG real {vs}/100 (contraste {active_vis.get('contrast_score', '-')}%)"
    else:
        pixel_pts = 5  # Baseline until PNG is generated & pixel-audited
        thumb_detail = f"{tw_cnt} pal. mini · generá PNG para auditoría de píxeles"
    pts_thumb = min(20, thumb_word_pts + comp_pts + pixel_pts)

    # 5. Real OAuth Tags + Peak ART Schedule Match (0..15)
    if isinstance(tags_input, list):
        tags_list = [str(x).strip() for x in tags_input if str(x).strip()]
    else:
        tags_list = [x.strip() for x in str(tags_input or "").split(",") if x.strip()]
    tags_low = [t.lower() for t in tags_list]
    tags_chars = len(", ".join(tags_list))
    comp_hits = sum(1 for tl in tags_low if tl in rec_tags or any(rt in tl or tl in rt for rt in rec_tags[:15]))
    tags_pts = min(
        10,
        min(5, comp_hits)
        + (3 if 220 <= tags_chars <= 500 else (2 if tags_chars >= 90 else 0))
        + (2 if len(tags_list) >= 8 else (1 if len(tags_list) >= 4 else 0)),
    )
    top_hours = [str(s.get("recommended_hour") or "")[:2] for s in (windows.get("top_slots") or [])[:2]]
    top_days = [str(d.get("day") or "").lower() for d in (windows.get("top_days") or [])[:3]]
    sel_h = str(upload_hour or "").strip()[:2]
    sel_d = str(upload_day or "").strip().lower()
    sched_pts = (3 if sel_h and sel_h in top_hours else (1 if sel_h else 2)) + (2 if sel_d and sel_d in top_days else 1)
    pts_tags_sched = min(15, tags_pts + sched_pts)

    total = max(1, min(100, pts_demand + pts_title + pts_market + pts_thumb + pts_tags_sched))
    verdict = (
        "EXCELENTE (Listo para YouTube)" if total >= 82
        else ("FUERTE (Alto potencial)" if total >= 68
              else ("MEJORABLE (Ajustá puntos)" if total >= 50 else "DÉBIL (Necesita empaque nuevo)"))
    )

    tips: list[str] = []
    if len(title_clean) < 35 or len(title_clean) > 70:
        tips.append("Mantené el título entre 42 y 68 caracteres para evitar recortes en el feed móvil.")
    if front_kw == 0:
        tips.append(f"Colocá la palabra clave principal («{topic}») dentro de los primeros 35 caracteres.")
    if tw_cnt == 0 or tw_cnt > 4:
        tips.append("Usá entre 2 y 4 palabras grandes en miniatura sin repetir el título.")
    elif overlap_ratio >= 0.75:
        tips.append("Evitá repetir las mismas palabras del título en la miniatura; creá brecha de curiosidad.")
    if not (isinstance(active_vis, dict) and active_vis.get("visual_score")):
        tips.append("Generá la miniatura 1280×720 para auditar contraste lumínico y color focal real (+4 pts).")
    elif not active_vis.get("corner_br_safe", True):
        tips.append("Despejá la esquina inferior derecha de la miniatura para no chocar con el reloj de duración.")
    if comp_hits < 5 and rec_tags:
        tips.append("Sumá más tags reales de la competencia: " + ", ".join(rec_tags[:5]))
    if sel_h and top_hours and sel_h not in top_hours:
        tips.append(f"Programá en ventana pico ART observada ({windows.get('best_hour_slot', '18:00–20:00 ART')}).")
    if not tips:
        tips.append("Empaque validado al máximo: título CTR, contraste de miniatura auditado, tags reales y horario ART.")

    return {
        "score_total": total,
        "verdict": verdict,
        "breakdown": [
            {"key": "demanda", "label": "Demanda YouTube y ADN Canal", "score": pts_demand, "max": 20, "detail": f"{auto_overlap} coinc. autocomplete + OAuth"},
            {"key": "titulo", "label": "Fuerza CTR del Título", "score": pts_title, "max": 25, "detail": f"{t_len} chars · {hk.get('motivos') or 'revisar gancho'}"},
            {"key": "mercado", "label": "Tracción Viva en YouTube", "score": pts_market, "max": 20, "detail": f"{len(competitors)} videos reales medidos"},
            {"key": "miniatura", "label": "Miniatura (CTR + Auditoría Píxeles)", "score": pts_thumb, "max": 20, "detail": thumb_detail},
            {"key": "tags_horario", "label": "Tags Reales + Horario Pico ART", "score": pts_tags_sched, "max": 15, "detail": f"{len(tags_list)} tags · pico {windows.get('best_hour_slot', '18:00–20:00 ART')}"},
        ],
        "improvements": tips,
    }


# -------------------- Title & Thumbnail 24/7 Radar + Adaptor --------------------

def _load_radar_seen_ids() -> list[str]:
    d = _read_json(SEO_RADAR_SEEN_PATH, {})
    return [str(x) for x in (d.get("seen_ids") or []) if str(x).strip()]


def _save_radar_seen_ids(ids: list[str], batch_inc: int = 0) -> tuple[list[str], int]:
    cur = _read_json(SEO_RADAR_SEEN_PATH, {})
    merged = list(dict.fromkeys([*(cur.get("seen_ids") or []), *ids]))[-450:]
    batch_num = int(cur.get("batch_number") or 1) + (1 if batch_inc else 0)
    os.makedirs(os.path.dirname(SEO_RADAR_SEEN_PATH), exist_ok=True)
    media_tools.atomic_write_json(SEO_RADAR_SEEN_PATH, {"seen_ids": merged, "batch_number": batch_num, "updated_at": datetime.now().isoformat()}, indent=2)
    return merged, batch_num


def get_seo_thumbnail_radar(
    topic: str = "",
    force: bool = False,
    dismiss_ids: list[str] | None = None,
    reset_seen: bool = False,
) -> dict:
    """24/7 Radar specifically for high-CTR Titles & Thumbnails scored 1-100 with visual pixel analysis."""
    clean_q = re.sub(r"\s+", " ", str(topic or "").strip())[:100]
    if reset_seen and os.path.isfile(SEO_RADAR_SEEN_PATH):
        os.remove(SEO_RADAR_SEEN_PATH)

    if dismiss_ids:
        seen_ids, batch_num = _save_radar_seen_ids(dismiss_ids, batch_inc=1)
    else:
        seen_ids = _load_radar_seen_ids()
        batch_num = int((_read_json(SEO_RADAR_SEEN_PATH, {})).get("batch_number") or 1)

    if not force and not dismiss_ids and not reset_seen and not clean_q:
        cached = _read_json(SEO_RADAR_CACHE_PATH, {})
        if isinstance(cached, dict) and cached.get("ok") and cached.get("items"):
            return cached

    channel_profile = youtube_oauth.get_channel_niche_profile(force_refresh=False) or {}
    dna = channel_profile.get("niche_dna") or {}
    angles = dna.get("search_angles") or [
        "neurociencia procrastinación y dopamina explicación",
        "por qué tu cerebro evita empezar hábitos psicología",
        "cómo construir disciplina sin motivación hábitos atómicos",
    ]

    queries_es = [f"{clean_q} psicología hábitos", f"{clean_q} neurociencia cerebro"] if clean_q else angles[:4]
    queries_en = [f"{clean_q} psychology habits brain" if clean_q else "how to stop procrastinating psychology brain science", "dopamine discipline habits self improvement"]

    sp_recent_views = _make_sp(sort_view=True, upload_date=4, duration=3)  # month, 4-20m
    sp_recent_any = _make_sp(sort_view=True, upload_date=4, duration=None)  # month, any >=2m
    sp_year_views = _make_sp(sort_view=True, upload_date=5, duration=3)    # year, 4-20m
    sp_rel = _make_sp(sort_view=False, upload_date=5, duration=None)

    seen_set = set(seen_ids)
    raw_ids: list[str] = []
    seen_raw: set[str] = set()

    # Include vetted recent <90d mega-viral pool IDs (read-only cache) when scanning general niche
    if not clean_q:
        mega_cache = _read_json(os.path.join(D, "work", "mega_viral_pool_cache.json"), {}) or {}
        mega_list = list(mega_cache.get("videos") or [])
        if not mega_list and isinstance(mega_cache.get("buckets"), dict):
            mega_list = list(mega_cache["buckets"].get("__default__") or [])
        unseen_mega = [mv for mv in mega_list if str(mv.get("video_id") or "").strip() not in seen_set]
        # Si ya fueron vistos en tandas previas, rotar los mejores mega-virales para no dejar Rojos en 0
        for mv in (unseen_mega or mega_list)[:8]:
            m_id = str(mv.get("video_id") or "").strip()
            if m_id and m_id not in seen_raw:
                seen_raw.add(m_id)
                raw_ids.append(m_id)

    def _collect(queries, accept_lang: str, sps):
        for q in queries:
            for sp in sps:
                for vid in _yt_web_video_ids(q, sp=sp, accept_lang=accept_lang):
                    if vid not in seen_raw and vid not in seen_set:
                        seen_raw.add(vid)
                        raw_ids.append(vid)
                if len(raw_ids) >= 70:
                    return

    _collect(queries_es, "es-419,es;q=0.9", (sp_recent_any, sp_recent_views, sp_year_views, sp_rel))
    _collect(queries_en, "en-US,en;q=0.9", (sp_recent_any, sp_recent_views, sp_year_views))

    # If user dismissed everything in current queries, wrap around safely cleanly resetting batch
    wrapped_reset = False
    if not raw_ids and seen_set:
        wrapped_reset = True
        if os.path.isfile(SEO_RADAR_SEEN_PATH):
            os.remove(SEO_RADAR_SEEN_PATH)
        seen_set.clear()
        batch_num = 1
        _collect(queries_es[:2], "es-419,es;q=0.9", (sp_year_views, sp_rel))

    items, errors = _hydrate_yt_videos_oauth(
        raw_ids[:75],
        channel_profile=channel_profile,
        allow_english=True,
        min_views=MIN_VIEWS_FLOOR,
        enforce_niche=True,
    )

    # Compute pixel telemetry + 1-100 packaging score on top 16 radar candidates
    items.sort(
        key=lambda v: (1 if v["is_mega_viral"] else 0, 1 if v["language"] == "es" else 0, v["views_por_hora"], v["views"]),
        reverse=True,
    )
    items = items[:16]
    tel_map, _ = _batch_analyze_thumbnails_pixels(items, max_items=16)

    for v in items:
        tel = tel_map.get(v["video_id"]) or {"visual_score": 68, "contrast_score": 70, "color_pop_score": 60, "dark_pct": 40.0, "badges": []}
        v["visual_telemetry"] = tel
        v["title_formula"] = _detect_title_formula(v["title"])
        v["attention_how"] = _describe_attention_from_pixels(tel, v["title"])

        hk = hookscore.score_hook(v["title"])
        market_pts = min(35, int(math.log10(max(1000, v["views"])) * 4.5 + min(12, v["views_por_hora"] / 40.0)))
        title_pts = min(30, round((int(hk.get("score") or 55) / 100.0) * 18) + (12 if 34 <= len(v["title"]) <= 72 else 7))
        vis_pts = min(35, round((int(tel.get("visual_score") or 65) / 100.0) * 35))
        v["radar_score"] = max(1, min(100, market_pts + title_pts + vis_pts))

    items.sort(key=lambda v: (1 if v["is_mega_viral"] else 0, 1 if v["is_recommended"] else 0, v["radar_score"], v["views_por_hora"]), reverse=True)
    red_n = sum(1 for v in items if v.get("is_mega_viral"))
    yellow_n = sum(1 for v in items if v.get("is_recommended"))

    out = {
        "ok": True,
        "topic": clean_q or "Nicho Reinicia 24/7",
        "updated_at": datetime.now().strftime("%H:%M:%S"),
        "batch_number": batch_num,
        "dismissed_count": len(seen_ids) if not wrapped_reset else 0,
        "mega_viral_count": red_n,
        "yellow_count": yellow_n,
        "items": items[:14],
        "errores": errors,
    }
    if not clean_q:
        os.makedirs(os.path.dirname(SEO_RADAR_CACHE_PATH), exist_ok=True)
        media_tools.atomic_write_json(SEO_RADAR_CACHE_PATH, out, indent=2)
    return out


def adapt_from_radar_video(
    active_topic: str,
    source_video: dict,
    mode: str = "both",
    research_data: dict | None = None,
    use_ai_bg: bool = False,
    send_to_flow: bool = False,
    carpeta: str = "",
) -> dict:
    """Adapt a high-CTR Radar reference's title & deep visual clone blueprint into Reinicia's 3D world."""
    topic_clean = re.sub(r"\s+", " ", str(active_topic or source_video.get("title") or "disciplina y procrastinación").strip())[:140]
    src_title = str(source_video.get("title") or "").strip()
    src_how = str(source_video.get("attention_how") or "").strip()
    src_formula = str(source_video.get("title_formula") or _detect_title_formula(src_title))

    adapted_title = f"Por qué tu cerebro frena con {topic_clean[:34]} (regla de 15 min)"
    thumb_text = "NO ES PEREZA"
    badge_top = "NEUROCIENCIA"
    character = "EL_HOY"
    accent = "yellow"
    visual_style = "spotlight"

    env = youtube_oauth._read_env()
    gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    if gk:
        try:
            from google import genai
            from google.genai import types

            prompt = (
                "Sos Director de Packaging CTR del canal Reinicia (@ReiniciaHoy, español rioplatense con voseo).\n"
                f"VIDEO DE REFERENCIA EXITOSO: «{src_title}» ({source_video.get('views', 0):,} vistas · Fórmula: {src_formula} · Atención visual: {src_how})\n"
                f"MI VIDEO ACTUAL / TEMA: «{topic_clean}»\n\n"
                "ADAPTÁ (NO copies ni traduzcas literal) el mecanismo psicológico ganador a mi video de Reinicia:\n"
                "1) `adapted_title`: título ganador en español rioplatense (42–64 caracteres) usando la misma estructura psicológica de curiosidad.\n"
                "2) `thumb_text`: 2 a 4 palabras en MAYÚSCULAS que NO repitan el título y generen brecha de curiosidad.\n"
                "3) `badge_top`: etiqueta corta opcional <= 15 chars (ej. 11:47 PM, CEREBRO, ERROR #1).\n"
                "4) `character`: EL_AHORA (ansiedad/fricción), EL_MANANA (excusa/dopamina) o EL_HOY (acción/protocolo).\n"
                "5) `accent`: yellow | red | teal | violet.\n"
                "6) `visual_style`: spotlight | split_contrast | alarm_badge | cinema_minimal.\n"
                'Devolvé SOLO JSON válido: {"adapted_title":"","thumb_text":"","badge_top":"","character":"EL_HOY","accent":"yellow","visual_style":"spotlight"}'
            )
            parsed = _call_gemini_json(prompt, temperature=0.35, timeout_ms=20_000)
            if isinstance(parsed, dict) and parsed.get("adapted_title"):
                adapted_title = str(parsed["adapted_title"]).strip()[:90]
                thumb_text = str(parsed.get("thumb_text") or thumb_text).strip().upper()[:36]
                badge_top = str(parsed.get("badge_top") or badge_top).strip().upper()[:18]
                ch = str(parsed.get("character") or character).upper()
                character = ch if ch in _CHAR_STYLES else "EL_HOY"
                ac = str(parsed.get("accent") or accent).lower()
                accent = ac if ac in _ACCENT_RGB else "yellow"
                vs = str(parsed.get("visual_style") or visual_style).lower()
                visual_style = vs if vs in _VISUAL_STYLES else "spotlight"
        except Exception:
            pass

    ctx = research_data or _read_json(SEO_CACHE_PATH, {}) or {}
    flow_prompt_en = ""
    clone_summary_es = ""
    res_thumb = None
    thumb_tel = None
    flow_job = None

    if mode in ("thumbnail", "both"):
        clone_bp = build_thumbnail_clone_prompt(
            topic=topic_clean,
            source_video=source_video,
            visual_research=ctx.get("visual_research"),
            character=character,
            accent=accent,
            thumb_text=thumb_text,
            badge_top=badge_top,
        )
        flow_prompt_en = clone_bp["flow_prompt_en"]
        clone_summary_es = clone_bp["clone_summary_es"]
        if clone_bp.get("visual_style") in _VISUAL_STYLES:
            visual_style = clone_bp["visual_style"]
        if clone_bp.get("accent") in _ACCENT_RGB:
            accent = clone_bp["accent"]

        res_thumb = generate_thumbnail_png(
            thumb_text=thumb_text,
            character=character,
            accent=accent,
            topic=topic_clean,
            badge_top=badge_top,
            use_ai_bg=use_ai_bg,
            visual_style=visual_style,
            custom_flow_prompt=flow_prompt_en,
            save_to_project_dir=carpeta if carpeta and os.path.isdir(carpeta) else None,
        )
        thumb_tel = res_thumb.get("visual_telemetry")

        if send_to_flow and flow_integration.get_status().get("connected"):
            try:
                flow_job = dispatch_thumbnail_to_flow(
                    flow_prompt_en=flow_prompt_en,
                    character=character,
                    carpeta=carpeta,
                    thumb_text=thumb_text,
                    badge_top=badge_top,
                    accent=accent,
                    visual_style=visual_style,
                    overlay_text=True,
                    topic=topic_clean,
                    source_thumb_url=str(source_video.get("thumbnail") or ""),
                )
            except Exception as exc:
                flow_job = {"ok": False, "error": str(exc)}

    win = ctx.get("upload_windows") or {}
    tags_csv = ctx.get("active_tags_csv") or ctx.get("tags_pack", {}).get("tags_csv") or ""
    score_rep = score_packaging_0_100(
        topic=topic_clean,
        title=adapted_title if mode in ("title", "both") else str(ctx.get("active_title") or adapted_title),
        thumb_text=thumb_text if mode in ("thumbnail", "both") else str(ctx.get("active_thumb_text") or thumb_text),
        tags_input=tags_csv,
        upload_day=win.get("best_day", ""),
        upload_hour=win.get("recommended_hour_24h", ""),
        research_data=ctx,
        thumb_visual=thumb_tel or latest_generated_thumb_telemetry(),
    )

    return {
        "ok": True,
        "mode": mode,
        "adapted_title": adapted_title,
        "thumb_text": thumb_text,
        "badge_top": badge_top,
        "character": character,
        "accent": accent,
        "visual_style": visual_style,
        "flow_prompt": flow_prompt_en,
        "clone_summary_es": clone_summary_es,
        "thumbnail": res_thumb,
        "flow_job": flow_job,
        "score_report": score_rep,
    }


# -------------------- AI Packaging Synthesis & Research-Driven Thumbnail Generator --------------------

def _generate_seo_pack_with_ai(
    topic: str,
    competitors: list[dict],
    autocomplete: list[str],
    tags_pack: dict,
    windows: dict,
    channel_profile: dict,
    visual_research: dict,
    script_hook: str = "",
    chapters_txt: str = "",
) -> dict:
    """Use Gemini 3.5 Flash-Lite + Deep Visual Research to generate winning titles, thumbnail concepts & SEO desc."""
    rec_style = visual_research.get("visual_style_recommended") or "spotlight"
    stop_w = {"por", "qué", "que", "tu", "tus", "el", "la", "los", "las", "de", "en", "y", "como", "cómo", "para", "sin"}
    kw_tokens = [w for w in re.findall(r"[^\W\d_]+", topic.lower()) if len(w) >= 4 and w not in stop_w]
    short_topic = " ".join(kw_tokens[:3]) if len(topic) > 32 and kw_tokens else topic[:32]
    fb_titles = [
        f"Cómo dominar {short_topic} sin depender de motivación",
        f"La trampa oculta detrás de {short_topic} (Neurociencia)",
        f"Por qué fallás en {short_topic} cada noche (y qué hacer)",
        f"Dejá de postergar: la regla física para {short_topic}",
        f"Qué pasa en tu cerebro con {short_topic} en 15 minutos",
    ]
    if 28 <= len(topic) <= 68:
        fb_titles.insert(0, topic)
    fallback = {
        "title_candidates": [t[:68] for t in fb_titles],
        "thumbnail_concepts": [
            {
                "thumb_text": "NO ES PEREZA",
                "badge_top": "11:47 PM",
                "character": "EL_AHORA",
                "accent": "yellow",
                "visual_style": rec_style,
                "why_ctr": "Contraste nocturno directo frente al problema sin repetir el título.",
            },
            {
                "thumb_text": "TRAMPA MENTAL",
                "badge_top": "DOPAMINA",
                "character": "EL_MANANA",
                "accent": "violet",
                "visual_style": "split_contrast",
                "why_ctr": "Personifica la excusa seductora y despierta curiosidad por el mecanismo.",
            },
            {
                "thumb_text": "REGLA 15 MIN",
                "badge_top": "NEUROCIENCIA",
                "character": "EL_HOY",
                "accent": "teal",
                "visual_style": "cinema_minimal",
                "why_ctr": "Promesa concreta y limpia de acción inmediata con foco claro.",
            },
        ],
        "visual_patterns": visual_research.get("como_llaman_atencion") or [
            "Separación clara sujeto/fondo y máximo 2–4 palabras en grande.",
        ],
        "seo_description": (
            f"¿Sentís fricción cada vez que querés avanzar con {topic}? Descubrí por qué tu corteza "
            f"prefrontal frena antes de empezar y cómo aplicar el protocolo práctico junto a El Ahora, El Mañana y El Hoy.\n\n"
            f"⏱ Capítulos:\n{chapters_txt or '00:00 El bloqueo de las 11:47 PM\n00:50 La trampa de El Mañana\n04:00 Mecanismo cerebral\n08:30 Protocolo de 3 pasos de El Hoy\n12:00 Desafío de 24 horas'}\n\n"
            "🔔 Suscribite a @ReiniciaHoy para construir disciplina real basada en evidencia.\n"
            f"#reinicia #{re.sub(r'[^a-z0-9]', '', topic.lower()) or 'disciplina'} #habitos #psicologia #neurociencia"
        ),
    }

    env = youtube_oauth._read_env()
    gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    if not gk:
        return fallback

    try:
        from google import genai
        from google.genai import types

        top_comp = [
            {"title": c["title"], "views": c["views"], "vph": c["views_por_hora"], "formula": c.get("title_formula", ""), "hora_art": f"{c['weekday_art']} {c['hour_art']:02d}h"}
            for c in competitors[:10]
        ]
        niche_sum = str((channel_profile.get("niche_dna") or {}).get("niche_summary") or "Disciplina, hábitos, dopamina y neurociencia en español rioplatense.")
        prompt = (
            "Sos el estratega de packaging CTR y SEO de YouTube para Reinicia (@ReiniciaHoy).\n"
            f"CANAL: {niche_sum}\nTEMA DEL VIDEO: {topic}\n"
            + (f"GANCHO REAL DEL GUION TERMINADO: {script_hook[:280]}\n" if script_hook else "")
            + (f"CAPÍTULOS REALES DEL VIDEO:\n{chapters_txt}\n" if chapters_txt else "")
            + f"AUTOCOMPLETE YOUTUBE: {json.dumps(autocomplete[:10], ensure_ascii=False)}\n"
            + f"TOP TAGS REALES: {tags_pack.get('tags_csv', '')[:300]}\n"
            + f"MEJOR VENTANA ART: {windows.get('best_day', '')} {windows.get('best_hour_slot', '')}\n"
            + f"HALLAZGOS VISUALES EN MINIATURAS GANADORAS: {json.dumps(visual_research.get('como_llaman_atencion', []), ensure_ascii=False)}\n"
            + f"COMPETIDORES REALES: {json.dumps(top_comp, ensure_ascii=False)}\n\n"
            "Generá el empaque SEO + Miniatura superior a la competencia, en español rioplatense con voseo:\n"
            "1) 6 `title_candidates` variados y naturales (42 a 66 caracteres). Combiná contradicción, mecanismo cerebral, error común y protocolo concreto (sin repetir comienzos).\n"
            "2) 3 `thumbnail_concepts` aplicando los hallazgos visuales observados (`thumb_text` 2–4 palabras en MAYÚSCULAS que NO repitan el título, `badge_top` <=15 chars, `character` EL_AHORA/EL_MANANA/EL_HOY, `accent` yellow/violet/teal/red, `visual_style` spotlight/split_contrast/alarm_badge/cinema_minimal, `why_ctr`).\n"
            "3) `seo_description`: descripción lista para YouTube (primeras 2 líneas con keyword fuerte para búsqueda, incluyendo los capítulos reales si existen, CTA y 4 hashtags).\n"
            'Devolvé SOLO JSON válido: {"title_candidates":["..."],"thumbnail_concepts":[{"thumb_text":"","badge_top":"","character":"EL_HOY","accent":"yellow","visual_style":"spotlight","why_ctr":""}],"seo_description":""}'
        )
        parsed = _call_gemini_json(prompt, temperature=0.35, timeout_ms=32_000)
        if isinstance(parsed, dict) and parsed.get("title_candidates"):
            return {
                "title_candidates": [str(x).strip() for x in parsed["title_candidates"] if str(x).strip()][:8] or fallback["title_candidates"],
                "thumbnail_concepts": parsed.get("thumbnail_concepts") or fallback["thumbnail_concepts"],
                "visual_patterns": fallback["visual_patterns"],
                "seo_description": str(parsed.get("seo_description") or fallback["seo_description"]).strip(),
            }
    except Exception:
        pass
    return fallback


def research_topic_seo(
    topic: str,
    draft_title: str = "",
    draft_thumb_text: str = "",
    draft_tags: str = "",
    script_hook: str = "",
    chapters_txt: str = "",
) -> dict:
    """Execute full YouTube OAuth SEO, Deep Visual Thumbnail Research & 1-100 scoring."""
    clean_topic = re.sub(r"\s+", " ", str(topic or "").strip())[:140]
    if not clean_topic:
        raise ValueError("Escribí un tema o idea de video para investigar en YouTube.")

    channel_profile = youtube_oauth.get_channel_niche_profile(force_refresh=False) or {}
    autocomplete = fetch_youtube_autocomplete(clean_topic)
    competitors, errores = _fetch_live_seo_competitors(clean_topic, autocomplete, channel_profile)
    visual_research = _deep_analyze_thumbnails_visual(competitors, clean_topic, channel_profile)
    windows = _compute_upload_windows(competitors, channel_profile)
    tags_pack = _extract_real_tags(competitors, autocomplete, clean_topic, channel_profile)
    ai_pack = _generate_seo_pack_with_ai(
        topic=clean_topic,
        competitors=competitors,
        autocomplete=autocomplete,
        tags_pack=tags_pack,
        windows=windows,
        channel_profile=channel_profile,
        visual_research=visual_research,
        script_hook=script_hook,
        chapters_txt=chapters_txt,
    )

    ctx_for_score = {
        "autocomplete": autocomplete,
        "competitors": competitors,
        "tags_pack": tags_pack,
        "upload_windows": windows,
        "channel_profile": channel_profile,
    }

    concepts = ai_pack.get("thumbnail_concepts") or []
    best_concept = concepts[0] if concepts else {
        "thumb_text": "NO ES PEREZA",
        "character": "EL_AHORA",
        "accent": "yellow",
        "badge_top": "REINICIA",
        "visual_style": visual_research.get("visual_style_recommended", "spotlight"),
    }
    eval_thumb = str(draft_thumb_text or best_concept.get("thumb_text") or "NO ES PEREZA").strip()
    eval_tags = str(draft_tags or tags_pack.get("tags_csv") or "").strip()

    scored_titles = []
    for raw_t in ai_pack.get("title_candidates") or []:
        sc = score_packaging_0_100(
            topic=clean_topic,
            title=raw_t,
            thumb_text=eval_thumb,
            tags_input=eval_tags,
            upload_day=windows["best_day"],
            upload_hour=windows["recommended_hour_24h"],
            research_data=ctx_for_score,
        )
        scored_titles.append({
            "title": raw_t,
            "score": sc["score_total"],
            "verdict": sc["verdict"],
            "chars": len(raw_t),
            "formula": _detect_title_formula(raw_t),
        })
    scored_titles.sort(key=lambda x: x["score"], reverse=True)

    active_title = str(draft_title or (scored_titles[0]["title"] if scored_titles else clean_topic)).strip()
    active_score = score_packaging_0_100(
        topic=clean_topic,
        title=active_title,
        thumb_text=eval_thumb,
        tags_input=eval_tags,
        upload_day=windows["best_day"],
        upload_hour=windows["recommended_hour_24h"],
        research_data=ctx_for_score,
        thumb_visual=None,
    )

    result = {
        "ok": True,
        "topic": clean_topic,
        "updated_at": datetime.now().strftime("%H:%M:%S"),
        "channel_title": channel_profile.get("channel_title", "Reinicia"),
        "autocomplete": autocomplete,
        "competitors": competitors[:12],
        "upload_windows": windows,
        "tags_pack": tags_pack,
        "scored_titles": scored_titles,
        "active_title": active_title,
        "active_thumb_text": eval_thumb,
        "active_tags_csv": eval_tags,
        "score_report": active_score,
        "thumbnail_concepts": concepts[:3],
        "visual_patterns": ai_pack.get("visual_patterns") or [],
        "visual_research": visual_research,
        "seo_description": ai_pack.get("seo_description") or "",
        "chapters_txt": chapters_txt,
        "errores": errores,
    }
    os.makedirs(os.path.dirname(SEO_CACHE_PATH), exist_ok=True)
    media_tools.atomic_write_json(SEO_CACHE_PATH, result, indent=2)
    return result


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in ("C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def _try_gemini_bg_16_9(
    prompt_en: str,
    ref_bytes: bytes | None = None,
    source_thumb_bytes: bytes | None = None,
) -> Image.Image | None:
    """Optionally generate a text-free 16:9 3D character-swapped thumbnail using Gemini Image v1beta API."""
    env = youtube_oauth._read_env()
    cfg = _read_json(os.path.join(D, "config.json"), {}) or {}
    api_key = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    if not api_key:
        return None
    pref_model = str(os.environ.get("GEMINI_IMAGE_MODEL") or env.get("IMAGE_MODEL") or cfg.get("image_model") or "").strip()
    models = list(dict.fromkeys(
        m for m in (pref_model, "gemini-3.1-flash-image-preview", "gemini-3.1-flash-image", "gemini-2.5-flash-image") if m
    ))
    parts: list[dict] = []
    final_prompt = prompt_en
    if source_thumb_bytes:
        parts.append({"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(source_thumb_bytes).decode("ascii")}})
    if ref_bytes:
        parts.append({"inlineData": {"mimeType": "image/webp", "data": base64.b64encode(ref_bytes).decode("ascii")}})
    if source_thumb_bytes and ref_bytes:
        final_prompt = (
            "EXACT VISUAL RECREATION + CHARACTER SWAP: Recreate Image 1 identically (exact same background, lighting, colors, "
            "objects, camera angle, and composition), EXCEPT replace the person/character in Image 1 with the stylized 3D CGI "
            "character from Image 2 in the exact same pose and emotion. Remove any original text, watermarks, or logos. "
            + prompt_en
        )
    parts.append({"text": final_prompt})
    body = {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": "16:9"},
        },
    }
    for modelo in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"
        try:
            r = requests.post(url, headers={"x-goog-api-key": api_key}, json=body, timeout=24)
            if not r.ok:
                continue
            cands = r.json().get("candidates") or []
            res_parts = cands[0].get("content", {}).get("parts", []) if cands else []
            for p in res_parts:
                inline = p.get("inlineData") or p.get("inline_data") or {}
                b64 = inline.get("data")
                if b64:
                    return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
        except Exception:
            continue
    return None


def generate_thumbnail_png(
    thumb_text: str,
    character: str = "EL_HOY",
    accent: str = "auto",
    topic: str = "",
    badge_top: str = "",
    use_ai_bg: bool = False,
    visual_style: str = "auto",
    save_to_project_dir: str | None = None,
    custom_flow_prompt: str = "",
    base_image_path: str | None = None,
    overlay_text: bool = True,
    title_for_rubric: str = "",
    pattern_key: str = "",
    has_stakes: bool = False,
    text_placement: str = "left",
    source_thumb_url: str = "",
) -> dict:
    """Generate a studio-clean 1280x720 PNG (0 watermarks, editorial layout-aware typography) + 5-criteria 1-100 audit."""
    raw_char = str(character or "EL_HOY").upper()
    is_sketch_2d = raw_char in ("NONE", "SKETCH_2D", "TRAZO_2D", "SIN_PERSONAJE")
    char_id = raw_char if raw_char in _CHAR_STYLES else "EL_HOY"
    c_meta = _CHAR_STYLES[char_id]
    placement = str(text_placement or "left").lower().strip()
    if placement not in ("left", "top_center", "bottom_left", "split_top", "none"):
        placement = "left"

    if accent == "auto" or accent not in _ACCENT_RGB:
        accent_key = "red" if is_sketch_2d else {"EL_AHORA": "yellow", "EL_MANANA": "violet", "EL_HOY": "teal"}[char_id]
    else:
        accent_key = accent
    accent_hex, accent_rgb, _accent_fg_rgb = _ACCENT_RGB[accent_key]

    style_key = str(visual_style or "auto").lower()
    if style_key not in _VISUAL_STYLES:
        style_key = "curiosity_gap"
    p_key = str(pattern_key or style_key).lower()

    raw_text = re.sub(r"\s+", " ", str(thumb_text or "").strip()).upper()[:32]
    clean_text = (
        sanitize_thumb_text_against_title(raw_text, title=title_for_rubric, fallback="LA GRAN MENTIRA", allow_empty=True)
        if title_for_rubric
        else raw_text
    )
    clean_badge = re.sub(r"\s+", " ", str(badge_top or "").strip()).upper()[:18]

    ref_bytes: bytes | None = None
    ref_img: Image.Image | None = None
    if not is_sketch_2d:
        try:
            refs = reference_assets.list_references()
            match = next((r for r in refs if r.get("role") == char_id and r.get("exists")), None)
            if not match and refs:
                match = next((r for r in refs if r.get("exists")), None)
            if match:
                ref_bytes = reference_assets.read_reference_bytes(match)
                ref_img = Image.open(io.BytesIO(ref_bytes)).convert("RGBA")
        except Exception:
            ref_img = None

    char_prompt = _load_char_prompt_en(char_id)
    style_hints = {
        "before_after": "subtle split-contrast lighting (cool restless night tones vs clear focused glow), clean visual tension",
        "split_contrast": "subtle split-contrast lighting (cool restless night tones vs clear focused glow), clean visual tension",
        "emotional_stakes": "expressive close-up reaction looking toward camera/conflict, glowing night clock subtle cue, intense rim light",
        "alarm_badge": "expressive close-up reaction looking toward camera/conflict, high-contrast warm/amber rim light",
        "curiosity_gap": "dramatic chiaroscuro spotlight on subject against deep #070A0F studio, single focal point",
        "spotlight": "dramatic chiaroscuro spotlight on subject against deep #070A0F studio, single focal point",
        "authority_minimal": "ultra-clean minimalist obsidian studio, single luminous neural/desk object and sharp portrait, zero clutter",
        "cinema_minimal": "ultra-clean minimalist obsidian studio, single sharp focus and dramatic edge contour",
    }
    default_flow_prompt = (
        f"{char_prompt}. Clean high-CTR 16:9 YouTube psychology thumbnail ({style_hints.get(style_key, style_hints['curiosity_gap'])}), "
        f"character positioned crisply on the right half leaving deep dark atmospheric space on the left 42% for minimal 2-word title, "
        f"rim lighting in {c_meta['hex']}, everyday relatable context for '{topic or 'focus and discipline'}', "
        "strictly no monsters, no weapons, no horror, full dark clothing, no text in image, no letters, no watermarks, 16:9 widescreen."
    )
    flow_prompt = str(custom_flow_prompt or "").strip() or default_flow_prompt

    W, H = 1280, 720
    canvas = Image.new("RGBA", (W, H), (7, 10, 15, 255))
    used_ai_bg = False
    source_engine = "pil_studio"

    if base_image_path and os.path.isfile(base_image_path):
        try:
            with Image.open(base_image_path) as b_im:
                fitted = ImageOps.fit(b_im.convert("RGBA"), (W, H), method=Image.Resampling.LANCZOS)
                fitted = ImageEnhance.Contrast(fitted).enhance(1.10)
                fitted = ImageEnhance.Color(fitted).enhance(1.08)
                canvas.alpha_composite(fitted)
                used_ai_bg = True
                source_engine = "flow_extension" if "media" not in base_image_path.lower() else "project_scene"
        except Exception:
            base_image_path = None

    if source_engine == "pil_studio":
        src_tb = _download_thumb_bytes(source_thumb_url) if (use_ai_bg and source_thumb_url) else None
        ai_bg = _try_gemini_bg_16_9(flow_prompt, ref_bytes=ref_bytes, source_thumb_bytes=src_tb) if use_ai_bg else None
        if ai_bg is not None:
            fitted = ImageOps.fit(ai_bg, (W, H), method=Image.Resampling.LANCZOS)
            canvas.alpha_composite(ImageEnhance.Contrast(fitted).enhance(1.10))
            used_ai_bg = True
            source_engine = "gemini_image"
        else:
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            g_draw = ImageDraw.Draw(glow)
            if p_key in ("before_after", "split_contrast"):
                g_draw.ellipse([-120, 40, 620, 700], fill=(239, 68, 68, 45))
                g_draw.ellipse([580, 30, 1280, 710], fill=(*c_meta["rgb"], 125))
            elif p_key in ("emotional_stakes", "alarm_badge"):
                g_draw.ellipse([540, 20, 1260, 710], fill=(*accent_rgb, 118))
                g_draw.ellipse([700, 90, 1180, 610], fill=(*c_meta["rgb"], 120))
            else:
                g_draw.ellipse([580, 40, 1240, 690], fill=(*c_meta["rgb"], 112))
                g_draw.ellipse([660, 120, 1160, 600], fill=(*accent_rgb, 70))
            glow = glow.filter(ImageFilter.GaussianBlur(85))
            canvas.alpha_composite(glow)

            if ref_img is not None and not is_sketch_2d:
                scale = (H * 1.06) / max(1, ref_img.height)
                target_w = int(ref_img.width * scale)
                target_h = int(ref_img.height * scale)
                char_layer = ref_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
                char_layer = ImageEnhance.Contrast(char_layer).enhance(1.16)
                char_layer = ImageEnhance.Color(char_layer).enhance(1.12)
                fade_mask = Image.new("L", (target_w, target_h), 255)
                f_draw = ImageDraw.Draw(fade_mask)
                fade_w = max(90, int(target_w * 0.42))
                for fx in range(fade_w):
                    f_draw.line([(fx, 0), (fx, target_h)], fill=int(255 * ((fx / fade_w) ** 1.65)))
                char_layer.putalpha(ImageChops.multiply(char_layer.getchannel("A"), fade_mask))
                x_pos = max(480, W - int(target_w * 0.96))
                canvas.alpha_composite(char_layer, (x_pos, min(0, H - target_h)))
            elif is_sketch_2d:
                # Minimal charcoal paper preview with hand-drawn red arrow cue for 2D Sketch preview
                sk = ImageDraw.Draw(canvas)
                sk.rectangle([0, 0, W, H], fill=(18, 20, 24, 255))
                sk.arc([360, 290, 920, 580], start=200, end=340, fill=(239, 68, 68, 255), width=16)
                sk.polygon([(920, 405), (868, 372), (885, 434)], fill=(239, 68, 68, 255))

    # Apply subtle 35mm monochrome film grain + matte edge vignette BEFORE text overlay to kill glossy AI look
    canvas = _apply_subtle_film_grain_and_matte(
        canvas,
        grain_sigma=7.0 if is_sketch_2d else 5.2,
        vignette_strength=0.28 if source_engine != "pil_studio" else 0.18,
    )

    if overlay_text and placement != "none" and (clean_text or clean_badge):
        txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(txt_layer)
        sd = ImageDraw.Draw(shadow_layer)

        def _draw_text_with_shadow(pos, text_s, font_obj, fg_color, stroke_w=6):
            sd.text((pos[0] + 3, pos[1] + 7), text_s, font=font_obj, fill=(0, 0, 0, 235), stroke_width=stroke_w + 2, stroke_fill=(0, 0, 0, 235))
            dr.text(pos, text_s, font=font_obj, fill=fg_color, stroke_width=stroke_w, stroke_fill=(6, 9, 14, 255))

        if placement == "top_center":
            # Soft feathered top gradient (keeps characters/action completely untouched below)
            grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(grad)
            for gy in range(0, 250):
                alpha = int(175 * ((1.0 - gy / 250.0) ** 1.5))
                gd.line([(0, gy), (W, gy)], fill=(5, 8, 13, alpha))
            canvas.alpha_composite(grad)
            y_cur = 36
            if clean_badge:
                f_b = _load_font(32)
                bb = dr.textbbox((0, 0), clean_badge, font=f_b)
                bw = bb[2] - bb[0]
                _draw_text_with_shadow(((W - bw) // 2, y_cur), clean_badge, f_b, (*accent_rgb, 255), stroke_w=4)
                y_cur += (bb[3] - bb[1]) + 14
            if clean_text:
                f_sz = 114 if len(clean_text) <= 13 else (96 if len(clean_text) <= 18 else 80)
                f_big = _load_font(f_sz)
                tb = dr.textbbox((0, 0), clean_text, font=f_big)
                tw = tb[2] - tb[0]
                _draw_text_with_shadow(((W - tw) // 2, y_cur), clean_text, f_big, (255, 255, 255, 255), stroke_w=6)

        elif placement == "split_top" and ("VS" in clean_text or "/" in clean_text):
            # True dual-half creator split labels ("3 AM" left | "7 AM" right)
            grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(grad)
            for gy in range(0, 210):
                alpha = int(160 * ((1.0 - gy / 210.0) ** 1.5))
                gd.line([(0, gy), (W, gy)], fill=(5, 8, 13, alpha))
            canvas.alpha_composite(grad)
            parts_sp = [p.strip() for p in re.split(r"\bVS\.?\b|/", clean_text) if p.strip()]
            left_lbl = parts_sp[0][:12] if parts_sp else clean_text[:12]
            right_lbl = parts_sp[1][:12] if len(parts_sp) > 1 else ""
            f_sp = _load_font(94 if max(len(left_lbl), len(right_lbl)) <= 8 else 76)
            lb = dr.textbbox((0, 0), left_lbl, font=f_sp)
            _draw_text_with_shadow((max(36, (W // 4) - (lb[2] - lb[0]) // 2), 38), left_lbl, f_sp, (255, 255, 255, 255), stroke_w=6)
            if right_lbl:
                rb = dr.textbbox((0, 0), right_lbl, font=f_sp)
                _draw_text_with_shadow((min(W - (rb[2] - rb[0]) - 36, (3 * W // 4) - (rb[2] - rb[0]) // 2), 38), right_lbl, f_sp, (*accent_rgb, 255), stroke_w=6)

        elif placement == "bottom_left":
            # Soft bottom-left feather (leaves top hero scene & bottom-right YouTube clock 100% clean)
            grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(grad)
            gd.ellipse([-140, 340, 760, 860], fill=(5, 8, 13, 185))
            grad = grad.filter(ImageFilter.GaussianBlur(65))
            canvas.alpha_composite(grad)
            y_cur = 500
            if clean_badge:
                f_b = _load_font(32)
                _draw_text_with_shadow((64, y_cur - 44), clean_badge, f_b, (*accent_rgb, 255), stroke_w=4)
            if clean_text:
                f_sz = 108 if len(clean_text) <= 12 else (92 if len(clean_text) <= 17 else 78)
                f_big = _load_font(f_sz)
                _draw_text_with_shadow((64, y_cur), clean_text, f_big, (255, 255, 255, 255), stroke_w=6)

        else:
            # Clean editorial left typography (lighter radial shadow, no heavy boxed borders)
            text_glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            tg_draw = ImageDraw.Draw(text_glow)
            tg_draw.ellipse([-160, 40, 700, 660], fill=(5, 8, 13, 170))
            text_glow = text_glow.filter(ImageFilter.GaussianBlur(72))
            canvas.alpha_composite(text_glow)

            y_cur = 112
            if clean_badge:
                f_badge = _load_font(34)
                _draw_text_with_shadow((64, y_cur), clean_badge, f_badge, (*accent_rgb, 255), stroke_w=4)
                bb = dr.textbbox((0, 0), clean_badge, font=f_badge)
                y_cur += (bb[3] - bb[1]) + 22
            else:
                y_cur = 166

            if clean_text:
                words = clean_text.split()
                if len(words) <= 1:
                    lines = [clean_text]
                elif len(words) == 2:
                    lines = [words[0], words[1]]
                else:
                    mid = max(1, len(words) // 2)
                    lines = [" ".join(words[:mid]), " ".join(words[mid:])]

                max_chars_line = max((len(ln) for ln in lines), default=8)
                f_size = 128 if max_chars_line <= 8 else (108 if max_chars_line <= 12 else 90)
                f_big = _load_font(f_size)
                for idx, ln in enumerate(lines[:2]):
                    is_second = (idx == len(lines) - 1 and len(lines) >= 2)
                    fg_col = (*accent_rgb, 255) if is_second else (255, 255, 255, 255)
                    _draw_text_with_shadow((64, y_cur), ln, f_big, fg_col, stroke_w=6)
                    tb = dr.textbbox((0, 0), ln, font=f_big)
                    y_cur += (tb[3] - tb[1]) + 20

        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(10))
        canvas.alpha_composite(shadow_layer)
        canvas.alpha_composite(txt_layer)

    os.makedirs(SEO_THUMBS_DIR, exist_ok=True)
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", (clean_text or "thumb").lower())[:28].strip("_") or "miniatura"
    fname = f"thumb_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{slug}_{uuid.uuid4().hex[:5]}.png"
    out_path = os.path.join(SEO_THUMBS_DIR, fname)
    final_rgb = canvas.convert("RGB")
    final_rgb.save(out_path, format="PNG", optimize=True)

    if save_to_project_dir and os.path.isdir(save_to_project_dir):
        proj_thumb_path = os.path.join(save_to_project_dir, "miniatura_final.png")
        shutil.copy2(out_path, proj_thumb_path)

    rubric_eval = evaluate_thumbnail_rubric_0_100(
        final_rgb,
        title=title_for_rubric or topic,
        thumb_text=clean_text,
        pattern_key=p_key,
        has_stakes=has_stakes or bool(clean_badge),
        badge_top=clean_badge,
    )
    visual_tel = dict(rubric_eval["telemetry"])
    visual_tel["filename"] = fname
    visual_tel["source_engine"] = source_engine
    visual_tel["rubric_score"] = rubric_eval["score_1_100"]

    return {
        "ok": True,
        "filename": fname,
        "url": f"/api/seo/thumbnail/{fname}",
        "path": out_path,
        "width": W,
        "height": H,
        "character": char_id,
        "accent": accent_hex,
        "accent_key": accent_key,
        "visual_style": style_key,
        "pattern_key": p_key,
        "thumb_text": clean_text,
        "badge_top": clean_badge,
        "used_ai_bg": used_ai_bg,
        "source_engine": source_engine,
        "base_image_path": base_image_path or "",
        "flow_prompt": flow_prompt,
        "visual_telemetry": visual_tel,
        "rubric_report": rubric_eval,
        "score_1_100": rubric_eval["score_1_100"],
    }


def _pick_project_scene_images(carpeta: str, count: int = 3) -> list[str]:
    """Select up to 3 distinct 16:9 media scenes from an active project for local A/B/C previews."""
    if not carpeta or not os.path.isdir(carpeta):
        return []
    media_dir = os.path.join(carpeta, "media")
    if not os.path.isdir(media_dir):
        return []
    imgs = sorted(
        os.path.join(media_dir, f)
        for f in os.listdir(media_dir)
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    )
    if not imgs:
        return []
    if len(imgs) <= count:
        return imgs
    picks = [imgs[0], imgs[len(imgs) // 2], imgs[-1]]
    return picks[:count]


_COMPOSITION_LABELS = {
    "dark_3d_18x": "Fórmula 18× · 3D Oscuro (1 Personaje)",
    "hand_sketch_11x": "Fórmula 11× · Trazo 2D + Flecha Roja",
    "picsart_topic": "Estilo PicsArt · Escena del Tema",
    "split_screen": "Pantalla Partida 50/50",
    "character_clash": "Duelo de Personajes",
    "physical_metaphor": "Metáfora Física",
    "extreme_closeup_emotion": "Primer Plano Emocional",
    "clean_editorial": "Editorial Limpio",
}

_TOPIC_ES_TO_EN_HINTS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("entusiasmo nocturno", "madrugada", "3 am", "3:00", "de noche", "nocturn"), "why you feel motivated at 3am psychology"),
    (("procrastin", "posterg", "perez", "floj", "empezar"), "why you procrastinate neuroscience brain explained"),
    (("dopamina", "celular", "scroll", "pantall", "redes", "adicc"), "dopamine detox phone addiction brain explained"),
    (("hábito", "habito", "rutina", "constancia", "disciplin"), "atomic habits self discipline neuroscience explained"),
    (("sueño", "dormir", "insomnio", "descanso", "cansad"), "sleep neuroscience brain tired explained"),
    (("foco", "concentr", "atención", "atencion", "distrac"), "how to focus deep work brain psychology"),
    (("ansiedad", "sobrepensar", "estrés", "estres", "miedo"), "overthinking anxiety neuroscience explained"),
    (("memoria", "aprender", "estudiar", "cerebro", "mente"), "how your brain learns memory neuroscience"),
)


def _build_en_search_queries_for_topic(topic: str) -> list[str]:
    """Generate targeted English YouTube search queries strictly matching the user's topic."""
    clean = re.sub(r"\s+", " ", str(topic or "").strip())
    low = clean.lower()
    queries: list[str] = []
    for keys, en_q in _TOPIC_ES_TO_EN_HINTS:
        if any(k in low for k in keys):
            if en_q not in queries:
                queries.append(en_q)
    if not queries and clean:
        # Preserve explicit proper nouns / brands / games (e.g. "GTA 6", "TikTok", "Instagram")
        queries.append(f"{clean} explained")
        queries.append(f"{clean} psychology")
    if not queries:
        queries.append("why your brain sabotages discipline psychology explained")
    return queries[:2]


def _fetch_big_creator_thumbnail_refs(
    topic: str,
    title: str = "",
    research_data: dict | None = None,
    count: int = 3,
) -> list[dict]:
    """Fetch up to 3 real high-performing YouTube thumbnails that STRICTLY match the user's current topic."""
    channel_profile = youtube_oauth.get_channel_niche_profile(force_refresh=False) or {}
    t_tokens = _core_topic_tokens(topic)
    sp_views_med = _make_sp(sort_view=True, upload_date=None, duration=3)
    sp_rel_med = _make_sp(sort_view=False, upload_date=None, duration=3)

    pool: list[dict] = []
    # 1) Reuse cached competitors ONLY if the cache actually belongs to THIS topic (never leak old video refs!)
    cached_topic = str((research_data or {}).get("topic") or "")
    if cached_topic and _topics_are_related(topic, cached_topic):
        for c in (research_data or {}).get("competitors") or []:
            if isinstance(c, dict) and c.get("video_id") and c.get("thumbnail"):
                pool.append(c)

    # 2) Search YouTube directly for THIS exact topic (ES + EN)
    seen_ids: set[str] = {str(v.get("video_id")) for v in pool if v.get("video_id")}
    search_ids: list[str] = []
    search_qs = [topic] + _build_en_search_queries_for_topic(topic)
    for q in dict.fromkeys(x.strip() for x in search_qs if x and x.strip()):
        for sp in (sp_views_med, sp_rel_med):
            for vid in _yt_web_video_ids(q, sp=sp)[:12]:
                if vid not in seen_ids:
                    seen_ids.add(vid)
                    search_ids.append(vid)

    if search_ids:
        live_vids, _ = _hydrate_yt_videos_oauth(
            search_ids[:40],
            channel_profile=channel_profile,
            allow_english=True,
            min_views=25_000,
            enforce_niche=True,
            topic_tokens=t_tokens,
        )
        pool.extend(live_vids)

    # STRICT TOPIC GUARD: if user typed a concrete topic (e.g. "GTA 6"), reject ANY reference whose title
    # does NOT actually match the topic! Never show Simio Alpha / Ritos de Conciencia for GTA 6!
    by_vid: dict[str, dict] = {}
    for v in pool:
        vid = str(v.get("video_id") or "")
        if not vid or not v.get("thumbnail"):
            continue
        v_title = str(v.get("title") or "")
        if t_tokens and not _topics_are_related(topic, v_title):
            continue
        if vid not in by_vid or int(v.get("views") or 0) > int(by_vid[vid].get("views") or 0):
            by_vid[vid] = v

    ranked = sorted(
        by_vid.values(),
        key=lambda x: (
            int(x.get("views") or 0) >= 100_000,
            math.log10(max(10, int(x.get("views") or 10))) * 18.0 + min(40.0, float(x.get("views_por_hora") or 0) / 18.0),
        ),
        reverse=True,
    )

    picked: list[dict] = []
    used_channels: set[str] = set()
    for v in ranked:
        if len(picked) >= count:
            break
        ch_key = str(v.get("channel") or "").strip().lower()
        if ch_key and ch_key in used_channels:
            continue
        picked.append(v)
        if ch_key:
            used_channels.add(ch_key)

    return picked[:count]


def _default_editorial_variants(clean_topic: str, clean_title: str) -> list[dict]:
    """3 data-backed winning thumbnail formulas (18x Dark 3D + 11x 2D Sketch + PicsArt Topic Scene) tailored to ANY topic."""
    low = clean_topic.lower()
    is_night = any(k in low for k in ("noche", "nocturn", "madrugada", "3 am", "3:00", "despertar", "dormir"))
    is_game = any(k in low for k in ("gta", "juego", "gaming", "videojuego", "playstation", "xbox", "minecraft", "fortnite"))

    char_hoy = _load_char_prompt_en("EL_HOY")
    char_ahora = _load_char_prompt_en("EL_AHORA")

    topic_obj_a = (
        "a single dimly glowing game controller held tightly in shadow with subtle Miami neon sunset reflection on his cheek"
        if is_game
        else ("a single stark cold laptop screen glow lighting half his face at 3 AM" if is_night else f"one single dark iconic physical object symbolizing '{clean_topic}'")
    )
    topic_sketch_b = (
        f"on the left the stick character hunched and trapped obsessively staring at '{clean_topic}' screen losing hours, on the right the same character standing tall and calm stepping away free"
        if is_game
        else f"on the left the stick character slouched and exhausted trapped by '{clean_topic}', on the right the same character standing tall, clear and focused"
    )
    topic_picsart_c = (
        f"vibrant colorful Vice City / '{clean_topic}' open-world sunset skyline and glowing TV game screen in the slightly blurred background, while in the sharp foreground sits {char_ahora} holding a game controller with a deeply sad, regretful exhausted face realizing wasted time"
        if is_game
        else f"vivid recognizable real-world scene of '{clean_topic}' in the slightly blurred colorful background, while in the sharp foreground stands {char_ahora} with an unmistakable intense emotional reaction looking toward camera holding one key tangible prop of '{clean_topic}'"
    )

    txt_a = sanitize_thumb_text_against_title("LA GRAN MENTIRA" if not is_game else "QUÉ DESPERDICIO", clean_title, fallback="LA GRAN MENTIRA")
    txt_b = sanitize_thumb_text_against_title("EL ERROR REAL", clean_title, fallback="EL ERROR REAL")
    txt_c = sanitize_thumb_text_against_title("ESTÁS ATRAPADO" if not is_game else "LA TRAMPA", clean_title, fallback="ESTÁS ATRAPADO")

    var_a = {
        "variant_id": "A",
        "pattern_key": "emotional_stakes",
        "composition_type": "dark_3d_18x",
        "composition_label": _COMPOSITION_LABELS["dark_3d_18x"],
        "pattern_label": "A · Fórmula 18× · 3D Oscuro (1 Personaje + Sombra Roja)",
        "character": "EL_HOY",
        "accent": "red",
        "visual_style": "emotional_stakes",
        "text_placement": "left",
        "thumb_text": txt_a,
        "badge_top": "",
        "has_stakes": True,
        "why_ctr": "Replica tu ganadora 18× real: 1 solo personaje (sin el trío plástico), luz lateral dura, sombra roja marcada, textura mate/arcilla + grano 35mm y 1 objeto real del tema.",
        "flow_prompt_en": (
            f"YouTube thumbnail 16:9, {char_hoy}, close-up of ONLY ONE single character on the right half (no other characters), "
            f"intense unmistakable emotional expression for '{clean_topic}', holding or beside {topic_obj_a}, "
            "harsh single-source lateral chiaroscuro lighting casting deep pitch-black shadows across half his face, "
            "dramatic crimson red rim light and a looming dark red shadow behind him, subtle matte clay-like imperfect surface texture "
            "(not glossy, not plastic), heavy 35mm film grain, dark minimalist background, single visual focus, clean empty dark negative space on the left side, "
            "full dark clothing, strictly no text in image, no letters, no words, no watermarks, 16:9 widescreen."
        ),
    }
    var_b = {
        "variant_id": "B",
        "pattern_key": "before_after",
        "composition_type": "hand_sketch_11x",
        "composition_label": _COMPOSITION_LABELS["hand_sketch_11x"],
        "pattern_label": "B · Fórmula 11× vidIQ · Trazo a Mano + Flecha Roja",
        "character": "NONE",
        "accent": "red",
        "visual_style": "before_after",
        "text_placement": "top_center",
        "thumb_text": txt_b,
        "badge_top": "",
        "has_stakes": True,
        "why_ctr": "Replica tu 2da ganadora (11×) y el outlier #1 de vidIQ (82.6 breakout): trazo blanco imperfecto hecho a mano sobre papel carbón + flecha roja gruesa. Cero olor a IA.",
        "flow_prompt_en": (
            f"YouTube thumbnail 16:9 composition, rough white hand-drawn chalk and ink minimalist stick-figure character with expressive cartoon eyes and eyebrows "
            f"on a dark matte charcoal textured paper background, imperfect shaky human line art, subtle paper grain and smudge marks, "
            f"split before-and-after scene about '{clean_topic}': {topic_sketch_b}, "
            "a single thick rough hand-painted bright crimson red curved arrow pointing from left to right, high contrast, raw handmade sketch aesthetic, "
            "clean empty dark negative space at the top for text, strictly no text in image, no letters, no words, no 3D render, no watermarks, 16:9 widescreen."
        ),
    }
    var_c = {
        "variant_id": "C",
        "pattern_key": "curiosity_gap",
        "composition_type": "picsart_topic",
        "composition_label": _COMPOSITION_LABELS["picsart_topic"],
        "pattern_label": "C · Estilo PicsArt · Escena Real del Tema",
        "character": "EL_AHORA",
        "accent": "yellow",
        "visual_style": "curiosity_gap",
        "text_placement": "bottom_left",
        "thumb_text": txt_c,
        "badge_top": "",
        "has_stakes": True,
        "why_ctr": "Collage estilo PicsArt 100% reconocible del tema exacto en el fondo + personaje expresivo con luz de recorte dura y grano 35mm (cero brillo plástico ni chispas IA).",
        "flow_prompt_en": (
            f"YouTube thumbnail 16:9 PicsArt editorial collage composition strictly about '{clean_topic}': {topic_picsart_c}, "
            "crisp harsh lateral key light with bright rim outline separating the character cleanly from the slightly depth-blurred colorful real-world topic backdrop, "
            "subtle matte imperfect skin texture (never plastic glossy), authentic 35mm film grain, zero floating AI sparks or holograms, "
            "clean uncluttered space on bottom-left for 2 bold words and clear bottom-right corner, "
            "full dark clothing, strictly no text in image, no letters, no words, no watermarks, 16:9 widescreen."
        ),
    }
    return [var_a, var_b, var_c]


def _extract_creator_concepts_to_reinicia(
    topic: str,
    title: str,
    refs: list[dict] | None = None,
) -> list[dict]:
    """Use Gemini 3 Flash to customize the 3 proven winning formulas (18x Dark 3D + 11x 2D Sketch + PicsArt Topic) specifically to `topic`."""
    clean_topic = re.sub(r"\s+", " ", str(topic or "disciplina y procrastinación").strip())[:140]
    # Only use title if it actually relates to clean_topic (prevents stale previous-video titles bleeding into GTA 6!)
    effective_title = clean_title = (
        re.sub(r"\s+", " ", str(title).strip())[:90]
        if (title and _topics_are_related(clean_topic, title))
        else clean_topic
    )
    fallbacks = _default_editorial_variants(clean_topic, effective_title)

    char_hoy = _load_char_prompt_en("EL_HOY")
    char_ahora = _load_char_prompt_en("EL_AHORA")
    char_manana = _load_char_prompt_en("EL_MANANA")

    ref_context = ""
    valid_refs = [r for r in (refs or []) if isinstance(r, dict) and r.get("title")]
    if valid_refs:
        ref_lines = [
            f"- Canal '{r.get('channel', '')}' ({int(r.get('views') or 0):,} vistas): «{str(r.get('title') or '')[:80]}»"
            for r in valid_refs[:3]
        ]
        ref_context = "\nVIDEOS REALES DEL TEMA EN YOUTUBE (solo como contexto temático, NO copiar textos ajenos):\n" + "\n".join(ref_lines) + "\n"

    prompt = (
        "Sos Director Creativo de Miniaturas YouTube para el canal Reinicia (@ReiniciaHoy), aplicando los datos REALES de rendimiento del canal (vidIQ):\n"
        f"TEMA EXACTO DEL VIDEO: «{clean_topic}»\n"
        f"TÍTULO DEL VIDEO: «{effective_title}»\n"
        f"{ref_context}\n"
        "REGLAS EMPÍRICAS OBLIGATORIAS DEL CANAL (NO NEGOCIABLES):\n"
        "- Las 3 variantes DEBEN ser 100% específicas sobre «" + clean_topic + "» (si el tema es 'GTA 6', mostrar elementos reales de GTA 6 / Vice City / joystick / pantalla; si es 'dormir', elementos de sueño; etc.).\n"
        "- PROHIBIDO juntar a los 3 personajes pastel con chispas IA (eso rindió mal). Máximo 1 personaje en A, dibujo 2D a mano en B, y 1 personaje expresivo (o 2 en contraste limpio si el tema lo pide) sobre la escena real del tema en C.\n"
        "- PROHIBIDO texto dentro de la imagen de Flow (`strictly no text in image, no letters, no words, no watermarks, 16:9 widescreen`). El texto lo agrega nuestro compositor aparte.\n"
        "- REGLA DE TEXTO (`thumb_text`, 2 a 3 palabras en español rioplatense MAYÚSCULAS): PROHIBIDO repetir las palabras del título y PROHIBIDO inventar números distintos al título (ej. jamás poner otro Día u otro número que contradiga el título). Usá golpes emocionales o brecha de curiosidad (ej. 'QUÉ DESPERDICIO', 'LA GRAN MENTIRA', 'EL ERROR REAL', 'ESTÁS ATRAPADO').\n"
        "- PROHIBIDO incluir códigos internos `EL_HOY`/`EL_AHORA`/`EL_MANANA` como texto literal en `flow_prompt_en`.\n"
        "- En A y C, MATAR el brillo plástico pidiendo explícitamente: `harsh single-source lateral chiaroscuro lighting, subtle matte clay-like imperfect texture (not glossy, not plastic), heavy 35mm film grain, full dark clothing`.\n\n"
        "DESCRIPCIÓN EXACTA DE PERSONAJES:\n"
        f"- EL_HOY: {char_hoy}\n"
        f"- EL_AHORA: {char_ahora}\n"
        f"- EL_MANANA: {char_manana}\n\n"
        "DISEÑÁ EXACTAMENTE ESTAS 3 VARIANTES:\n"
        "1) Variante A (`composition_type`: `dark_3d_18x`, `character`: `EL_HOY` o `EL_AHORA` — SOLO 1 personaje, `accent`: `red`, `text_placement`: `left`):\n"
        "   Replica la fórmula ganadora 18× del canal: primer plano dramático de UN solo personaje con emoción fuerte + sombra roja dura + luz lateral única + 1 objeto icónico real de «" + clean_topic + "» + espacio oscuro limpio a la izquierda.\n"
        "2) Variante B (`composition_type`: `hand_sketch_11x`, `character`: `NONE`, `accent`: `red`, `text_placement`: `top_center`):\n"
        "   Replica la fórmula 11× / outlier vidIQ: dibujo a mano en tiza/tinta blanca imperfecta sobre papel carbón mate texturado (`no 3D render`), escena antes/después específica de «" + clean_topic + "» con ojos/cejas muy expresivos y UNA flecha roja gruesa pintada a mano + espacio limpio arriba.\n"
        "3) Variante C (`composition_type`: `picsart_topic`, `character`: `EL_AHORA` o `EL_HOY`, `accent`: `yellow` o `teal`, `text_placement`: `bottom_left` o `top_center`):\n"
        "   Estilo collage PicsArt / YouTube viral: fondo colorido ligeramente desenfocado e inconfundible del mundo real de «" + clean_topic + "» + tu personaje al frente con emoción exagerada (tristeza/arrepentimiento/shock) y luz lateral de recorte dura + grano 35mm + espacio libre para 2–3 palabras.\n\n"
        'Devolvé SOLO JSON válido: {"variants":[{"variant_id":"A","composition_type":"dark_3d_18x","character":"EL_HOY","accent":"red","text_placement":"left","thumb_text":"","why_ctr":"","flow_prompt_en":""},{"variant_id":"B","composition_type":"hand_sketch_11x","character":"NONE","accent":"red","text_placement":"top_center","thumb_text":"","why_ctr":"","flow_prompt_en":""},{"variant_id":"C","composition_type":"picsart_topic","character":"EL_AHORA","accent":"yellow","text_placement":"bottom_left","thumb_text":"","why_ctr":"","flow_prompt_en":""}]}'
    )

    parsed = _call_gemini_json(prompt, temperature=0.45, timeout_ms=26_000)
    raw_vars = (parsed or {}).get("variants") if isinstance(parsed, dict) else None
    if not isinstance(raw_vars, list) or len(raw_vars) < 3:
        return fallbacks

    _bad_horror = re.compile(r"\b(killer|doll|knife|blood|horror|gore|zombie|weapon|monster|chucky|shirtless|bare\s*chest)\b", re.I)
    valid_placements = ("left", "top_center", "bottom_left", "split_top", "none")
    out: list[dict] = []
    for idx in range(3):
        rv = raw_vars[idx] if idx < len(raw_vars) and isinstance(raw_vars[idx], dict) else {}
        fb = fallbacks[idx]
        vid = fb["variant_id"]
        comp_type = fb["composition_type"]
        comp_lbl = fb["composition_label"]

        if idx == 1:
            # Variant B is ALWAYS pure 2D hand-drawn sketch (ZERO 3D character reference!)
            ch = "NONE"
        else:
            raw_ch = str(rv.get("character") or fb["character"]).upper().strip()
            ch = raw_ch if raw_ch in ("EL_AHORA", "EL_MANANA", "EL_HOY") else fb["character"]

        ac = str(rv.get("accent") or fb["accent"]).lower().strip()
        if ac not in _ACCENT_RGB:
            ac = fb["accent"]
        tp = str(rv.get("text_placement") or fb["text_placement"]).lower().strip()
        if tp not in valid_placements:
            tp = fb["text_placement"]

        fp = str(rv.get("flow_prompt_en") or "").strip()
        fp = _bad_horror.sub("", fp)
        fp = re.sub(r"\b(?:EL_AHORA|EL_MANANA|EL_HOY|PLANO_CONJUNTO)\b[:,]?\s*", "", fp).strip()
        if len(fp) < 45:
            fp = fb["flow_prompt_en"]
        else:
            if idx == 1:
                if "no 3d render" not in fp.lower():
                    fp += ", no 3D render"
            else:
                if "35mm film grain" not in fp.lower():
                    fp += ", subtle matte texture not glossy, 35mm film grain"
                if "full dark clothing" not in fp.lower():
                    fp += ", full dark clothing"
            if "no text in image" not in fp.lower():
                fp += ", strictly no text in image, no letters, no words, no watermarks, 16:9 widescreen"

        raw_txt = str(rv.get("thumb_text") if rv.get("thumb_text") is not None else fb["thumb_text"]).strip()
        safe_txt = (
            ""
            if tp == "none"
            else sanitize_thumb_text_against_title(raw_txt, title=effective_title, fallback=fb["thumb_text"])
        )

        item = {
            "variant_id": vid,
            "pattern_key": fb["pattern_key"],
            "composition_type": comp_type,
            "composition_label": comp_lbl,
            "pattern_label": fb["pattern_label"],
            "character": ch,
            "accent": ac,
            "visual_style": fb["visual_style"],
            "text_placement": tp,
            "thumb_text": safe_txt,
            "badge_top": "",
            "has_stakes": True,
            "why_ctr": str(rv.get("why_ctr") or fb["why_ctr"]).strip()[:220],
            "flow_prompt_en": fp,
        }
        # Only attach inspired_by if we have a REAL topic-matched reference video!
        if idx < len(valid_refs):
            r_obj = valid_refs[idx]
            item["inspired_by"] = {
                "video_id": r_obj.get("video_id", ""),
                "title": str(r_obj.get("title") or "")[:90],
                "channel": str(r_obj.get("channel") or ""),
                "views": int(r_obj.get("views") or 0),
                "language": str(r_obj.get("language") or "es"),
                "url": str(r_obj.get("url") or ""),
                "thumbnail": str(r_obj.get("thumbnail") or ""),
                "concept_es": f"Contexto real del tema «{clean_topic[:40]}» traducido a {comp_lbl}.",
            }
        out.append(item)
    return out


def build_three_thumbnail_variants(
    topic: str,
    title: str = "",
    research_data: dict | None = None,
    creator_mode: str = "creators",
) -> list[dict]:
    """Design 3 distinct A/B/C thumbnails (18x Dark 3D + 11x 2D Sketch + PicsArt Topic Scene) strictly matching `topic`."""
    clean_topic = re.sub(r"\s+", " ", str(topic or "disciplina y procrastinación").strip())[:140]
    effective_title = (
        re.sub(r"\s+", " ", str(title).strip())[:90]
        if (title and _topics_are_related(clean_topic, title))
        else clean_topic
    )
    mode = str(creator_mode or "creators").lower().strip()

    if mode != "fast":
        refs: list[dict] = []
        try:
            refs = _fetch_big_creator_thumbnail_refs(clean_topic, effective_title, research_data=research_data, count=3)
        except Exception:
            refs = []
        try:
            return _extract_creator_concepts_to_reinicia(clean_topic, effective_title, refs)
        except Exception:
            pass

    return _default_editorial_variants(clean_topic, effective_title)


def generate_three_thumbnails_pack(
    topic: str,
    title: str = "",
    carpeta: str = "",
    use_ai_bg: bool = False,
    overlay_text: bool = True,
    base_images_by_variant: dict[str, str] | None = None,
    variants_override: list[dict] | None = None,
    creator_mode: str = "creators",
) -> dict:
    """Generate 3 distinct A/B/C 1280x720 thumbnails, score each 1-100 across the 5 rubric criteria, and rank."""
    research = _read_json(SEO_CACHE_PATH, {}) or {}
    eval_topic = str(topic or research.get("topic") or title or "disciplina y neurociencia").strip()
    raw_title = str(title or "").strip()
    eval_title = raw_title if (raw_title and _topics_are_related(eval_topic, raw_title)) else eval_topic
    variants = (
        list(variants_override)
        if variants_override
        else build_three_thumbnail_variants(eval_topic, eval_title, research, creator_mode=creator_mode)
    )

    # Only use project media scenes as local fallback if the project's topic actually matches eval_topic!
    proj_matches_topic = False
    if carpeta and os.path.isdir(carpeta) and not base_images_by_variant:
        pj = _read_json(os.path.join(carpeta, "proyecto.json"), {}) or {}
        pj_topic = str((pj.get("idea") or {}).get("tema") or os.path.basename(carpeta))
        proj_matches_topic = _topics_are_related(eval_topic, pj_topic)
    scene_fallbacks = _pick_project_scene_images(carpeta, count=3) if proj_matches_topic else []

    generated: list[dict] = []
    for idx, v in enumerate(variants[:3]):
        vid = str(v.get("variant_id") or chr(65 + idx))
        v_char = str(v.get("character") or "EL_HOY").upper()
        base_img = (base_images_by_variant or {}).get(vid)
        if not base_img and v_char != "NONE" and idx < len(scene_fallbacks):
            base_img = scene_fallbacks[idx]
        res = generate_thumbnail_png(
            thumb_text=str(v.get("thumb_text") or ""),
            character=v_char,
            accent=str(v.get("accent") or "auto"),
            topic=eval_topic,
            badge_top=str(v.get("badge_top") or ""),
            use_ai_bg=use_ai_bg,
            visual_style=str(v.get("visual_style") or v.get("pattern_key") or "curiosity_gap"),
            save_to_project_dir=None,
            custom_flow_prompt=str(v.get("flow_prompt_en") or ""),
            base_image_path=base_img,
            overlay_text=overlay_text,
            title_for_rubric=eval_title,
            pattern_key=str(v.get("pattern_key") or ""),
            has_stakes=bool(v.get("has_stakes")),
            text_placement=str(v.get("text_placement") or "left"),
            source_thumb_url=str(v.get("source_thumb_url") or (v.get("inspired_by") or {}).get("thumbnail") or ""),
        )
        res["variant_id"] = vid
        res["pattern_label"] = str(v.get("pattern_label") or vid)
        res["composition_type"] = str(v.get("composition_type") or "")
        res["composition_label"] = str(v.get("composition_label") or "")
        res["text_placement"] = str(v.get("text_placement") or "left")
        res["why_ctr"] = str(v.get("why_ctr") or "")
        if isinstance(v.get("inspired_by"), dict):
            res["inspired_by"] = v["inspired_by"]
        generated.append(res)

    generated.sort(key=lambda x: int(x.get("score_1_100") or 0), reverse=True)
    for rank, item in enumerate(generated, start=1):
        item["rank"] = rank
        item["is_winner"] = (rank == 1)

    winner = generated[0] if generated else None
    if winner and carpeta and os.path.isdir(carpeta) and winner.get("path") and os.path.isfile(winner["path"]):
        shutil.copy2(winner["path"], os.path.join(carpeta, "miniatura_final.png"))
        # Save clean text-free Flow art alongside for optional 0:00 Ken Burns hook continuity in Remotion!
        clean_base = str(winner.get("base_image_path") or "")
        if clean_base and os.path.isfile(clean_base) and winner.get("source_engine") == "flow_extension":
            try:
                shutil.copy2(clean_base, os.path.join(carpeta, "miniatura_base_limpia.png"))
            except OSError:
                pass

    score_rep = None
    if winner:
        score_rep = _persist_thumbnail_into_project_and_cache(
            thumb_res=winner,
            carpeta=carpeta,
            title=eval_title,
            thumb_text=winner.get("thumb_text") or "",
            topic=eval_topic,
        )
        if isinstance(research, dict) and research.get("ok"):
            research = _read_json(SEO_CACHE_PATH, {}) or research
            research["ab_thumbnails"] = generated
            media_tools.atomic_write_json(SEO_CACHE_PATH, research, indent=2)

    return {
        "ok": True,
        "topic": eval_topic,
        "title": eval_title,
        "creator_mode": creator_mode,
        "variants": variants,
        "thumbnails": generated,
        "winner": winner,
        "score_report": score_rep,
    }


def dispatch_three_thumbnails_to_flow(
    topic: str,
    title: str = "",
    carpeta: str = "",
    overlay_text: bool = True,
    creator_mode: str = "creators",
    variants_override: list[dict] | None = None,
) -> dict:
    """Queue all 3 A/B/C creator-inspired thumbnail prompts into Chrome Flow (:5050) for HD generation + 1-100 ranking."""
    research = _read_json(SEO_CACHE_PATH, {}) or {}
    eval_topic = str(topic or research.get("topic") or title or "disciplina y neurociencia").strip()
    eval_title = str(title or research.get("active_title") or eval_topic).strip()
    variants = (
        list(variants_override)
        if variants_override
        else build_three_thumbnail_variants(eval_topic, eval_title, research, creator_mode=creator_mode)
    )
    job = flow_integration.send_three_thumbnails_to_flow(variants, replace_active=True)
    meta = {
        **job,
        "mode": "ab3",
        "creator_mode": creator_mode,
        "topic": eval_topic,
        "title": eval_title,
        "carpeta": carpeta,
        "overlay_text": bool(overlay_text),
        "variants": variants,
        "created_at": datetime.now().strftime("%H:%M:%S"),
    }
    os.makedirs(SEO_FLOW_JOBS_DIR, exist_ok=True)
    media_tools.atomic_write_json(os.path.join(SEO_FLOW_JOBS_DIR, f"{job['folder']}.json"), meta, indent=2)
    return meta


def poll_three_flow_thumbnails(folder: str, overrides: dict | None = None) -> dict:
    """Check if Flow finished all 3 A/B/C renders, composite, score 1-100 across the 5 rubric criteria & rank."""
    clean_folder = os.path.basename(str(folder or "").strip())
    job_path = os.path.join(SEO_FLOW_JOBS_DIR, f"{clean_folder}.json")
    meta = _read_json(job_path, {}) or {}
    if overrides and isinstance(overrides, dict):
        for k in ("carpeta", "topic", "title"):
            if overrides.get(k):
                meta[k] = overrides[k]
        if "overlay_text" in overrides:
            meta["overlay_text"] = bool(overrides["overlay_text"])

    dest_dir = os.path.join(SEO_FLOW_JOBS_DIR, f"{clean_folder}_ab3")
    res_poll = flow_integration.poll_three_flow_thumbnails_result(clean_folder, dest_dir, count=3)
    if res_poll.get("status") != "ready":
        return {"ok": True, **res_poll, "folder": clean_folder}

    variants = meta.get("variants") or build_three_thumbnail_variants(meta.get("topic") or "", meta.get("title") or "")
    paths = res_poll.get("paths") or []
    base_map = {}
    for idx, v in enumerate(variants[:3]):
        if idx < len(paths):
            base_map[str(v.get("variant_id") or chr(65 + idx))] = paths[idx]

    pack = generate_three_thumbnails_pack(
        topic=str(meta.get("topic") or ""),
        title=str(meta.get("title") or ""),
        carpeta=str(meta.get("carpeta") or ""),
        use_ai_bg=False,
        overlay_text=bool(meta.get("overlay_text", True)),
        base_images_by_variant=base_map,
        variants_override=variants,
    )
    return {
        "ok": True,
        "status": "ready",
        "folder": clean_folder,
        **pack,
    }


def select_winning_thumbnail(filename: str, carpeta: str = "", title: str = "", thumb_text: str = "") -> dict:
    """Save the user's chosen A/B/C thumbnail to miniatura_final.png & recompute packaging 1-100 score."""
    safe = os.path.basename(str(filename or "").strip())
    src = os.path.realpath(os.path.join(SEO_THUMBS_DIR, safe))
    base = os.path.realpath(SEO_THUMBS_DIR)
    if not safe or os.path.commonpath([base, src]) != base or not os.path.isfile(src):
        raise FileNotFoundError("No encontré esa miniatura generada.")

    if carpeta and os.path.isdir(carpeta):
        shutil.copy2(src, os.path.join(carpeta, "miniatura_final.png"))

    rubric = evaluate_thumbnail_rubric_0_100(src, title=title, thumb_text=thumb_text)
    vis = dict(rubric["telemetry"])
    vis["filename"] = safe
    vis["rubric_score"] = rubric["score_1_100"]
    thumb_stub = {
        "filename": safe,
        "url": f"/api/seo/thumbnail/{safe}",
        "path": src,
        "source_engine": "ab_selected",
        "visual_telemetry": vis,
        "rubric_report": rubric,
    }
    score_rep = _persist_thumbnail_into_project_and_cache(
        thumb_res=thumb_stub,
        carpeta=carpeta,
        title=title,
        thumb_text=thumb_text,
    )
    return {"ok": True, "thumbnail": thumb_stub, "score_report": score_rep}


def _persist_thumbnail_into_project_and_cache(
    thumb_res: dict,
    carpeta: str = "",
    title: str = "",
    thumb_text: str = "",
    tags_input: str | list[str] = "",
    upload_day: str = "",
    upload_hour: str = "",
    topic: str = "",
) -> dict:
    """Persist final thumbnail telemetry & recalculated 1-100 score into SEO cache and project JSON/MD."""
    research = _read_json(SEO_CACHE_PATH, {}) or {}
    win = research.get("upload_windows") or {}
    eval_topic = str(topic or research.get("topic") or title or "").strip()
    eval_title = str(title or research.get("active_title") or eval_topic).strip()
    eval_thumb = str(thumb_text or research.get("active_thumb_text") or "NO ES PEREZA").strip()
    eval_tags = tags_input if tags_input else (research.get("active_tags_csv") or "")
    score_rep = score_packaging_0_100(
        topic=eval_topic,
        title=eval_title,
        thumb_text=eval_thumb,
        tags_input=eval_tags,
        upload_day=upload_day or win.get("best_day", ""),
        upload_hour=upload_hour or win.get("recommended_hour_24h", ""),
        research_data=research,
        thumb_visual=thumb_res.get("visual_telemetry"),
    )
    if isinstance(research, dict) and research.get("ok"):
        research["score_report"] = score_rep
        research["generated_thumb_telemetry"] = thumb_res.get("visual_telemetry")
        research["active_thumb_url"] = thumb_res.get("url")
        media_tools.atomic_write_json(SEO_CACHE_PATH, research, indent=2)

    if carpeta and os.path.isdir(carpeta) and os.path.isfile(os.path.join(carpeta, "proyecto.json")):
        pj_path = os.path.join(carpeta, "proyecto.json")
        pj = _read_json(pj_path, {}) or {}
        emp = pj.get("empaque") if isinstance(pj.get("empaque"), dict) else {}
        proj_thumb_api = f"/api/project/thumbnail?carpeta={quote_plus(carpeta)}&t={int(datetime.now().timestamp())}"
        emp.update({
            "miniatura_final_archivo": thumb_res.get("filename"),
            "miniatura_final_url": thumb_res.get("url"),
            "miniatura_proyecto_url": proj_thumb_api,
            "score_total": score_rep["score_total"],
            "score_report": score_rep,
            "source_engine": thumb_res.get("source_engine", "flow_extension"),
        })
        media_tools.atomic_write_json(os.path.join(carpeta, "empaque_seo.json"), emp, indent=2)
        pj["empaque"] = emp
        media_tools.atomic_write_json(pj_path, pj, indent=2)

    return score_rep


def dispatch_thumbnail_to_flow(
    flow_prompt_en: str,
    character: str = "EL_HOY",
    carpeta: str = "",
    thumb_text: str = "NO ES PEREZA",
    badge_top: str = "",
    accent: str = "auto",
    visual_style: str = "spotlight",
    overlay_text: bool = True,
    topic: str = "",
    source_thumb_url: str = "",
) -> dict:
    """Dispatch faithful thumbnail clone + character-swap instruction directly to Flow Chrome Extension (:5050)."""
    job = flow_integration.send_thumbnail_to_flow(
        prompt_en=flow_prompt_en,
        character=character,
        project_path=carpeta,
        replace_active=True,
        source_thumb_url=source_thumb_url,
    )
    meta = {
        **job,
        "carpeta": carpeta,
        "thumb_text": thumb_text,
        "badge_top": badge_top,
        "accent": accent,
        "visual_style": visual_style,
        "overlay_text": bool(overlay_text),
        "topic": topic,
        "created_at": datetime.now().strftime("%H:%M:%S"),
    }
    os.makedirs(SEO_FLOW_JOBS_DIR, exist_ok=True)
    media_tools.atomic_write_json(os.path.join(SEO_FLOW_JOBS_DIR, f"{job['folder']}.json"), meta, indent=2)
    return meta


def poll_and_finalize_flow_thumbnail(folder: str, overrides: dict | None = None) -> dict:
    """Check if Flow downloaded the 16:9 render; finalize PNG, audit pixels, and update 1-100 score."""
    clean_folder = os.path.basename(str(folder or "").strip())
    job_path = os.path.join(SEO_FLOW_JOBS_DIR, f"{clean_folder}.json")
    meta = _read_json(job_path, {}) or {}
    if overrides and isinstance(overrides, dict):
        for k in ("carpeta", "thumb_text", "badge_top", "accent", "visual_style", "topic"):
            if overrides.get(k):
                meta[k] = overrides[k]
        if "overlay_text" in overrides:
            meta["overlay_text"] = bool(overrides["overlay_text"])

    dest_base = os.path.join(SEO_FLOW_JOBS_DIR, f"{clean_folder}_raw.png")
    res_poll = flow_integration.poll_flow_thumbnail_result(clean_folder, dest_base)
    if res_poll.get("status") != "ready":
        return {"ok": True, **res_poll, "folder": clean_folder}

    carp = str(meta.get("carpeta") or "").strip()
    thumb_res = generate_thumbnail_png(
        thumb_text=str(meta.get("thumb_text") or "NO ES PEREZA"),
        character=str(meta.get("character") or "EL_HOY"),
        accent=str(meta.get("accent") or "auto"),
        topic=str(meta.get("topic") or ""),
        badge_top=str(meta.get("badge_top") or ""),
        use_ai_bg=False,
        visual_style=str(meta.get("visual_style") or "spotlight"),
        save_to_project_dir=carp if carp and os.path.isdir(carp) else None,
        custom_flow_prompt=str(meta.get("prompt") or ""),
        base_image_path=res_poll["base_path"],
        overlay_text=bool(meta.get("overlay_text", True)),
    )
    score_rep = _persist_thumbnail_into_project_and_cache(
        thumb_res=thumb_res,
        carpeta=carp,
        title=str((overrides or {}).get("title") or ""),
        thumb_text=str(meta.get("thumb_text") or ""),
        tags_input=(overrides or {}).get("tags") or "",
        upload_day=str((overrides or {}).get("upload_day") or ""),
        upload_hour=str((overrides or {}).get("upload_hour") or ""),
        topic=str(meta.get("topic") or ""),
    )
    return {
        "ok": True,
        "status": "ready",
        "folder": clean_folder,
        "thumbnail": thumb_res,
        "score_report": score_rep,
    }


# -------------------- Final Video Review Approval ("Okey Revisión -> Todo SEO & Miniatura") --------------------

def _extract_project_chapters_and_hook(carpeta: str, pj: dict) -> tuple[str, str]:
    """Read real script opening hook + chapter timestamps from finished project files."""
    hook_txt = ""
    gl = os.path.join(carpeta, "guion_para_ElevenLabs.txt")
    if os.path.isfile(gl):
        try:
            with open(gl, encoding="utf-8") as fh:
                hook_txt = fh.read(500).strip()
        except OSError:
            pass
    if not hook_txt and isinstance(pj.get("partes_guion"), list) and pj["partes_guion"]:
        p0 = pj["partes_guion"][0]
        hook_txt = str(p0.get("texto") or p0.get("guion") or "")[:450]

    partes = pj.get("partes_guion") or []
    dur_min = float(pj.get("duracion_estimada_min") or (pj.get("idea") or {}).get("minutos") or 12)
    chap_lines = []
    if partes:
        total_sec = int(max(300, dur_min * 60))
        step = total_sec // max(1, len(partes))
        for idx, pt in enumerate(partes[:10]):
            t_sec = idx * step
            mm, ss = divmod(t_sec, 60)
            lbl = str(pt.get("bloque") or pt.get("titulo") or pt.get("fase") or f"Parte {idx + 1}").strip()[:48]
            chap_lines.append(f"{mm:02d}:{ss:02d} {lbl}")
    else:
        existing_emp = pj.get("empaque") if isinstance(pj.get("empaque"), dict) else {}
        if existing_emp.get("timestamps_reales"):
            return str(existing_emp["timestamps_reales"]), hook_txt
    return "\n".join(chap_lines), hook_txt


def approve_video_build_packaging(
    carpeta: str,
    use_ai_bg: bool = False,
    custom_title: str = "",
    custom_thumb_text: str = "",
    send_to_flow: bool = True,
    overlay_text: bool = True,
    creator_mode: str = "creators",
) -> dict:
    """Final workflow step: mark video OK, run deep YouTube/visual research, build SEO, render PNG & order Flow."""
    pj_path = os.path.join(carpeta, "proyecto.json")
    pj = _read_json(pj_path, None)
    if not isinstance(pj, dict):
        raise ValueError("El proyecto no contiene proyecto.json válido.")

    idea = pj.get("idea") or {}
    existing_emp = pj.get("empaque") if isinstance(pj.get("empaque"), dict) else {}
    topic = re.sub(
        r"\s+",
        " ",
        str(idea.get("tema") or existing_emp.get("titulo_ganador") or os.path.basename(carpeta)).strip(),
    )[:140]
    chapters_txt, script_hook = _extract_project_chapters_and_hook(carpeta, pj)

    # 1. Full Live OAuth YouTube + Deep Multimodal Thumbnail Research
    research = research_topic_seo(
        topic=topic,
        draft_title=custom_title or "",
        draft_thumb_text=custom_thumb_text or "",
        script_hook=script_hook,
        chapters_txt=chapters_txt,
    )

    # 2. Refresh Title & Thumbnail 24/7 Radar for this topic so user also sees viral alternatives alongside
    try:
        radar_pack = get_seo_thumbnail_radar(topic=topic, force=True)
    except Exception:
        radar_pack = {"ok": False, "items": []}

    # 3. Generate 3 distinct A/B/C 1280x720 PNGs scored 1-100 across the 5 rubric criteria
    win = research.get("upload_windows") or {}
    final_title = str(custom_title or research.get("active_title") or topic).strip()
    vr = research.get("visual_research") or {}
    ab_pack = generate_three_thumbnails_pack(
        topic=topic,
        title=final_title,
        carpeta=carpeta,
        use_ai_bg=use_ai_bg,
        overlay_text=overlay_text,
        creator_mode=creator_mode,
    )
    thumb_res = ab_pack.get("winner") or {}
    ab_thumbs = ab_pack.get("thumbnails") or []
    thumb_txt_final = str(custom_thumb_text or thumb_res.get("thumb_text") or research.get("active_thumb_text") or "3 AM vs 7 AM").strip()
    master_flow_prompt = str(thumb_res.get("flow_prompt") or vr.get("master_flow_prompt") or "").strip()

    # 3b. Automatically send the 3 A/B/C creator-inspired prompts to Flow Chrome Extension (:5050) if connected
    flow_job = None
    if send_to_flow and flow_integration.get_status().get("connected"):
        try:
            flow_job = dispatch_three_thumbnails_to_flow(
                topic=topic,
                title=final_title,
                carpeta=carpeta,
                overlay_text=overlay_text,
                creator_mode=creator_mode,
                variants_override=ab_pack.get("variants"),
            )
        except Exception as exc:
            flow_job = {"ok": False, "error": str(exc)}

    # 4. Recompute final 1-100 score anchored with the winning thumbnail's real pixel telemetry!
    final_tags_list = list(research.get("tags_pack", {}).get("tags_list") or [])
    final_score = score_packaging_0_100(
        topic=topic,
        title=final_title,
        thumb_text=thumb_txt_final,
        tags_input=final_tags_list,
        upload_day=win.get("best_day", ""),
        upload_hour=win.get("recommended_hour_24h", ""),
        research_data=research,
        thumb_visual=thumb_res.get("visual_telemetry"),
    )
    research["score_report"] = final_score
    research["generated_thumb_telemetry"] = thumb_res.get("visual_telemetry")
    research["active_thumb_url"] = thumb_res.get("url")
    research["ab_thumbnails"] = ab_thumbs
    media_tools.atomic_write_json(SEO_CACHE_PATH, research, indent=2)

    # 5. Persist complete empaque_seo.json + empaque_seo.md + proyecto.json + eternal memory
    ts_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    proj_thumb_api = f"/api/project/thumbnail?carpeta={quote_plus(carpeta)}&t={int(datetime.now().timestamp())}"
    empaque_full = {
        **existing_emp,
        "titulo_ganador": final_title,
        "candidatos_titulo": [t["title"] for t in research.get("scored_titles", [])],
        "descripcion_seo": research.get("seo_description") or existing_emp.get("descripcion_seo") or "",
        "timestamps_reales": chapters_txt or existing_emp.get("timestamps_reales") or "",
        "tags_youtube_sugeridas": final_tags_list,
        "tags_csv": research.get("active_tags_csv") or "",
        "miniaturas": ab_thumbs or research.get("thumbnail_concepts") or [],
        "miniatura_final_archivo": thumb_res.get("filename"),
        "miniatura_final_url": thumb_res.get("url"),
        "miniatura_proyecto_url": proj_thumb_api,
        "flow_prompt_miniatura": master_flow_prompt,
        "score_total": final_score["score_total"],
        "score_report": final_score,
        "upload_windows": win,
        "visual_research": research.get("visual_research"),
        "aprobado_en": ts_now,
    }
    media_tools.atomic_write_json(os.path.join(carpeta, "empaque_seo.json"), empaque_full, indent=2)

    md_lines = [
        f"# Empaque SEO & Miniatura Final — {final_title}",
        f"**Puntaje YouTube Real:** {final_score['score_total']}/100 ({final_score['verdict']})",
        f"**Mejor momento de subida (ART):** {win.get('best_day', 'Jueves')} · {win.get('best_hour_slot', '18:00–20:00 ART')}",
        f"**Miniatura Ganadora:** {thumb_res.get('filename')} (Rúbrica 1-100: {thumb_res.get('score_1_100', '-')}/100)",
        f"**Orden Maestra Google Flow:** {master_flow_prompt}",
        "",
        "## Descripción SEO",
        empaque_full["descripcion_seo"],
        "",
        "## Tags Reales (YouTube OAuth Competidores)",
        empaque_full["tags_csv"],
    ]
    if empaque_full["timestamps_reales"]:
        md_lines.extend(["", "## Capítulos", empaque_full["timestamps_reales"]])
    with open(os.path.join(carpeta, "empaque_seo.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md_lines))

    pj["empaque"] = empaque_full
    pj["revision_aprobada"] = True
    pj["revision_aprobada_en"] = ts_now
    media_tools.atomic_write_json(pj_path, pj, indent=2)

    try:
        memoria_studio.record_video_event(
            carpeta,
            event="completado",
            extra={"titulo_ganador": final_title, "seo_score": final_score["score_total"]},
        )
    except Exception:
        pass

    return {
        "ok": True,
        "carpeta": carpeta,
        "topic": topic,
        "revision_aprobada": True,
        "revision_aprobada_en": ts_now,
        "empaque": empaque_full,
        "research": research,
        "thumbnail": thumb_res,
        "ab_thumbnails": ab_thumbs,
        "radar": radar_pack,
        "flow_job": flow_job,
    }
