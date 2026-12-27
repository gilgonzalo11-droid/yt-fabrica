"""Radar de Tendencias y Videos Outliers para Reinicia Studio (YouTube API v3 + Fallback gratuito)."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
import json
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import quote_plus
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
KEYWORDS_BASE = [
    "hábitos",
    "estoicismo",
    "disciplina",
    "psicología",
    "dopamina",
    "procrastinación",
]

DURATION_RANGES_SEC = {
    "short": (0, 240),
    "medium": (240, 1200),
    "long": (1200, 10800),
}


def _env_local() -> dict[str, str]:
    values: dict[str, str] = {}
    env_path = os.path.join(BASE_DIR, ".env")
    try:
        with open(env_path, encoding="utf-8-sig") as f:
            for line in f:
                s = line.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, v = s.split("=", 1)
                    values[k.strip()] = v.strip().strip("\"'")
    except OSError:
        pass
    return values


def _is_spanish_text(text: str) -> bool:
    words = re.findall(r"\w+", str(text or "").lower())
    if not words:
        return False
    pt_hits = sum(
        w in {"você", "vocês", "voce", "seu", "sua", "seus", "não", "nao", "pra", "muito", "cérebro", "hábitos"}
        and w not in {"hábitos"}
        for w in words
    )
    if pt_hits:
        return False
    es_hits = sum(
        w in {
            "el", "la", "los", "las", "de", "del", "que", "en", "un", "una", "por", "para",
            "con", "como", "cómo", "qué", "y", "se", "tu", "tus", "no", "es", "sobre",
            "hábitos", "habitos", "estoicismo", "disciplina", "psicología", "psicologia",
            "dopamina", "procrastinación", "procrastinacion", "cerebro", "mente", "vida",
        }
        for w in words
    )
    en_hits = sum(
        w in {"the", "and", "of", "to", "in", "is", "how", "why", "you", "your", "for", "with", "this", "habits", "brain"}
        for w in words
    )
    return es_hits >= en_hits


def _matches_duration(seconds: int | float | None, duration_mode: str) -> bool:
    if not seconds or seconds <= 0:
        return True
    lo, hi = DURATION_RANGES_SEC.get(duration_mode, (0, 10800))
    return lo <= float(seconds) <= hi


def fetch_autocomplete_trends(keywords: list[str]) -> dict[str, list[str]]:
    """Extrae búsquedas reales en tendencia de YouTube usando su API pública de Autocomplete."""
    trends: dict[str, list[str]] = {}
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for kw in keywords:
        url = (
            "http://suggestqueries.google.com/complete/search"
            f"?client=firefox&ds=yt&hl=es&q={quote_plus(kw)}"
        )
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                payload = resp.json()
                suggestions = payload[1] if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list) else []
                trends[kw] = [str(s).strip() for s in suggestions if str(s).strip()]
            else:
                trends[kw] = []
        except (requests.RequestException, ValueError, IndexError):
            trends[kw] = []
    return trends


def _fetch_youtube_api_v3(
    yt_key: str,
    keywords: list[str],
    duration_mode: str = "medium",
    max_results: int = 25,
    days: int = 14,
) -> tuple[list[dict], str | None]:
    """Motor primario con YouTube Data API v3. Ante HTTP 403/400 o error de red retorna razón de fallback."""
    now = datetime.now(timezone.utc)
    published_after = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    candidates: dict[str, dict] = {}

    yt_headers = {"x-goog-api-key": yt_key}
    for kw in keywords:
        try:
            r = requests.get(
                "https://www.googleapis.com/youtube/v3/search",
                headers=yt_headers,
                params={
                    "part": "snippet",
                    "q": kw,
                    "type": "video",
                    "relevanceLanguage": "es",
                    "videoDuration": duration_mode,
                    "publishedAfter": published_after,
                    "maxResults": max(1, min(50, int(max_results))),
                    "order": "viewCount",
                },
                timeout=15,
            )
            if r.status_code in (400, 403, 429):
                return [], f"YouTube API HTTP {r.status_code}: activando fallback gratuito."
            if r.status_code != 200:
                return [], f"YouTube API HTTP {r.status_code}: activando fallback gratuito."
            items = r.json().get("items", [])
            for item in items:
                vid = item.get("id", {}).get("videoId")
                sn = item.get("snippet", {})
                if not vid or vid in candidates:
                    continue
                candidates[vid] = {
                    "video_id": vid,
                    "keyword": kw,
                    "title": sn.get("title", ""),
                    "channel_id": sn.get("channelId", ""),
                    "channel": sn.get("channelTitle", ""),
                    "published_at": sn.get("publishedAt", ""),
                }
        except (requests.RequestException, ValueError) as exc:
            return [], f"Error conectando a YouTube API v3 ({type(exc).__name__}): activando fallback."

    if not candidates:
        return [], "Sin resultados de YouTube Data API v3: activando fallback gratuito."

    vid_list = list(candidates.keys())
    channel_ids: set[str] = set()
    video_stats: dict[str, dict] = {}

    for idx in range(0, len(vid_list), 50):
        batch = vid_list[idx : idx + 50]
        try:
            r2 = requests.get(
                "https://www.googleapis.com/youtube/v3/videos",
                headers=yt_headers,
                params={"part": "snippet,statistics", "id": ",".join(batch)},
                timeout=15,
            )
            if r2.status_code in (400, 403, 429) or r2.status_code != 200:
                return [], f"YouTube Videos API HTTP {r2.status_code}: activando fallback."
            for v in r2.json().get("items", []):
                vid = v.get("id")
                sn = v.get("snippet", {})
                st = v.get("statistics", {})
                cid = sn.get("channelId", "")
                if cid:
                    channel_ids.add(cid)
                if vid:
                    video_stats[vid] = {
                        "views": int(st.get("viewCount", 0) or 0),
                        "likes": int(st.get("likeCount", 0) or 0),
                        "published_at": sn.get("publishedAt", candidates[vid].get("published_at", "")),
                        "channel_id": cid,
                        "channel": sn.get("channelTitle", candidates[vid].get("channel", "")),
                        "title": sn.get("title", candidates[vid].get("title", "")),
                    }
        except (requests.RequestException, ValueError):
            return [], "Fallo leyendo estadísticas de videos en API v3: activando fallback."

    subs_by_channel: dict[str, int] = {}
    ch_list = list(channel_ids)
    for idx in range(0, len(ch_list), 50):
        batch = ch_list[idx : idx + 50]
        try:
            r3 = requests.get(
                "https://www.googleapis.com/youtube/v3/channels",
                headers=yt_headers,
                params={"part": "statistics", "id": ",".join(batch)},
                timeout=15,
            )
            if r3.status_code == 200:
                for ch in r3.json().get("items", []):
                    cid = ch.get("id")
                    st = ch.get("statistics", {})
                    if cid:
                        subs_by_channel[cid] = int(st.get("subscriberCount", 0) or 0)
        except (requests.RequestException, ValueError):
            pass

    # Low-quota (1 unit/channel) median of last 10 uploads for top 10 channels to compute true Outlier Score
    median_views_by_channel: dict[str, int] = {}
    top_channel_ids = [
        cid for cid in ch_list
        if isinstance(cid, str) and cid.startswith("UC") and len(cid) > 4
    ][:10]
    if top_channel_ids:
        recent_vids_by_ch: dict[str, list[str]] = {}
        all_recent_vids: list[str] = []
        for cid in top_channel_ids:
            uploads_pid = "UU" + cid[2:]
            try:
                rp = requests.get(
                    "https://www.googleapis.com/youtube/v3/playlistItems",
                    headers=yt_headers,
                    params={"part": "contentDetails", "playlistId": uploads_pid, "maxResults": 10},
                    timeout=10,
                )
                if rp.status_code == 200:
                    vids = [
                        (it.get("contentDetails") or {}).get("videoId")
                        for it in rp.json().get("items", [])
                    ]
                    vids = [v for v in vids if v]
                    if vids:
                        recent_vids_by_ch[cid] = vids
                        all_recent_vids.extend(vids)
            except (requests.RequestException, ValueError):
                continue

        recent_view_map: dict[str, int] = {}
        uniq_recent = list(dict.fromkeys(all_recent_vids))
        for idx in range(0, len(uniq_recent), 50):
            batch = uniq_recent[idx : idx + 50]
            try:
                rv = requests.get(
                    "https://www.googleapis.com/youtube/v3/videos",
                    headers=yt_headers,
                    params={"part": "statistics", "id": ",".join(batch)},
                    timeout=12,
                )
                if rv.status_code == 200:
                    for v in rv.json().get("items", []):
                        vid_r = v.get("id")
                        if vid_r:
                            recent_view_map[vid_r] = int((v.get("statistics") or {}).get("viewCount", 0) or 0)
            except (requests.RequestException, ValueError):
                continue

        for cid, vids in recent_vids_by_ch.items():
            counts = sorted(recent_view_map[v] for v in vids if v in recent_view_map and recent_view_map[v] > 0)
            if counts:
                mid = len(counts) // 2
                med = counts[mid] if len(counts) % 2 == 1 else int((counts[mid - 1] + counts[mid]) / 2)
                if med > 0:
                    median_views_by_channel[cid] = med

    results: list[dict] = []
    for vid, base in candidates.items():
        st = video_stats.get(vid)
        if not st:
            continue
        title = st["title"]
        if not _is_spanish_text(title):
            continue
        vistas = st["views"]
        likes = st["likes"]
        subs = subs_by_channel.get(st["channel_id"], 0)
        ch_median = median_views_by_channel.get(st["channel_id"], 0)
        try:
            pub_dt = datetime.fromisoformat(st["published_at"].replace("Z", "+00:00"))
        except ValueError:
            pub_dt = now - timedelta(days=1)
        horas = max(1.0, (now - pub_dt).total_seconds() / 3600.0)
        dias_desde_publicacion = max(1.0, horas / 24.0)
        outlier_ratio = round(vistas / max(subs, 1), 2)
        outlier_score_median = round(vistas / float(ch_median), 2) if ch_median > 0 else outlier_ratio
        views_per_day = round(vistas / max(dias_desde_publicacion, 1), 1)
        results.append({
            "video_id": vid,
            "title": title,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "channel": st["channel"],
            "canal": st["channel"],
            "keyword": base["keyword"],
            "views": vistas,
            "likes": likes,
            "subscribers": subs,
            "channel_median_views": ch_median,
            "dias": round(dias_desde_publicacion, 1),
            "days_since_published": round(dias_desde_publicacion, 1),
            "ratio": outlier_ratio,
            "outlier_ratio": outlier_ratio,
            "outlier_score_median": outlier_score_median,
            "views_per_day": views_per_day,
            "views_por_hora": round(vistas / horas, 2),
            "fuente": "YouTube Data API v3",
        })

    return results, None


def _yt_dlp_cmd_prefix() -> list[str] | None:
    exe = shutil.which("yt-dlp")
    if exe:
        return [exe]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        return None


def _bun_runtime_args() -> list[str]:
    candidates = [
        shutil.which("bun"),
        os.path.join(os.path.expanduser("~"), ".bun", "bin", "bun.exe"),
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return ["--js-runtimes", f"bun:{c}"]
    return []


def _run_yt_dlp_flat(cmd_prefix: list[str], target_query: str) -> list[dict]:
    cmd = [
        *cmd_prefix,
        target_query,
        "--dump-json",
        "--flat-playlist",
        "--skip-download",
        *_bun_runtime_args(),
    ]
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=35,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return []
    entries: list[dict] = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


def _enrich_video_yt_dlp(cmd_prefix: list[str], url: str, keyword: str) -> dict | None:
    cmd = [
        *cmd_prefix,
        url,
        "--dump-json",
        "--skip-download",
        "--no-warnings",
        *_bun_runtime_args(),
    ]
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=25,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return None
        info = json.loads(proc.stdout.splitlines()[0])
    except (subprocess.SubprocessError, ValueError, IndexError):
        return None

    vid = str(info.get("id") or "").strip()
    title = str(info.get("title") or "").strip()
    if not vid or not title or not _is_spanish_text(title):
        return None

    vistas = int(info.get("view_count") or 0)
    likes = int(info.get("like_count") or 0)
    subs = int(info.get("channel_follower_count") or 0)
    channel = str(info.get("channel") or info.get("uploader") or "").strip()
    duration_sec = int(info.get("duration") or 0)

    now = datetime.now(timezone.utc)
    ts = info.get("timestamp")
    if ts:
        pub_dt = datetime.fromtimestamp(float(ts), tz=timezone.utc)
    elif info.get("upload_date"):
        try:
            pub_dt = datetime.strptime(str(info["upload_date"]), "%Y%m%d").replace(tzinfo=timezone.utc)
        except ValueError:
            pub_dt = now - timedelta(days=7)
    else:
        pub_dt = now - timedelta(days=7)

    horas = max(1.0, (now - pub_dt).total_seconds() / 3600.0)
    dias_desde_publicacion = max(1.0, horas / 24.0)
    outlier_ratio = round(vistas / max(subs, 1), 2)
    views_per_day = round(vistas / max(dias_desde_publicacion, 1), 1)
    return {
        "video_id": vid,
        "title": title,
        "url": str(info.get("webpage_url") or f"https://www.youtube.com/watch?v={vid}"),
        "channel": channel,
        "canal": channel,
        "keyword": keyword,
        "views": vistas,
        "likes": likes,
        "subscribers": subs,
        "duration_sec": duration_sec,
        "dias": round(dias_desde_publicacion, 1),
        "days_since_published": round(dias_desde_publicacion, 1),
        "ratio": outlier_ratio,
        "outlier_ratio": outlier_ratio,
        "views_per_day": views_per_day,
        "views_por_hora": round(vistas / horas, 2),
        "fuente": "yt-dlp Fallback",
    }


def _fetch_yt_dlp_fallback(keywords: list[str], duration_mode: str = "medium", max_candidates: int = 36) -> list[dict]:
    cmd_prefix = _yt_dlp_cmd_prefix()
    if not cmd_prefix:
        return []

    per_kw = max(4, max_candidates // max(1, len(keywords)))
    seen_ids: dict[str, tuple[str, str, int | None]] = {}
    for kw in keywords:
        # Respeta ytsearchdate15 primero; si esta versión de yt-dlp no lo soporta o devuelve vacío, usa búsqueda en español relevante.
        entries = _run_yt_dlp_flat(cmd_prefix, f"ytsearchdate15:{kw}")
        if not entries:
            entries = _run_yt_dlp_flat(cmd_prefix, f"ytsearch12:{kw} español")
        added_for_kw = 0
        for entry in entries:
            vid = str(entry.get("id") or "").strip()
            title = str(entry.get("title") or "").strip()
            dur = entry.get("duration")
            if not vid or vid in seen_ids or not _is_spanish_text(title):
                continue
            if not _matches_duration(dur, duration_mode):
                continue
            url = str(entry.get("url") or f"https://www.youtube.com/watch?v={vid}")
            seen_ids[vid] = (url, kw, dur)
            added_for_kw += 1
            if added_for_kw >= per_kw or len(seen_ids) >= max_candidates:
                break
        if len(seen_ids) >= max_candidates:
            break

    enriched: list[dict] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(_enrich_video_yt_dlp, cmd_prefix, url, kw)
            for url, kw, _ in seen_ids.values()
        ]
        for fut in as_completed(futures):
            try:
                item = fut.result()
                if item and _matches_duration(item.get("duration_sec"), duration_mode):
                    enriched.append(item)
            except Exception:
                continue

    substantial = [item for item in enriched if int(item.get("views", 0)) >= 100]
    return substantial if len(substantial) >= 8 else enriched


def run_radar(
    duration: str = "medium",
    days: int = 14,
    max_results: int = 25,
    keywords: list[str] | None = None,
    output_path: str | None = None,
) -> dict:
    kws = list(keywords or KEYWORDS_BASE)
    env = _env_local()
    yt_key = (
        os.environ.get("YT_KEY")
        or os.environ.get("YOUTUBE_API_KEY")
        or env.get("YT_KEY")
        or env.get("YOUTUBE_API_KEY", "")
    )

    videos: list[dict] = []
    used_sources: list[str] = []
    fallback_reason: str | None = None

    if yt_key:
        videos, fallback_reason = _fetch_youtube_api_v3(
            yt_key=yt_key,
            keywords=kws,
            duration_mode=duration,
            max_results=max_results,
            days=days,
        )
        if videos:
            used_sources.append("YouTube Data API v3")

    autocomplete_trends = fetch_autocomplete_trends(kws)
    if any(autocomplete_trends.values()):
        used_sources.append("YouTube Autocomplete API")

    if not videos:
        dl_videos = _fetch_yt_dlp_fallback(kws, duration_mode=duration, max_candidates=36)
        if dl_videos:
            videos = dl_videos
            used_sources.append("yt-dlp")

    top_videos = sorted(
        videos,
        key=lambda item: (float(item.get("outlier_ratio", 0)), float(item.get("views_per_day", 0))),
        reverse=True,
    )[:30]

    out_file = output_path or os.path.join(BASE_DIR, "tendencias.json")
    payload = {
        "schema_version": 3,
        "fecha": datetime.now().isoformat(),
        "duration": duration,
        "days": days,
        "nicho": "Estoicismo, Disciplina, Hábitos y Psicología",
        "keywords": kws,
        "keywords_nicho": [{"keyword": kw} for kw in kws],
        "proveedor": " + ".join(used_sources) if used_sources else "sin datos",
        "fallback_activo": not bool(yt_key and "YouTube Data API v3" in used_sources),
        "fallback_motivo": fallback_reason or ("" if yt_key else "YT_KEY no configurada"),
        "youtube_api_configurada": bool(yt_key),
        "total_outliers": len(top_videos),
        "resultados": top_videos,
        "videos": top_videos,
        "radar_velocidad": top_videos,
        "autocomplete_trends": autocomplete_trends,
    }

    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Radar de Tendencias Outliers para YouTube")
    parser.add_argument(
        "--duration",
        choices=["long", "short", "medium"],
        default="medium",
        help="Duración de videos para búsqueda en YouTube (default: medium)",
    )
    parser.add_argument("--days", type=int, default=14, help="Ventana de días hacia atrás (default: 14)")
    parser.add_argument("--max-results", type=int, default=25, help="Máximo por keyword en API v3 (default: 25)")
    parser.add_argument("--output", default="", help="Ruta de salida JSON (default: tendencias.json)")
    args = parser.parse_args()

    res = run_radar(
        duration=args.duration,
        days=args.days,
        max_results=args.max_results,
        output_path=args.output or None,
    )
    print(
        f"[Radar OK] Proveedor: {res['proveedor']} | Outliers guardados: {res['total_outliers']} | "
        f"Keywords autocomplete: {sum(1 for v in res['autocomplete_trends'].values() if v)}/{len(res['keywords'])}"
    )
    if res["resultados"]:
        top = res["resultados"][0]
        print(f"Top outlier ({top['outlier_ratio']}x): {top['title']} [{top['views']} vistas / {top['subscribers']} subs]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
