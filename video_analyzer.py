"""Exact YouTube script & structure extractor + Reinicia 3-character adaptation blueprint."""

from __future__ import annotations

import glob
import html
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import requests

import media_tools
import radar
import youtube_oauth

D = os.path.dirname(os.path.abspath(__file__))
EXTRACTED_DIR = os.path.join(D, "work", "extracted_scripts")

_YT_RATE_LOCK = threading.Lock()
_YT_LAST_HIT_TS = 0.0


def _throttle_yt_request(min_gap_sec: float = 3.5) -> None:
    """Space out uncached yt-dlp calls so YouTube never sees rapid bursts from the same IP."""
    global _YT_LAST_HIT_TS
    with _YT_RATE_LOCK:
        now = time.monotonic()
        wait = (_YT_LAST_HIT_TS + min_gap_sec) - now
        if wait > 0:
            time.sleep(wait)
        _YT_LAST_HIT_TS = time.monotonic()

_YT_ID_RE = re.compile(
    r"(?:(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/))([A-Za-z0-9_-]{11})|^([A-Za-z0-9_-]{11})$"
)


def extract_video_id(url_or_id: str) -> str:
    """Validate and extract an 11-character YouTube video ID from URL or raw ID."""
    raw = str(url_or_id or "").strip()
    m = _YT_ID_RE.search(raw)
    if not m:
        raise ValueError("URL o ID de video de YouTube no válido.")
    return m.group(1) or m.group(2)


def format_timecode(seconds: float | int) -> str:
    sec = max(0, int(round(float(seconds or 0))))
    hrs, rem = divmod(sec, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:02d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


def _clean_caption_text(text: str) -> str:
    txt = html.unescape(str(text or ""))
    txt = re.sub(r"<[^>]+>", " ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    return txt


def _group_segments(raw_chunks: list[tuple[float, str]], bucket_sec: float = 20.0) -> list[dict]:
    """Combine incremental caption tokens into clean readable timestamped blocks."""
    segments: list[dict] = []
    cur_start: float | None = None
    cur_parts: list[str] = []

    def _flush() -> None:
        nonlocal cur_start, cur_parts
        if cur_start is None or not cur_parts:
            return
        joined = re.sub(r"\s+", " ", " ".join(cur_parts)).strip()
        if joined:
            segments.append({
                "start_sec": round(cur_start, 1),
                "timecode": format_timecode(cur_start),
                "text": joined,
            })
        cur_start = None
        cur_parts = []

    for start_sec, piece in raw_chunks:
        clean = _clean_caption_text(piece)
        if not clean or clean == "\n":
            continue
        if cur_start is None:
            cur_start = start_sec
        cur_parts.append(clean)
        ends_sentence = clean.endswith((".", "?", "!")) and (start_sec - cur_start) >= 10.0
        if (start_sec - cur_start) >= bucket_sec or ends_sentence:
            _flush()
    _flush()
    return segments


def _parse_json3_segments(path: str) -> list[dict]:
    with open(path, encoding="utf-8", errors="replace") as fh:
        payload = json.load(fh)
    chunks: list[tuple[float, str]] = []
    for ev in payload.get("events") or []:
        segs = ev.get("segs")
        if not isinstance(segs, list):
            continue
        line = "".join(str(s.get("utf8") or "") for s in segs).replace("\n", " ").strip()
        if not line:
            continue
        t_sec = float(ev.get("tStartMs", 0)) / 1000.0
        chunks.append((t_sec, line))
    return _group_segments(chunks)


def _vtt_time_to_sec(stamp: str) -> float:
    parts = stamp.replace(",", ".").strip().split(":")
    try:
        if len(parts) == 3:
            return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
        if len(parts) == 2:
            return int(parts[0]) * 60 + float(parts[1])
    except ValueError:
        pass
    return 0.0


def _parse_vtt_or_srt_segments(path: str) -> list[dict]:
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    chunks: list[tuple[float, str]] = []
    cur_t = 0.0
    last_seen = ""
    ts_re = re.compile(r"(\d{1,2}:)?\d{2}:\d{2}[.,]\d{3}\s*-->")
    for raw in lines:
        ln = raw.strip()
        if not ln or ln == "WEBVTT" or ln.startswith(("Kind:", "Language:", "NOTE", "STYLE")) or ln.isdigit():
            continue
        if ts_re.search(ln):
            cur_t = _vtt_time_to_sec(ln.split("-->")[0].strip())
            continue
        clean = _clean_caption_text(ln)
        if not clean or clean == last_seen:
            continue
        # Remove overlapping prefix from rolling VTT captions
        if last_seen and clean.startswith(last_seen):
            delta = clean[len(last_seen) :].strip()
            last_seen = clean
            clean = delta
        else:
            last_seen = clean
        if clean:
            chunks.append((cur_t, clean))
    return _group_segments(chunks)


def _pick_best_subtitle_file(folder: str, vid: str) -> tuple[str | None, str]:
    files = sorted(os.listdir(folder))
    priority_langs = ("es-orig", "es-419", "es-AR", "es-MX", "es-ES", "es", "en-orig", "en")
    priority_exts = (".json3", ".vtt", ".srt")
    best_score = -1
    best_path = None
    best_lang = ""
    for fn in files:
        if not fn.startswith(vid):
            continue
        ext = os.path.splitext(fn)[1].lower()
        if ext not in priority_exts:
            continue
        parts = fn.split(".")
        lang = parts[1] if len(parts) >= 3 else "es"
        lang_score = 100 - priority_langs.index(lang) if lang in priority_langs else (40 if lang.startswith("es") else 10)
        ext_score = 20 - priority_exts.index(ext) * 5
        score = lang_score + ext_score
        if score > best_score:
            best_score = score
            best_path = os.path.join(folder, fn)
            best_lang = lang
    return best_path, best_lang


def _sample_transcript_for_analysis(script_ts: str, max_chars: int = 9500) -> str:
    """Trim huge transcripts proportionally across start/middle/end so AI analysis never times out."""
    text = str(script_ts or "").strip()
    if len(text) <= max_chars:
        return text
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) <= 12:
        return text[:max_chars]
    head_budget = int(max_chars * 0.38)
    tail_budget = int(max_chars * 0.24)
    mid_budget = max_chars - head_budget - tail_budget

    head_lines: list[str] = []
    acc = 0
    head_end = 0
    for idx, ln in enumerate(lines):
        if acc + len(ln) + 1 > head_budget and head_lines:
            break
        head_lines.append(ln)
        acc += len(ln) + 1
        head_end = idx + 1

    tail_lines: list[str] = []
    acc = 0
    tail_start = len(lines)
    for idx in range(len(lines) - 1, head_end - 1, -1):
        ln = lines[idx]
        if acc + len(ln) + 1 > tail_budget and tail_lines:
            break
        tail_lines.append(ln)
        acc += len(ln) + 1
        tail_start = idx
    tail_lines.reverse()

    mid_lines: list[str] = []
    mid_pool = lines[head_end:tail_start]
    if mid_pool and mid_budget > 200:
        step = max(1, len(mid_pool) // max(1, min(len(mid_pool), 18)))
        acc = 0
        for ln in mid_pool[::step]:
            if acc + len(ln) + 1 > mid_budget:
                break
            mid_lines.append(ln)
            acc += len(ln) + 1

    parts = ["\n".join(head_lines)]
    if mid_lines:
        parts.append("... [RESUMEN CRONOLÓGICO DEL DESARROLLO] ...\n" + "\n".join(mid_lines))
    if tail_lines:
        parts.append("... [CIERRE DEL VIDEO] ...\n" + "\n".join(tail_lines))
    return "\n".join(parts)[:max_chars]


def _deterministic_structure_fallback(meta: dict, chapters: list[dict], segments: list[dict] | None) -> dict:
    """Guarantee structured extraction from real chapters/segments if every LLM backend fails."""
    segs = list(segments or [])
    dur_sec = int(meta.get("duration") or (segs[-1].get("start_sec", 0) if segs else 0) or 600)
    title = str(meta.get("title") or "Video de referencia").strip()
    hook_lit = str(segs[0].get("text") or "").strip()[:220] if segs else ""
    roles_cycle = ("EL_AHORA", "EL_MANANA", "EL_HOY")
    bloques: list[dict] = []

    if chapters:
        for idx, ch in enumerate(chapters[:10], start=1):
            t_ini = ch.get("start") or format_timecode((idx - 1) * (dur_sec / max(1, len(chapters[:10]))))
            t_fin = ch.get("end") or format_timecode(idx * (dur_sec / max(1, len(chapters[:10]))))
            extract = ""
            if segs:
                seg_idx = min(len(segs) - 1, int((idx - 1) * len(segs) / max(1, len(chapters[:10]))))
                extract = str(segs[seg_idx].get("text") or "")[:200]
            bloques.append({
                "bloque_num": idx,
                "rol": "Hook / Dolor" if idx == 1 else ("Cierre / Protocolo" if idx == len(chapters[:10]) else f"Capítulo {idx}"),
                "timecode_inicio": t_ini,
                "timecode_fin": t_fin,
                "titulo": str(ch.get("title") or f"Bloque {idx}")[:90],
                "objetivo_retencion": "Sostener tensión narrativa y claridad práctica.",
                "extracto_clave": extract or hook_lit,
                "tecnica_narrativa": "Progresión por capítulos reales",
                "mejora_reinicia": "Contrastar con mecanismo neurobiológico concreto y protocolo físico de 15 min.",
                "personaje_reinicia": roles_cycle[(idx - 1) % 3],
            })
    else:
        n_blk = min(8, max(3, len(segs) // 3 or 4))
        step = max(1, len(segs) // n_blk) if segs else 1
        for idx in range(1, n_blk + 1):
            s_i = min(len(segs) - 1, (idx - 1) * step) if segs else 0
            e_i = min(len(segs) - 1, idx * step) if segs else 0
            t_ini = segs[s_i].get("timecode", "00:00") if segs else format_timecode((idx - 1) * (dur_sec / n_blk))
            t_fin = segs[e_i].get("timecode", format_timecode(dur_sec)) if segs else format_timecode(idx * (dur_sec / n_blk))
            extract = str(segs[s_i].get("text") or "")[:220] if segs else ""
            bloques.append({
                "bloque_num": idx,
                "rol": "Hook / Dolor" if idx == 1 else ("Protocolo Final" if idx == n_blk else f"Desarrollo {idx}"),
                "timecode_inicio": t_ini,
                "timecode_fin": t_fin,
                "titulo": f"{extract[:52]}..." if len(extract) > 52 else (extract or f"Bloque {idx}"),
                "objetivo_retencion": "Mantener ritmo y tensión sin relleno.",
                "extracto_clave": extract or hook_lit,
                "tecnica_narrativa": "Escena cotidiana → mecanismo → acción",
                "mejora_reinicia": "Llevarlo a diálogo/contraste entre El Ahora, El Mañana y El Hoy.",
                "personaje_reinicia": roles_cycle[(idx - 1) % 3],
            })

    return {
        "tema_central": title,
        "promesa_central": hook_lit or f"Cómo aplicar las claves prácticas de «{title}».",
        "hook_literal": hook_lit or title,
        "hook_mejorado_reinicia": f"Si sentís que sabés lo que tenés que hacer pero igual postergás: {hook_lit[:140]}",
        "formula_retencion": "Gancho cotidiano -> diagnóstico del hábito -> protocolo accionable.",
        "brechas_del_original": "Falta puente visual entre la fricción emocional inmediata (El Ahora) y el protocolo físico diario (El Hoy).",
        "mejoras_exclusivas": [
            "Explicación neurobiológica clara sin tecnicismos vacíos",
            "Contrapunto visual con El Ahora, El Mañana y El Hoy",
            "Regla ejecutable de 15 minutos sin fuerza de voluntad",
            "Resumen táctico visual con Remotion y subtítulos palabra por palabra",
        ],
        "cta_cierre": "Aplicá el primer bloque de 15 minutos hoy mismo antes de cerrar el día.",
        "tema_adaptado_reinicia": title,
        "pilar_reinicia": "Disciplina",
        "bloques": bloques,
        "_analysis_source": "deterministic_fallback",
    }


def _direct_gemini_structure(prompt: str) -> dict | None:
    """Fallback directo con google.genai usando los modelos Gemini verificados."""
    env = youtube_oauth._read_env()
    gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    if not gk:
        return None
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=gk, http_options=types.HttpOptions(timeout=45_000))
    for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite", "gemini-flash-lite-latest"):
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
            )
            txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip())
            parsed = json.loads(txt)
            if isinstance(parsed, dict) and isinstance(parsed.get("bloques"), list) and parsed["bloques"]:
                parsed["_analysis_source"] = f"google/{model_name}"
                return parsed
        except Exception:
            continue
    return None


def fetch_top_audience_questions(video_id: str, limit: int = 12) -> list[str]:
    """Low-quota (1 unit) YouTube Data API v3 commentThreads.list miner for viewer questions & objections."""
    vid = str(video_id or "").strip()
    if not vid:
        return []
    env_vals = radar._env_local() if hasattr(radar, "_env_local") else {}
    yt_key = os.environ.get("YOUTUBE_API_KEY") or env_vals.get("YOUTUBE_API_KEY", "")
    if not yt_key:
        return []
    try:
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/commentThreads",
            params={
                "part": "snippet",
                "videoId": vid,
                "order": "relevance",
                "maxResults": 30,
                "textFormat": "plainText",
                "key": yt_key,
            },
            timeout=10,
        )
        if r.status_code != 200:
            return []
        scored: list[tuple[int, int, str]] = []
        for item in r.json().get("items") or []:
            top = (item.get("snippet") or {}).get("topLevelComment") or {}
            sn = top.get("snippet") or {}
            txt = re.sub(r"\s+", " ", str(sn.get("textDisplay") or "")).strip()
            if not txt or len(txt) < 18 or len(txt) > 260:
                continue
            likes = int(sn.get("likeCount") or 0)
            is_q = 1 if ("?" in txt or "¿" in txt) else 0
            scored.append((is_q, likes, txt))
        scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return [t for _, _, t in scored[: max(1, int(limit))]]
    except Exception:
        return []


def _analyze_script_structure(meta: dict, script_ts: str, chapters: list[dict], segments: list[dict] | None = None) -> dict:
    """Map the verbatim transcript structure + 0:00-0:45 Hook DNA via direct Gemini or deterministic fallback."""

    dur_sec = int(meta.get("duration") or 0)
    chap_text = json.dumps(chapters[:15], ensure_ascii=False) if chapters else "Sin capítulos declarados."
    sampled_ts = _sample_transcript_for_analysis(script_ts, max_chars=9500)
    first_45s = " ".join(
        str(s.get("text") or "")
        for s in (segments or [])
        if float(s.get("start_sec") or 0) <= 45.0
    ).strip()[:1200]
    prompt = (
        "Analizá el GUION REAL EXTRAÍDO de este video de YouTube y devolvé su anatomía estructural exacta MÁS un plan de mejora editorial.\n"
        "REGLAS ESTRICTAS:\n"
        "- No inventes frases ni capítulos que no surjan del texto para describir el original.\n"
        "- Mapeá cada bloque narrativo con sus timecodes reales [MM:SS] del transcript.\n"
        "- Indicá también cómo recrearlo con los 3 personajes fijos de Reinicia (@ReiniciaHoy): "
        "EL_AHORA (amarillo, fricción/ansiedad), EL_MANANA (violeta, excusas/dopamina), EL_HOY (verde menta, acción/neurociencia).\n"
        "- CLAVE DE MEJORA Y BLINDAJE ORIGINAL: conservando la columna vertebral temática y el valor real de cada bloque, identificá sus puntos ciegos (`brechas_del_original`), proponé un `hook_mejorado_reinicia` superior, 4 `mejoras_exclusivas` interesantes que el video original NO tiene (explicación más clara, objeción oculta, protocolo físico concreto, metáfora visual 3D), y en cada bloque extraé `ideas_clave_abstractas` (lista de 2-4 principios/pasos libres de copyright que enseña ese bloque), `ejemplos_a_reemplazar` (anécdotas/metáforas del autor original que debemos sustituir por ejemplos 100% propios) y `mejora_reinicia`.\n"
        "- EXTRAÉ TAMBIÉN `hook_dna_0_45` de los primeros 45 segundos: arquetipo de apertura, segundo aproximado del giro, creencia que rompe, open_loop que deja abierto y formula_abstracta reutilizable (sin copiar frases textuales).\n\n"
        f"TÍTULO: {meta.get('title', '')}\n"
        f"CANAL: {meta.get('channel', '')} | DURACIÓN: {format_timecode(dur_sec)} | VISTAS: {meta.get('view_count', 0)}\n"
        f"CAPÍTULOS YOUTUBE: {chap_text}\n"
        + (f"PRIMEROS 45 SEGUNDOS LITERALES:\n{first_45s}\n\n" if first_45s else "\n")
        + f"TRANSCRIPCIÓN REAL CON TIMESTAMPS:\n{sampled_ts}\n\n"
        "Devolvé SOLO JSON válido con esta estructura exacta:\n"
        '{"tema_central":"","promesa_central":"","hook_literal":"","hook_mejorado_reinicia":"","formula_retencion":"",'
        '"hook_dna_0_45":{"arquetipo":"","giro_en_segundo":0,"creencia_que_rompe":"","open_loop":"","formula_abstracta":""},'
        '"brechas_del_original":"","mejoras_exclusivas":["..."],"cta_cierre":"","tema_adaptado_reinicia":"","pilar_reinicia":"Disciplina",'
        '"bloques":[{"bloque_num":1,"rol":"Hook / Dolor","timecode_inicio":"00:00","timecode_fin":"00:45",'
        '"titulo":"","objetivo_retencion":"","extracto_clave":"","ideas_clave_abstractas":["..."],"ejemplos_a_reemplazar":"",'
        '"tecnica_narrativa":"","mejora_reinicia":"","personaje_reinicia":"EL_AHORA"}]}'
    )
    direct = _direct_gemini_structure(prompt)
    if direct:
        return direct

    return _deterministic_structure_fallback(meta, chapters, segments)


def _choose_single_caption_lang(meta: dict) -> tuple[str | None, bool]:
    """Select the single highest-priority caption track to avoid YouTube 429 rate limits."""
    subs = meta.get("subtitles") or {}
    autos = meta.get("automatic_captions") or {}
    preferred = ("es-orig", "es-419", "es-AR", "es-MX", "es-ES", "es", "en-orig", "en")

    for is_auto, tracks in ((False, subs), (True, autos)):
        if not isinstance(tracks, dict) or not tracks:
            continue
        for lang in preferred:
            if lang in tracks:
                return lang, is_auto
        es_key = next((k for k in tracks if str(k).startswith("es")), None)
        if es_key:
            return es_key, is_auto
        en_key = next((k for k in tracks if str(k).startswith("en")), None)
        if en_key:
            return en_key, is_auto
    return None, False


def _parse_gemini_audio_json(raw_text: str) -> list[dict]:
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(raw_text or "").strip())
    parsed = json.loads(txt)
    if isinstance(parsed, dict):
        items = parsed.get("segments") or parsed.get("bloques") or []
    elif isinstance(parsed, list):
        items = parsed
    else:
        items = []
    return [x for x in items if isinstance(x, dict) and str(x.get("text") or "").strip()]


def _transcribe_chunk_voicestudio(mp3_path: str, offset_sec: float) -> tuple[list[tuple[float, str]], str] | None:
    vs_url = os.environ.get("VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/")
    try:
        if not requests.get(f"{vs_url}/health", timeout=1.2).ok:
            return None
        with open(mp3_path, "rb") as fh:
            resp = requests.post(
                f"{vs_url}/v1/audio/transcriptions",
                files={"file": (os.path.basename(mp3_path), fh, "audio/mpeg")},
                data={"model": "whisper-1", "language": "es", "response_format": "verbose_json"},
                timeout=120,
            )
        if not resp.ok:
            return None
        data = resp.json()
        segs = data.get("segments") or []
        chunks = [
            (offset_sec + max(0.0, float(s.get("start", 0))), str(s.get("text") or "").strip())
            for s in segs
            if isinstance(s, dict) and str(s.get("text") or "").strip()
        ]
        if not chunks and str(data.get("text") or "").strip():
            chunks = [(offset_sec, str(data["text"]).strip())]
        return (chunks, "VoiceStudio (:3900)") if chunks else None
    except Exception:
        return None


def _transcribe_chunk_gemini(mp3_path: str, offset_sec: float, chunk_len_sec: float = 90.0) -> tuple[list[tuple[float, str]], str]:
    from google import genai
    from google.genai import types

    env = youtube_oauth._read_env()
    gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    if not gk:
        raise RuntimeError("Falta GEMINI_API_KEY en .env para escuchar y transcribir el audio del video.")

    client = genai.Client(api_key=gk, http_options=types.HttpOptions(timeout=45_000))
    audio_bytes = open(mp3_path, "rb").read()
    prompt = (
        "Escuchá este fragmento de audio y transcribilo LITERALMENTE palabra por palabra con puntuación correcta y marcas de tiempo en segundos "
        "relativos al inicio del fragmento (desde 0).\n"
        "No resumas ni agregues comentarios.\n"
        'Devolvé SOLO JSON válido: {"segments":[{"sec":0,"text":"..."}]}'
    )
    last_err = None
    for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite", "gemini-flash-lite-latest", "gemini-3.5-flash-lite"):
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=[types.Part.from_bytes(data=audio_bytes, mime_type="audio/mp3"), prompt],
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.1),
            )
            items = _parse_gemini_audio_json(resp.text or "")
            if not items:
                continue
            out: list[tuple[float, str]] = []
            for it in items:
                try:
                    rel_s = max(0.0, min(chunk_len_sec + 10.0, float(it.get("sec", 0))))
                except (TypeError, ValueError):
                    rel_s = 0.0
                out.append((offset_sec + rel_s, str(it["text"]).strip()))
            if out:
                return out, model_name
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"No se pudo transcribir el audio ({last_err}).")


def _transcribe_audio_from_url(url: str, vid: str, duration_sec: int = 0) -> tuple[list[dict], str]:
    """Download lightweight mono audio and transcribe verbatim chunks with timestamps."""
    if duration_sec and duration_sec > 2700:
        raise RuntimeError("El video supera 45 minutos; para escucha directa de audio usá videos de hasta 45 min.")

    cmd_prefix = radar._yt_dlp_cmd_prefix()
    ffmpeg_exe = media_tools.ffmpeg_executable()
    if not cmd_prefix:
        raise RuntimeError("Falta yt-dlp para descargar el audio del video.")

    chunk_sec = 90
    with tempfile.TemporaryDirectory(prefix=f"yt_aud_{vid}_") as tmp:
        raw_tmpl = os.path.join(tmp, "raw_audio.%(ext)s")
        dl_cmd = [
            *cmd_prefix,
            url,
            "--no-warnings",
            "--sleep-requests",
            "1.5",
            "-f",
            "bestaudio[ext=m4a]/bestaudio/worst",
            "-o",
            raw_tmpl,
            *radar._bun_runtime_args(),
        ]
        _throttle_yt_request(3.5)
        dl_proc = subprocess.run(dl_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        raw_files = sorted(glob.glob(os.path.join(tmp, "raw_audio.*")))
        if dl_proc.returncode != 0 or not raw_files:
            err_tail = (dl_proc.stderr or "").strip()[-240:]
            raise RuntimeError(f"No se pudo descargar el audio del video ({err_tail or 'sin archivo'}).")

        chunk_pattern = os.path.join(tmp, "chunk_%03d.mp3")
        ff_cmd = [
            ffmpeg_exe,
            "-y",
            "-i",
            raw_files[0],
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-b:a",
            "32k",
            "-f",
            "segment",
            "-segment_time",
            str(chunk_sec),
            "-reset_timestamps",
            "1",
            chunk_pattern,
        ]
        ff_proc = subprocess.run(ff_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        chunks_files = sorted(glob.glob(os.path.join(tmp, "chunk_*.mp3")))
        if ff_proc.returncode != 0 or not chunks_files:
            raise RuntimeError("ffmpeg no pudo preparar los fragmentos de audio para transcripción.")

        all_tokens: list[tuple[float, str]] = []
        engines_used: list[str] = []
        for idx, cpath in enumerate(chunks_files):
            offset = float(idx * chunk_sec)
            toks, eng = _transcribe_chunk_gemini(cpath, offset, chunk_len_sec=float(chunk_sec))
            all_tokens.extend(toks)
            if eng not in engines_used:
                engines_used.append(eng)

    segments = _group_segments(all_tokens, bucket_sec=22.0)
    if not segments:
        raise RuntimeError("La transcripción de audio devolvió texto vacío.")
    return segments, " + ".join(engines_used)


_ES_STOP = {
    "el", "la", "los", "las", "de", "del", "que", "en", "un", "una", "por", "para",
    "con", "como", "y", "se", "tu", "tus", "es", "no", "pero", "más", "sobre",
}
_EN_STOP = {
    "the", "and", "of", "to", "in", "is", "are", "you", "your", "that", "this",
    "for", "with", "we", "have", "what", "how", "why", "it", "not", "can", "when",
}


def _needs_spanish_translation(sub_lang: str, segments: list[dict]) -> bool:
    """Detect non-Spanish captions or English audio transcripts so scripts translate cleanly to Spanish."""
    if not segments:
        return False
    sample = " ".join(str(s.get("text") or "") for s in segments[:10]).lower()
    words = re.findall(r"[^\W\d_']+", sample)
    if not words:
        return False
    es_hits = sum(1 for w in words if w in _ES_STOP)
    en_hits = sum(1 for w in words if w in _EN_STOP)
    if es_hits >= en_hits * 1.5 and es_hits >= 5:
        return False
    lang_low = str(sub_lang or "").strip().lower()
    if lang_low and not lang_low.startswith("es"):
        return True
    return en_hits >= 4 and en_hits > es_hits


def _translate_batch_to_spanish(batch: list[tuple[int, str]], client, types) -> dict[int, str]:
    payload = [{"i": idx, "t": text[:900]} for idx, text in batch]
    prompt = (
        "Traducí al español natural y fiel cada segmento numerado, conservando el significado exacto, "
        "términos técnicos y tono directo, sin resumir ni omitir ideas.\n"
        'Devolvé SOLO JSON válido: {"items":[{"i":0,"es":"traducción..."}]}\n\n'
        f"SEGMENTOS:\n{json.dumps(payload, ensure_ascii=False)}"
    )
    for model_name in ("gemini-3-flash-preview", "gemini-3.1-flash-lite", "gemini-flash-lite-latest", "gemini-3.5-flash-lite"):
        try:
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.1),
            )
            txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip())
            parsed = json.loads(txt)
            rows = parsed.get("items") if isinstance(parsed, dict) else parsed
            if not isinstance(rows, list):
                continue
            out: dict[int, str] = {}
            for row in rows:
                if isinstance(row, dict) and row.get("i") is not None and str(row.get("es") or "").strip():
                    out[int(row["i"])] = str(row["es"]).strip()
            if out:
                return out
        except Exception:
            continue
    return {}


def _translate_segments_to_spanish(segments: list[dict]) -> tuple[list[dict], bool]:
    """Translate transcript segments to Spanish in parallel batches while preserving exact timecodes."""
    env = youtube_oauth._read_env()
    gk = str(os.environ.get("GEMINI_API_KEY") or env.get("GEMINI_API_KEY") or "").strip()
    if not gk or not segments:
        return segments, False

    from google import genai
    from google.genai import types

    # Merge tiny consecutive caption chunks slightly for long podcasts (>150 chunks) so batch count stays fast
    work_segs = [dict(s) for s in segments]
    if len(work_segs) > 150:
        merged: list[dict] = []
        buf_text: list[str] = []
        buf_start = work_segs[0]["start_sec"]
        buf_tc = work_segs[0]["timecode"]
        for s in work_segs:
            if not buf_text:
                buf_start = s["start_sec"]
                buf_tc = s["timecode"]
            buf_text.append(str(s.get("text") or "").strip())
            if len(buf_text) >= 3 or sum(len(x) for x in buf_text) >= 420:
                merged.append({"start_sec": buf_start, "timecode": buf_tc, "text": " ".join(buf_text).strip()})
                buf_text = []
        if buf_text:
            merged.append({"start_sec": buf_start, "timecode": buf_tc, "text": " ".join(buf_text).strip()})
        work_segs = merged

    client = genai.Client(api_key=gk, http_options=types.HttpOptions(timeout=35_000))
    batch_size = 28
    indexed = [(i, str(s.get("text") or "").strip()) for i, s in enumerate(work_segs)]
    batches = [indexed[k : k + batch_size] for k in range(0, len(indexed), batch_size)]

    translated_map: dict[int, str] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        for res in pool.map(lambda b: _translate_batch_to_spanish(b, client, types), batches[:20]):
            translated_map.update(res)

    if len(translated_map) < max(1, int(len(work_segs) * 0.4)):
        return segments, False

    out_segs: list[dict] = []
    for i, seg in enumerate(work_segs):
        ns = dict(seg)
        if i in translated_map:
            ns["text"] = translated_map[i]
        out_segs.append(ns)
    return out_segs, True


def extract_script_and_structure(video_url_or_id: str, force_refresh: bool = False, prefer_audio: bool = False) -> dict:
    """Extract verbatim YouTube transcript (auto-translated to Spanish if needed) and structure."""
    vid = extract_video_id(video_url_or_id)
    os.makedirs(EXTRACTED_DIR, exist_ok=True)
    cache_file = os.path.join(EXTRACTED_DIR, f"{vid}.json")

    if not force_refresh and os.path.isfile(cache_file):
        try:
            with open(cache_file, encoding="utf-8") as fh:
                cached = json.load(fh)
            if isinstance(cached, dict) and cached.get("script_verbatim") and cached.get("structure"):
                needs_tr = not cached.get("translated_from") and _needs_spanish_translation(
                    str(cached.get("transcript_language") or ""), cached.get("segments") or []
                )
                if not needs_tr and (not prefer_audio or cached.get("extraction_method") == "audio_listen"):
                    cached["cached"] = True
                    return cached
        except (OSError, ValueError):
            pass

    cmd_prefix = radar._yt_dlp_cmd_prefix()
    if not cmd_prefix:
        raise RuntimeError("No se encontró yt-dlp en el entorno virtual para extraer el guion.")

    url = f"https://www.youtube.com/watch?v={vid}"
    base_args = [url, "--no-warnings", "--sleep-requests", "1.5", *radar._bun_runtime_args()]

    _throttle_yt_request(3.5)
    meta_proc = subprocess.run(
        [*cmd_prefix, *base_args, "--dump-single-json", "--skip-download"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=40,
    )
    if meta_proc.returncode != 0 or not meta_proc.stdout.strip():
        err_tail = (meta_proc.stderr or "").strip()[-240:]
        raise RuntimeError(f"yt-dlp no pudo leer metadatos del video ({err_tail or 'sin salida'}).")
    meta = json.loads(meta_proc.stdout.splitlines()[-1])
    dur_sec = int(meta.get("duration") or 0)

    segments: list[dict] = []
    sub_lang = ""
    extraction_method = "youtube_captions"
    transcript_source = ""

    if not prefer_audio:
        target_lang, is_auto = _choose_single_caption_lang(meta)
        if target_lang:
            with tempfile.TemporaryDirectory(prefix=f"yt_extract_{vid}_") as tmp:
                dl_cmd = [
                    *cmd_prefix,
                    *base_args,
                    "--no-simulate",
                    "--skip-download",
                    "--ignore-errors",
                    "--write-auto-subs" if is_auto else "--write-subs",
                    "--sub-langs",
                    target_lang,
                    "--sub-format",
                    "json3/vtt/srt/best",
                    "-o",
                    os.path.join(tmp, "%(id)s.%(ext)s"),
                ]
                subprocess.run(dl_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45)
                sub_path, picked_lang = _pick_best_subtitle_file(tmp, vid)
                if sub_path:
                    segments = _parse_json3_segments(sub_path) if sub_path.lower().endswith(".json3") else _parse_vtt_or_srt_segments(sub_path)
                    sub_lang = picked_lang or target_lang
                    transcript_source = f"Subtítulos YouTube ({sub_lang})"

    if not segments:
        # Automatic real audio listening when subtitles are unavailable/429 or user forced audio listening
        segments, asr_engine = _transcribe_audio_from_url(url, vid, duration_sec=dur_sec)
        sub_lang = "audio-es"
        extraction_method = "audio_listen"
        transcript_source = f"Audio real escuchado ({asr_engine})"

    original_timestamped = "\n".join(f"[{seg['timecode']}] {seg['text']}" for seg in segments)
    translated_from = ""
    if _needs_spanish_translation(sub_lang, segments):
        tr_segs, did_tr = _translate_segments_to_spanish(segments)
        if did_tr:
            segments = tr_segs
            translated_from = sub_lang or "en"
            transcript_source = f"{transcript_source} → Traducido al Español ({translated_from})"

    script_verbatim = "\n\n".join(seg["text"] for seg in segments)
    script_timestamped = "\n".join(f"[{seg['timecode']}] {seg['text']}" for seg in segments)
    chapters = [
        {
            "title": str(ch.get("title") or ""),
            "start": format_timecode(ch.get("start_time", 0)),
            "end": format_timecode(ch.get("end_time", 0)),
        }
        for ch in (meta.get("chapters") or [])
        if isinstance(ch, dict)
    ]

    structure = _analyze_script_structure(meta, script_timestamped, chapters, segments=segments)
    audience_questions = fetch_top_audience_questions(vid, limit=12)
    payload = {
        "ok": True,
        "cached": False,
        "video_id": vid,
        "url": url,
        "title": str(meta.get("title") or ""),
        "channel": str(meta.get("channel") or meta.get("uploader") or ""),
        "views": int(meta.get("view_count") or 0),
        "likes": int(meta.get("like_count") or 0),
        "duration_sec": dur_sec,
        "duration_str": format_timecode(dur_sec),
        "thumbnail": str(meta.get("thumbnail") or f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"),
        "transcript_language": sub_lang,
        "translated_from": translated_from,
        "extraction_method": extraction_method,
        "transcript_source": transcript_source,
        "word_count": len(script_verbatim.split()),
        "chapters": chapters,
        "segments": segments,
        "script_verbatim": script_verbatim,
        "script_timestamped": script_timestamped,
        **({"script_original_timestamped": original_timestamped} if translated_from else {}),
        "audience_questions": audience_questions,
        "structure": structure,
        "extracted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    media_tools.atomic_write_json(cache_file, payload, indent=2)
    return payload


def build_recreation_blueprint(extracted: dict, custom_tema: str = "") -> dict:
    """Convert extracted reference video into a transformative, copyright-safe Reinicia upgrade blueprint."""
    st = extracted.get("structure") or {}
    dur_sec = int(extracted.get("duration_sec") or 600)
    target_min = max(6, min(15, int(round(max(360, min(900, dur_sec)) / 60.0))))
    tema_final = str(custom_tema or extracted.get("title") or st.get("tema_adaptado_reinicia") or "").strip()
    verbatim = str(extracted.get("script_verbatim") or "").strip()
    orig_ts = str(extracted.get("script_original_timestamped") or "").strip()
    return {
        "source_video_id": extracted.get("video_id", ""),
        "source_url": extracted.get("url", ""),
        "source_title": extracted.get("title", ""),
        "source_channel": extracted.get("channel", ""),
        "source_views": int(extracted.get("views") or 0),
        "duration_sec": dur_sec,
        "word_count": int(extracted.get("word_count") or len(verbatim.split())),
        "use_exact_script": False,
        "adaptation_mode": "transform_upgrade",
        "tema_adaptado": tema_final,
        "pilar": str(st.get("pilar_reinicia") or "Disciplina"),
        "promesa_central": str(st.get("promesa_central") or ""),
        "hook_mecanismo": str(st.get("hook_literal") or ""),
        "hook_mejorado_reinicia": str(st.get("hook_mejorado_reinicia") or ""),
        "hook_dna_0_45": st.get("hook_dna_0_45") if isinstance(st.get("hook_dna_0_45"), dict) else {},
        "audience_questions": [str(q).strip() for q in (extracted.get("audience_questions") or []) if str(q).strip()][:10],
        "formula_retencion": str(st.get("formula_retencion") or ""),
        "brechas_del_original": str(st.get("brechas_del_original") or ""),
        "mejoras_exclusivas": [str(x).strip() for x in (st.get("mejoras_exclusivas") or []) if str(x).strip()][:6],
        "cta_cierre": str(st.get("cta_cierre") or ""),
        "target_minutos": target_min,
        "estructura_bloques": list(st.get("bloques") or [])[:12],
        "segments": list(extracted.get("segments") or []),
        "script_verbatim": verbatim,
        "script_original_timestamped": orig_ts,
        "script_excerpt": str(extracted.get("script_timestamped") or verbatim)[:9000],
    }
