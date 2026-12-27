"""F13 publication versions, fixed YouTube windows and traceable local observations."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import sqlite3
from statistics import median
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from thumbnail_editorial_intelligence import digest, fold, read_json

_DEFAULT_DATABASE = Path(__file__).resolve().parent / "work/f13_editorial_analytics.sqlite3"
DATABASE = _DEFAULT_DATABASE


def _resolve_database_path(path=None) -> Path:
    if path:
        return Path(path)
    if Path(DATABASE) != _DEFAULT_DATABASE:
        return Path(DATABASE)
    env_path = os.environ.get("F13_ANALYTICS_DB_PATH", "").strip()
    return Path(env_path) if env_path else Path(DATABASE)
WINDOWS = (1, 7, 28)
CORE = {
    "views": "views", "estimatedMinutesWatched": "watch_minutes",
    "averageViewDuration": "average_view_seconds", "averageViewPercentage": "average_view_percent",
    "subscribersGained": "subscribers_gained",
}
STRATEGIES = ("copy", "title", "thumbnail_sha256", "approach", "composition",
              "emotion", "characters", "topic", "hook", "duration_band", "promise",
              "narrative_structure", "voice_provider", "voice_rhythm", "editing_rhythm", "music_mode",
              "visual_style", "media_distribution",
              "guard_originality", "guard_educational_depth", "guard_storytelling")


def creative_snapshot(project_dir, dossier):
    """Capture actual production choices from the existing artifacts and stage checkpoints."""
    root = Path(project_dir)
    script = read_json(root / "guion_estructurado.json")
    voice = read_json(root / "voz_blocks_manifest.json")
    timeline = read_json(root / "timeline_central.json")
    storyboard = read_json(root / "storyboard_continuidad.json")
    visual_dir = read_json(root / "visual_direction_profile.json")
    montage = read_json(root / "direccion_montaje_remotion.json")
    qa = read_json(root / "qa_report.json")
    package = read_json(root / "empaque_seo.json")
    idea = script.get("idea") or {}
    blocks = script.get("blocks") or []
    tracks = timeline.get("audio_tracks") or {}
    music = tracks.get("music") or {}
    segments = timeline.get("segments") or []
    directions = [{"block_id": b.get("block_id"), **b["voice_direction"]} for b in (voice.get("blocks") or [])
                  if isinstance(b.get("voice_direction"), dict)]
    speeds = [row["speed"] for row in directions if type(row.get("speed")) in (int, float)]
    seconds_per_shot = (float(timeline.get("duration_ms") or 0) / 1000 / len(segments)) if segments else 0
    chosen = next((r for r in package.get("variantes_miniatura", []) if r.get("id") == package.get("selected_thumbnail_id")), {})
    vd_summary = visual_dir if isinstance(visual_dir, dict) and visual_dir.get("profile_id") else (storyboard.get("visual_direction") or {})
    media_dist = storyboard.get("media_distribution") or {}
    flow_ratio = storyboard.get("actual_flow_ratio")
    render_info = montage.get("render") if isinstance(montage.get("render"), dict) else {}
    return {
        "topic": script.get("tema") or dossier.get("tema"), "category": idea.get("categoria") or idea.get("enfoque_id"),
        "psychological_approach": idea.get("angulo_diferencial"), "hook": (script.get("hooks") or {}).get("seleccionado"),
        "narrative_structure": script.get("structure_name"), "narrative_plan": script.get("narrative_plan"),
        "characters": sorted({b["personaje"] for b in blocks if b.get("personaje")}),
        "metaphors": [b.get("accion") for b in blocks if b.get("beat_type") in ("metafora", "analogía") and b.get("accion")],
        "voice_provider": voice.get("provider"), "voice_direction": directions,
        "voice_rhythm": ("lento" if median(speeds) < .98 else "ágil" if median(speeds) > 1.02 else "neutro") if speeds else None,
        "editing_rhythm": ("≤3 s/plano" if seconds_per_shot <= 3 else "3–6 s/plano" if seconds_per_shot <= 6 else ">6 s/plano") if seconds_per_shot else None,
        "visual_style": vd_summary.get("profile_id"),
        "visual_style_secondary": vd_summary.get("secondary_profile_id"),
        "visual_seed": vd_summary.get("seed"),
        "visual_complexity": vd_summary.get("complexity_level"),
        "media_distribution": media_dist if media_dist else None,
        "flow_ratio": flow_ratio,
        "procedural_components": sorted({
            s["remotion_component"] for s in segments
            if s.get("remotion_component") and str(s.get("visual_mode") or "").upper() == "REMOTION_COMPONENT"
        }),
        "transitions_used": sorted({s["transition_in"] for s in segments if s.get("transition_in") and s.get("transition_in") != "none"}),
        "animations_used": sorted({s["text_animation"] for s in segments if s.get("text_animation")}),
        "render_metrics": {
            "render_seconds": render_info.get("render_seconds"),
            "size_bytes": render_info.get("size_bytes"),
            "quality": render_info.get("quality"),
        } if render_info else None,
        "compositions": sorted({s["remotion_component"] for s in segments if s.get("remotion_component")}),
        "music_mode": music.get("mode"), "music": {k: music[k] for k in ("mode", "src", "acts", "muted") if k in music},
        "effects": sorted({e["sound"] for s in segments for e in (s.get("sfx_triggers") or []) if e.get("sound")}),
        "title": package.get("titulo_ganador"), "thumbnail": {k: chosen.get(k) for k in ("id", "png_file", "texto_opcional")},
        "errors": qa.get("blocking_errors") or [], "creative_qa": qa.get("creative_qa"),
        "models": {sid: row["model_used"] for sid, row in dossier.get("stages", {}).items() if row.get("model_used")},
    }


@contextmanager
def database(path=None, *, readonly=False):
    path = _resolve_database_path(path)
    if readonly and not path.is_file():
        yield None
        return
    if not readonly:
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro" if readonly else str(path), uri=readonly)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            if not readonly:
                conn.executescript("""
                CREATE TABLE IF NOT EXISTS events (
                    id TEXT PRIMARY KEY, kind TEXT NOT NULL, subject TEXT NOT NULL, body TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS events_subject ON events(kind, subject);
                CREATE TABLE IF NOT EXISTS jobs (
                    video_id TEXT, day INTEGER, attempts INTEGER NOT NULL DEFAULT 0,
                    next_at TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'pending',
                    PRIMARY KEY(video_id, day)
                );
                CREATE TABLE IF NOT EXISTS sync_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                """)
            yield conn
    finally:
        conn.close()


def _events(conn, kind, subject=None):
    if conn is None:
        return []
    sql = "SELECT id, body FROM events WHERE kind=?"
    args = [kind]
    if subject is not None:
        sql += " AND subject=?"
        args.append(subject)
    return [dict(json.loads(r["body"]), id=r["id"]) for r in conn.execute(sql + " ORDER BY rowid", args)]


def _append(conn, kind, subject, body):
    event_id = digest([kind, subject, body])
    conn.execute("INSERT OR IGNORE INTO events VALUES (?, ?, ?, ?)", (event_id, kind, subject, json.dumps(body, ensure_ascii=False)))
    return event_id


def _instant(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("La fecha y hora requiere zona horaria")
    return result.astimezone(timezone.utc)


def pacific_day(value):
    value = _instant(value) if isinstance(value, str) else value.astimezone(timezone.utc)
    try:
        return value.astimezone(ZoneInfo("America/Los_Angeles")).date()
    except ZoneInfoNotFoundError:
        # Current US rules, also on Windows hosts without an IANA database.
        if value.year < 2007:
            raise ValueError("Se requiere una fecha de publicación a partir de 2007")
        march = date(value.year, 3, 8)
        november = date(value.year, 11, 1)
        start = march + timedelta(days=(6 - march.weekday()) % 7)
        end = november + timedelta(days=(6 - november.weekday()) % 7)
        start_utc = datetime.combine(start, datetime.min.time(), timezone.utc) + timedelta(hours=10)
        end_utc = datetime.combine(end, datetime.min.time(), timezone.utc) + timedelta(hours=9)
        return (value - timedelta(hours=7 if start_utc <= value < end_utc else 8)).date()


def window(publication, day):
    if day not in WINDOWS:
        raise ValueError("Checkpoint inválido")
    published = pacific_day(publication["published_at"])
    return published + timedelta(days=1), published + timedelta(days=day)


def packaging_metadata(project_dir, package):
    from f13_youtube_packaging import local_reference

    root = Path(project_dir)
    chosen = next((item for item in package.get("variantes_miniatura", []) if item["id"] == package.get("selected_thumbnail_id")), {})
    image = root / "miniatura_final.png"
    script = read_json(root / "guion_estructurado.json")
    idea = script.get("idea") or {}
    return {
        "project_id": root.name, "topic": package.get("tema"), "category": idea.get("categoria") or idea.get("enfoque_id"),
        "title": package.get("titulo_ganador"), "thumbnail_id": chosen.get("id"), **local_reference(root, package),
        "thumbnail_sha256": hashlib.sha256(image.read_bytes()).hexdigest() if image.is_file() else None,
        "copy": chosen.get("texto_opcional"), "approach": chosen.get("enfoque_copy"),
        "composition": chosen.get("arquitectura_visual"), "palette": chosen.get("paleta"),
        "typography": (chosen.get("copy_typography_directive") or {}).get("primary_style"),
        "emotion": (chosen.get("editorial_art_handoff") or {}).get("emotion") or chosen.get("emocion"),
        "characters": chosen.get("personajes"), "promise": chosen.get("promesa_comunicada"),
        "heuristic": chosen.get("click_potential"), "script_hash": package.get("script_hash"),
        "alternatives": [{k: item.get(k) for k in ("id", "texto_opcional", "png_file", "enfoque_copy", "click_potential")}
                         for item in package.get("variantes_miniatura", []) if item is not chosen],
    }


def record_selection(project_dir, package, path=None):
    snapshot = packaging_metadata(project_dir, package)
    with database(path) as conn:
        previous = _events(conn, "local_selection", snapshot["project_id"])
        if previous and all(previous[-1].get(k) == v for k, v in snapshot.items()):
            return previous[-1]["id"]
        snapshot["recorded_at"] = datetime.now(timezone.utc).isoformat()
        return _append(conn, "local_selection", snapshot["project_id"], snapshot)


def register_publication(snapshot, path=None):
    """Enroll a confirmed publication. A private upload is still a draft."""
    if snapshot.get("privacy") not in ("public", "unlisted"):
        return None
    video = snapshot["youtube_video_id"]
    if not re.fullmatch(r"[\w-]{11}", video, flags=re.ASCII):
        raise ValueError("ID de YouTube inválido")
    _instant(snapshot["published_at"])
    if not snapshot.get("project_id"):
        raise ValueError("Se requiere ID del episodio F13")
    if snapshot.get("format", "unknown") not in ("long", "short", "live", "unknown"):
        raise ValueError("Formato inválido")
    with database(path) as conn:
        previous = _events(conn, "publication", video)
        if previous:
            return previous[0]["id"]
        event_id = _append(conn, "publication", video, snapshot)
        conn.executemany("INSERT OR IGNORE INTO jobs(video_id,day) VALUES (?,?)", [(video, day) for day in WINDOWS])
        return event_id


def enroll_public_from_cache(studio_data, links, path=None):
    """Enroll only linked F13 drafts with a confirmed public publication instant."""
    if not studio_data.get("ok"):
        return []
    public = {row["video_id"]: row for row in studio_data.get("videos", [])
              if row.get("privacy") == "public" and row.get("public_published_at")}
    with database(path, readonly=True) as conn:
        enrolled = {row["youtube_video_id"] for row in _events(conn, "publication")}
    added = []
    for link in links:
        video = link.get("youtube_video_id")
        if video in enrolled or video not in public or not link.get("project_id"):
            continue
        metadata = public[video]
        snapshot = {
            "youtube_video_id": video, "project_id": link["project_id"],
            "published_at": metadata["public_published_at"], "privacy": "public",
            "format": link.get("format", "unknown"), "category": link.get("category"),
            "actual_duration_sec": metadata.get("duration_sec") or link.get("actual_duration_sec"),
            "selected_title": link.get("selected_title") or metadata.get("title"),
            "packaging": link.get("packaging") or {"title": metadata.get("title")},
            "creative": link.get("creative") or {},
            "provenance": "youtube_data_api_channel_cache",
        }
        added.append(register_publication(snapshot, path))
        enrolled.add(video)
    return added


def record_change(video, event, path=None):
    if not event.get("title") or not re.fullmatch(r"[a-f0-9]{64}", event.get("thumbnail_sha256", "")):
        raise ValueError("Registrar el título y SHA-256 de la miniatura vigentes")
    _instant(event["effective_at"])
    with database(path) as conn:
        publication = _events(conn, "publication", video)
        if not publication or _instant(event["effective_at"]) < _instant(publication[0]["published_at"]):
            raise ValueError("Publicación inexistente o fecha anterior a la publicación")
        return _append(conn, "packaging_change", video, dict(event, video_id=video))


def record_experiment(video, event, path=None):
    if event.get("method") not in ("youtube_studio_reported", "observational_manual"):
        raise ValueError("Indicar el método y la procedencia del experimento")
    variants = event.get("variants") or []
    variant_ids = {item["id"] for item in variants}
    if len(variant_ids) != len(variants) or not 2 <= len(variants) <= 3 or not event.get("source"):
        raise ValueError("Se requieren 2–3 variantes únicas y una fuente")
    if date.fromisoformat(event["end"]) < date.fromisoformat(event["start"]):
        raise ValueError("Período inválido")
    with database(path) as conn:
        if not _events(conn, "publication", video):
            raise ValueError("Primero registrar la publicación")
        return _append(conn, "experiment", video, dict(event, video_id=video))


def _query(token, video, start, end, **options):
    import requests
    response = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", timeout=10,
                            headers={"Authorization": f"Bearer {token}"}, params={
                                "ids": "channel==MINE", "startDate": str(start), "endDate": str(end),
                                "filters": f"video=={video}", **options,
                            })
    if response.status_code in (401, 403, 429):
        raise CollectionError(f"http_{response.status_code}")
    response.raise_for_status()
    payload = response.json()
    columns = [col["name"] for col in payload.get("columnHeaders", [])]
    return [dict(zip(columns, row)) for row in payload.get("rows", [])]


class CollectionError(RuntimeError):
    pass


def collect(publication, start, end, *, token, query=_query):
    video = publication["youtube_video_id"]
    # Day dimension exposes the last available day when YouTube truncates a query.
    metrics = ",".join(CORE)
    days = query(token, video, start, end, dimensions="day", metrics=metrics, sort="day", maxResults=28)
    if not days or str(end) != days[-1].get("day"):
        raise CollectionError("awaiting_data")
    rows = query(token, video, start, end, metrics=metrics)
    if not rows:
        raise CollectionError("awaiting_data")
    result = {name: rows[0].get(key) for key, name in CORE.items()}
    for name, options in (
        ("traffic", {"dimensions": "insightTrafficSourceType", "metrics": "views,estimatedMinutesWatched"}),
        ("search_terms", {"dimensions": "insightTrafficSourceDetail", "metrics": "views",
                          "filters": f"video=={video};insightTrafficSourceType==YT_SEARCH", "sort": "-views", "maxResults": 25}),
        ("retention_curve", {"dimensions": "elapsedVideoTimeRatio", "metrics": "audienceWatchRatio", "sort": "elapsedVideoTimeRatio", "maxResults": 100}),
    ):
        try:
            result[name] = query(token, video, start, end, **options)
        except CollectionError as exc:
            result.setdefault("optional_errors", {})[name] = str(exc)
            if str(exc) in ("http_401", "http_429"):
                break
        except Exception:
            result.setdefault("optional_errors", {})[name] = "query_error"
    duration = publication.get("actual_duration_sec")
    if duration and duration >= 30 and result.get("retention_curve"):
        point = min(result["retention_curve"], key=lambda row: abs(row["elapsedVideoTimeRatio"] - 30 / duration))
        if abs(point["elapsedVideoTimeRatio"] - 30 / duration) <= .011:
            result["initial_retention_ratio"] = point["audienceWatchRatio"]
            result["initial_retention_basis"] = "api_nearest_30_seconds"
    return result


def sync_due(*, allow_network=False, path=None, fetch=None, now=None, limit=1):
    if not allow_network:
        return {"status": "disabled", "processed": []}
    now = now or datetime.now(timezone.utc)
    processed = []
    token = None
    for _ in range(limit):
        with database(path) as conn:
            conn.execute("BEGIN IMMEDIATE")
            cooldown = conn.execute("SELECT value FROM sync_state WHERE key='cooldown'").fetchone()
            if cooldown and _instant(cooldown["value"]) > now:
                break
            publications = {p["youtube_video_id"]: p for p in _events(conn, "publication")}
            job = None
            for candidate in conn.execute("SELECT * FROM jobs WHERE status != 'complete' AND next_at <= ? ORDER BY next_at,day", (now.isoformat(),)):
                publication = publications[candidate["video_id"]]
                if publication.get("format") in ("short", "live"):
                    continue
                start, end = window(publication, candidate["day"])
                if pacific_day(now) > end + timedelta(days=2):
                    job = candidate
                    break
            if job is None:
                break
            conn.execute("UPDATE jobs SET next_at=?, status='collecting', attempts=attempts+1 WHERE video_id=? AND day=?",
                         ((now + timedelta(minutes=15)).isoformat(), job["video_id"], job["day"]))
        try:
            if fetch is None:
                import youtube_oauth
                token = token or youtube_oauth.get_valid_access_token(persist_refresh=False)
                metrics = collect(publication, start, end, token=token)
            else:
                metrics = fetch(publication, start, end)
            if not metrics or metrics.get("views") is None:
                raise CollectionError("awaiting_data")
            status = "complete"
        except CollectionError as exc:
            status = str(exc)
        except Exception:
            status = "connection_or_permission_error"
        delay = min(14, 2 ** min(job["attempts"], 4))
        with database(path) as conn:
            if status == "complete":
                _append(conn, "observation", job["video_id"], {
                    "video_id": job["video_id"], "day": job["day"], "start": str(start), "end": str(end),
                    "traffic_source": "all", "source": "youtube_analytics_api", "metrics": metrics,
                    "quality": "api_window_end_observed", "recorded_at": now.isoformat(),
                })
            conn.execute("UPDATE jobs SET status=?, next_at=? WHERE video_id=? AND day=?",
                         (status, (now + timedelta(days=delay)).isoformat(), job["video_id"], job["day"]))
            if status.startswith("http_") or status == "connection_or_permission_error":
                conn.execute("INSERT OR REPLACE INTO sync_state VALUES ('cooldown',?)",
                             ((now + timedelta(hours=6)).isoformat(),))
        processed.append({"video_id": job["video_id"], "day": job["day"], "status": status})
        if status.startswith("http_") or status == "connection_or_permission_error":
            break
    return {"status": "enabled", "processed": processed}


CSV_FIELDS = {
    "impressions": ("impressions", "impresiones"),
    "ctr": ("impressions click-through rate (%)", "impressions click-through rate", "porcentaje de clics de las impresiones (%)",
            "porcentaje de clics de las impresiones", "tasa de clics de las impresiones (%)", "tasa de clics de las impresiones"),
    "views": ("views", "visualizaciones", "vistas"),
    "watch_minutes": ("watch time (minutes)", "tiempo de visualizacion (minutos)"),
    "watch_hours": ("watch time (hours)", "tiempo de visualizacion (horas)", "tiempo de reproduccion (horas)"),
    "average_view_seconds": ("average view duration", "duracion media de las visualizaciones", "duracion media de visualizacion"),
    "average_view_percent": ("average percentage viewed (%)", "average percentage viewed", "porcentaje medio visto (%)"),
    "initial_retention_ratio": ("intro retention (%)", "retencion inicial (%)"),
    "subscribers_gained": ("subscribers gained", "suscriptores ganados", "suscriptores obtenidos"),
    "new_viewers": ("new viewers", "espectadores nuevos"),
    "returning_viewers": ("returning viewers", "espectadores recurrentes"),
}


def _metric(value, key):
    value = str(value or "").strip()
    if value in ("", "—", "-", "–", "N/A"):
        return None
    if key == "average_view_seconds" and ":" in value:
        result = 0
        for part in value.split(":"):
            result = result * 60 + int(part)
    else:
        result = float(value.rstrip("%").replace(",", "."))
    if not math.isfinite(result) or result < 0:
        raise ValueError(f"Métrica inválida: {key}")
    if key in ("ctr", "initial_retention_ratio") and result > 100:
        raise ValueError(f"Porcentaje inválido: {key}")
    return result / 100 if key in ("ctr", "initial_retention_ratio") else result


def import_studio_csv(video, day, filename, *, start, end, traffic_source="all", single_video_total=False, path=None):
    """Import a video row or a Total row from a single-video Studio export."""
    raw = Path(filename).read_bytes()
    content = raw.decode("utf-8-sig")
    dialect = csv.Sniffer().sniff(content[:4096], delimiters=",;\t")
    table = [{fold(k).strip(): v for k, v in row.items() if k}
             for row in csv.DictReader(io.StringIO(content), dialect=dialect)]
    matching = [row for row in table if video in (row.get("content"), row.get("contenido"), row.get("video id"), row.get("video_id"))]
    totals = [row for row in table if any(fold(v).strip() == "total" for v in row.values())]
    rows = matching or (totals if single_video_total else [])
    if len(rows) != 1:
        raise ValueError("El CSV debe contener una fila para el video o un único total de una exportación filtrada")
    row = rows[0]
    metrics = {key: _metric(next((row[alias] for alias in aliases if alias in row), None), key)
               for key, aliases in CSV_FIELDS.items()}
    hours = metrics.pop("watch_hours")
    if metrics["watch_minutes"] is None and hours is not None:
        metrics["watch_minutes"] = hours * 60
    if all(value is None for value in metrics.values()):
        raise ValueError("El CSV no contiene métricas compatibles")
    if metrics["initial_retention_ratio"] is not None:
        metrics["initial_retention_basis"] = "studio_intro_30_seconds"
    if not traffic_source.strip():
        raise ValueError("Indicá una fuente de tráfico o all")
    with database(path) as conn:
        publications = _events(conn, "publication", video)
        if not publications or tuple(map(str, window(publications[0], day))) != (start, end):
            raise ValueError("El período debe coincidir exactamente con el checkpoint del video")
        return _append(conn, "observation", video, {
            "video_id": video, "day": day, "start": start, "end": end,
            "traffic_source": traffic_source, "source": "youtube_studio_csv",
            "source_sha256": hashlib.sha256(raw).hexdigest(), "metrics": metrics,
            "quality": "video_row" if matching else "operator_declared_single_video_total",
        })


def _merged_observations(conn, video=None):
    from f13_youtube_reporting import reach_windows

    groups = {}
    def merge(row, provenance):
        key = (row["video_id"], row["day"], row["traffic_source"], row.get("synthetic", False))
        group = groups.setdefault(key, dict(row, metrics={}, metric_sources={}))
        group.setdefault("synthetic", False)
        for metric, value in row["metrics"].items():
            if value is not None:
                group["metrics"][metric] = value
                group["metric_sources"][metric] = provenance
        return group

    for row in _events(conn, "observation", video):
        merge(row, {"source": row["source"], "id": row["id"], "quality": row["quality"],
                    **({"sha256": row["source_sha256"]} if row.get("source_sha256") else {})})
    for row in reach_windows(conn, _events(conn, "publication", video)):
        key = (row["video_id"], row["day"], "all", row["synthetic"])
        metrics = groups.get(key, {}).get("metrics", {})
        if (row["metrics"].get("ctr") is None and all(metrics.get(k) is not None for k in ("ctr", "impressions"))):
            reported = dict(row, metrics={})
        else:
            reported = row
        group = merge(reported, {"source": row["source"], "quality": row["quality"], **row["provenance"]})
        group["reporting_coverage"] = row["provenance"]
    return list(groups.values())


def _version_for(publication, row, changes):
    version = dict(publication.get("packaging") or {})
    version.update({k: v for k, v in (publication.get("creative") or {}).items()
                    if k in ("narrative_structure", "voice_provider", "voice_rhythm", "editing_rhythm", "music_mode") and v})
    for change in sorted(changes, key=lambda event: _instant(event["effective_at"])):
        day = str(pacific_day(change["effective_at"]))
        if row["start"] <= day <= row["end"]:
            return None
        if day < row["start"]:
            if change["title"] != version.get("title") or change["thumbnail_sha256"] != version.get("thumbnail_sha256"):
                for name in STRATEGIES:
                    if name.startswith("guard_"):
                        version.pop(name, None)
            if change["thumbnail_sha256"] != version.get("thumbnail_sha256"):
                for name in ("copy", "approach", "composition", "emotion", "characters", "promise"):
                    version.pop(name, None)
            version.update({k: v for k, v in change.items() if k in STRATEGIES})
    return version


def summarize(path=None, *, minimum_videos=None, minimum_impressions=None):
    from thumbnail_copy_director import MIN_IMPRESSIONS_PER_VIDEO, MIN_VIDEOS_PER_ARM
    from f13_youtube_packaging import detections, eligible_for_learning
    minimum_videos = max(MIN_VIDEOS_PER_ARM, minimum_videos or int(os.getenv("F13_ANALYTICS_MIN_VIDEOS", "8")))
    minimum_impressions = max(MIN_IMPRESSIONS_PER_VIDEO, minimum_impressions or int(os.getenv("F13_ANALYTICS_MIN_IMPRESSIONS", "1000")))
    with database(path, readonly=True) as conn:
        publications = {p["youtube_video_id"]: p for p in _events(conn, "publication")}
        changes = {video: _events(conn, "packaging_change", video) for video in publications}
        detected = {video: detections(conn, video) for video in publications}
        experiments = {video: _events(conn, "experiment", video) for video in publications}
        observations = _merged_observations(conn)
    cohorts = {}
    for row in observations:
        publication = publications[row["video_id"]]
        if row.get("synthetic") or not eligible_for_learning(row, detected[row["video_id"]], changes[row["video_id"]]):
            continue
        if any(test["start"] <= row["end"] and test["end"] >= row["start"] for test in experiments[row["video_id"]]):
            continue
        version = _version_for(publication, row, changes[row["video_id"]])
        metrics = row["metrics"]
        impressions = metrics.get("impressions") or 0
        metric_sources = row["metric_sources"]
        if (metric_sources.get("ctr", {}).get("source") == "youtube_reporting_api"
                and os.getenv("F13_YOUTUBE_DERIVED_APPROVED") != "1"):
            continue
        if (publication.get("format") != "long" or not publication.get("category")
                or not version or not version.get("thumbnail_sha256") or not version.get("title")
                or impressions < minimum_impressions or metrics.get("ctr") is None
                or metric_sources.get("ctr") != metric_sources.get("impressions")
                or metrics.get("initial_retention_ratio") is None):
            continue
        key = (row["day"], row["traffic_source"], publication["category"], int(math.log2(impressions / minimum_impressions)),
               metrics.get("initial_retention_basis"))
        cohorts.setdefault(key, []).append((row, version))
    diagnoses, associations = [], []
    quadrants = {
        (True, True): "Posible estrategia editorial efectiva",
        (True, False): "Revisar el cumplimiento de la promesa",
        (False, True): "Explorar mejoras de empaque",
        (False, False): "Revisar tema, empaque y contenido",
    }
    for key, entries in cohorts.items():
        if len(entries) < minimum_videos:
            continue
        for row, _ in entries:
            peers = [other["metrics"] for other, _ in entries if other["video_id"] != row["video_id"]]
            if len(peers) < minimum_videos:
                continue
            ctr = median(p["ctr"] for p in peers)
            retention = median(p["initial_retention_ratio"] for p in peers)
            if row["metrics"]["ctr"] == ctr or row["metrics"]["initial_retention_ratio"] == retention:
                diagnosis = "En la mediana de al menos una métrica"
            else:
                diagnosis = quadrants[row["metrics"]["ctr"] > ctr, row["metrics"]["initial_retention_ratio"] > retention]
            diagnoses.append({"video_id": row["video_id"], "cohort": key, "diagnosis": diagnosis,
                              "peer_count": len(peers), "median_ctr": ctr, "median_retention": retention})
        for field in STRATEGIES:
            arms = {}
            for row, version in entries:
                if version.get(field) and (not field.startswith("guard_") or version.get("guard_rules_version")):
                    version_key = version.get("guard_rules_version") if field.startswith("guard_") else None
                    arms.setdefault((version_key, json.dumps(version[field], ensure_ascii=False)), []).append(row)
            eligible = {key_: samples for key_, samples in arms.items() if len(samples) >= minimum_videos}
            for (rules_version, value), samples in eligible.items():
                if sum(key_[0] == rules_version for key_ in eligible) < 2:
                    continue
                metrics = {}
                for name in ("watch_minutes", "average_view_seconds", "average_view_percent", "impressions", "views", "subscribers_gained"):
                    observed = [r["metrics"][name] for r in samples if r["metrics"].get(name) is not None]
                    metrics[name] = {"median": median(observed) if observed else None, "sample": len(observed)}
                associations.append({"field": field, "value": json.loads(value), "cohort": key,
                                     "sample": len(samples), "median_ctr": median(r["metrics"]["ctr"] for r in samples),
                                     "median_retention": median(r["metrics"]["initial_retention_ratio"] for r in samples),
                                     "median_watch_minutes": metrics["watch_minutes"]["median"], "watch_sample": metrics["watch_minutes"]["sample"],
                                     "metrics": metrics,
                                     "guard_rules_version": rules_version,
                                     "video_ids": [r["video_id"] for r in samples],
                                     "confidence": "descriptive_observational", "limitation": "Factores simultáneos y selección de audiencia. La asociación no demuestra causalidad.",
                                     "hypothesis": f"Contrastar {field} en futuros episodios comparables manteniendo las demás decisiones estables."})
    return {"diagnoses": diagnoses, "associations": associations, "minimum_videos": minimum_videos,
            "minimum_impressions": minimum_impressions, "insufficient_sample": not associations,
            "global_weight_adjustments": {}}


def project_view(project_dir, path=None):
    from f13_youtube_packaging import detections, eligible_for_learning, status as packaging_status
    from f13_youtube_reporting import status as reporting_status

    package = read_json(Path(project_dir) / "empaque_seo.json")
    pid = Path(project_dir).name
    with database(path, readonly=True) as conn:
        publications = [p for p in _events(conn, "publication") if p.get("project_id") == pid]
        for pub in publications:
            video = pub["youtube_video_id"]
            pub["checkpoints"] = [dict(job) for job in conn.execute("SELECT * FROM jobs WHERE video_id=? ORDER BY day", (video,))]
            pub["observations"] = _merged_observations(conn, video)
            pub["changes"] = _events(conn, "packaging_change", video)
            pub["external_changes"] = detections(conn, video)
            pub["packaging"] = {key: value for key, value in (pub.get("packaging") or {}).items() if key != "thumbnail"}
            for job in pub["checkpoints"]:
                start, end = window(pub, job["day"])
                job.update(start=str(start), end=str(end), due_pacific=str(end + timedelta(days=3)))
            for row in pub["observations"]:
                row["packaging_unambiguous"] = eligible_for_learning(row, pub["external_changes"], pub["changes"])
            pub["experiments"] = _events(conn, "experiment", video)
        selections = _events(conn, "local_selection", pid)
        reporting, packaging = reporting_status(conn), packaging_status(conn)
    return {"combinations": package.get("editorial_combinations", []), "publications": publications,
            "selection_history": selections, "learning": summarize(path), "reporting": reporting,
            "packaging_monitor": dict(packaging, enabled=os.getenv("F13_YOUTUBE_PACKAGING") == "1")}


def comparable_feedback(report, category, *, fields):
    """Return bounded, descriptive context scoped to the next episode."""
    if not category:
        return []
    return [item for item in (report or {}).get("associations", [])
            if item["field"] in fields and item["cohort"][0] == 28
            and item["cohort"][1] == "all" and item["cohort"][2] == category][:8]


def feedback_for_project(project_dir, *, fields):
    idea = read_json(Path(project_dir) / "guion_estructurado.json").get("idea") or {}
    category = idea.get("categoria") or idea.get("enfoque_id")
    if not category:
        return []
    try:
        return comparable_feedback(summarize(), category, fields=fields)
    except (OSError, sqlite3.Error, ValueError):
        return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("publication", "change", "experiment"):
        command = sub.add_parser(name)
        command.add_argument("json_file")
        if name != "publication":
            command.add_argument("video_id")
    command = sub.add_parser("import-studio")
    command.add_argument("video_id")
    command.add_argument("day", type=int, choices=WINDOWS)
    command.add_argument("csv_file")
    command.add_argument("--start", required=True)
    command.add_argument("--end", required=True)
    command.add_argument("--traffic", default="all")
    command.add_argument("--single-video-total", action="store_true")
    sub.add_parser("status")
    confirmation = sub.add_parser("confirm-external")
    confirmation.add_argument("video_id")
    confirmation.add_argument("detection_id")
    confirmation.add_argument("--decision", required=True, choices=("confirmed_change", "same_packaging"))
    confirmation.add_argument("--reviewer", required=True)
    confirmation.add_argument("--evidence", required=True)
    confirmation.add_argument("--effective-at")
    args = parser.parse_args()
    if args.command == "publication":
        result = register_publication(read_json(args.json_file), args.database)
    elif args.command == "change":
        result = record_change(args.video_id, read_json(args.json_file), args.database)
    elif args.command == "experiment":
        result = record_experiment(args.video_id, read_json(args.json_file), args.database)
    elif args.command == "import-studio":
        result = import_studio_csv(args.video_id, args.day, args.csv_file, start=args.start, end=args.end,
                                   traffic_source=args.traffic, single_video_total=args.single_video_total, path=args.database)
    elif args.command == "confirm-external":
        from f13_youtube_packaging import confirm
        result = confirm(args.video_id, args.detection_id, decision=args.decision, reviewer=args.reviewer,
                         evidence=args.evidence, effective_at=args.effective_at, path=args.database)
    else:
        result = summarize(args.database)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
