"""Compare published F13 packaging using read-only YouTube Data API observations."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import io
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import requests

from f13_editorial_analytics import _append, _events, _instant, database, digest, pacific_day
from f13_youtube_reporting import check_response, ReportingError

FIELDS = ("title", "description", "privacy", "thumbnail")
SOURCE = "youtube_data_api_v3"


def fingerprint(raw):
    from PIL import Image, ImageOps
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError("thumbnail_exceeds_limit")
    with Image.open(io.BytesIO(raw)) as image:
        if image.width * image.height > 4_000_000:
            raise ValueError("thumbnail_dimensions_exceed_limit")
        image = ImageOps.exif_transpose(image).convert("RGB")
        # 4:3 YouTube renditions sometimes contain letterboxing around the 16:9 upload.
        height = round(image.width * 9 / 16)
        if height < image.height:
            top = (image.height - height) // 2
            image = image.crop((0, top, image.width, top + height))
        fine_pixels = image.convert("L").resize((64, 36), Image.Resampling.LANCZOS).tobytes()
        pixels = image.resize((16, 9), Image.Resampling.LANCZOS).tobytes()
        grid = list(zip(pixels[::3], pixels[1::3], pixels[2::3]))
        gray = [sum(rgb) for rgb in grid]
        bits = [gray[y * 16 + x] > gray[y * 16 + x + 1] for y in range(9) for x in range(15)]
        return {"sha256": sha256(raw).hexdigest(), "signature": "".join("1" if bit else "0" for bit in bits),
                "grid": [value for rgb in grid for value in rgb], "fine_luma": fine_pixels.hex()}


def same_thumbnail(before, after):
    if before["sha256"] == after["sha256"]:
        return True
    hamming = sum(a != b for a, b in zip(before["signature"], after["signature"]))
    difference = sum(abs(a - b) for a, b in zip(before["grid"], after["grid"])) / len(before["grid"])
    cells = [abs(a - b) for a, b in zip(bytes.fromhex(before.get("fine_luma", "")), bytes.fromhex(after.get("fine_luma", "")))]
    max_tile = max((sum(sum(cells[y * 64 + x:y * 64 + x + 8]) for y in range(top, top + 9)) / 72
                    for top in range(0, 36, 9) for x in range(0, 64, 8)), default=0) if len(cells) == 64 * 36 else 0
    if max_tile <= 8 and (difference <= 6 and hamming <= 22 or difference <= 3):
        return True
    if difference >= 15 or max_tile >= 24 or (difference >= 8 and hamming >= 38):
        return False
    return None


def local_reference(project, package):
    image = Path(project) / "miniatura_final.png"
    try:
        thumb = fingerprint(image.read_bytes()) if image.is_file() else None
    except (OSError, ValueError, ImportError):
        thumb = None
    return {"thumbnail": thumb, "description": package.get("descripcion_seo")}


def _download_thumbnail(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in {"i.ytimg.com", "img.youtube.com", "i9.ytimg.com"}:
        raise ValueError("unexpected_thumbnail_host")
    chunks = bytearray()
    with requests.get(url, timeout=(5, 8), allow_redirects=False, stream=True) as response:
        check_response(response)
        for chunk in response.iter_content(65536):
            chunks.extend(chunk)
            if len(chunks) > 4 * 1024 * 1024:
                raise ValueError("thumbnail_exceeds_limit")
    return fingerprint(bytes(chunks))


def fetch_batch(token, channel, wanted):
    from youtube_oauth import YT_VIDEOS_URL
    response = requests.get(YT_VIDEOS_URL, params={"part": "snippet,status", "id": ",".join(wanted),
                            "fields": "items(id,snippet(channelId,title,description,thumbnails),status(privacyStatus))"},
                            headers={"Authorization": f"Bearer {token}"}, timeout=15, allow_redirects=False)
    check_response(response)
    result = {}
    for item in response.json().get("items", []):
        video = item["id"]
        snip = item["snippet"]
        if video not in wanted or snip.get("channelId") != channel:
            continue
        thumbnails = snip.get("thumbnails") or {}
        asset = next((thumbnails[key]["url"] for key in ("maxres", "standard", "high", "medium", "default")
                      if thumbnails.get(key, {}).get("url")), None)
        thumb = None
        if asset:
            try:
                thumb = _download_thumbnail(asset)
            except (OSError, ValueError, ImportError, ReportingError, requests.RequestException):
                pass
        result[video] = {"channel_id": channel, "title": snip.get("title"), "description": snip.get("description"),
                         "privacy": item.get("status", {}).get("privacyStatus"), "thumbnail": thumb}
    return result


def observe(path, publication, observed, *, now=None, synthetic=False):
    now = now or datetime.now(timezone.utc)
    video = publication["youtube_video_id"]
    if publication.get("format") != "long" or now < _instant(publication["published_at"]):
        return []
    with database(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        snapshots = [row for row in _events(conn, "packaging_poll", video) if row["synthetic"] == synthetic]
        if snapshots and _instant(snapshots[-1]["observed_at"]) >= now:
            return []
        previous = snapshots[-1] if snapshots else {}
        local = {**(publication.get("packaging") or {}), "privacy": publication.get("privacy")}
        baseline = dict(previous.get("values") or local)
        checked = dict(previous.get("checked") or {})
        events = []
        for field in FIELDS:
            before = baseline.get(field)
            after = observed.get(field)
            if after is None:
                continue
            same = same_thumbnail(before, after) if field == "thumbnail" and before is not None else before == after
            if before is not None and same is not True:
                start = checked.get(field) or publication["published_at"]
                event = {
                    "field": field, "before": before["sha256"] if field == "thumbnail" else before,
                    "observed": after["sha256"] if field == "thumbnail" else after,
                    "detected_at": now.isoformat(), "earliest_at": start, "latest_at": now.isoformat(),
                    "source": SOURCE, "confidence": "review_visual_match" if same is None else
                    ("high_visual_candidate" if field == "thumbnail" else "high_exact_value"),
                    "status": "needs_confirmation", "synthetic": synthetic,
                }
                events.append(dict(event, id=_append(conn, "packaging_detected", video, event)))
            elif before is None and field == "thumbnail":
                # An observed first image cannot be tied to a historical local SHA without reference pixels.
                event = {"field": field, "before": local.get("thumbnail_sha256"), "observed": after["sha256"],
                         "detected_at": now.isoformat(), "earliest_at": publication["published_at"],
                         "latest_at": now.isoformat(), "source": SOURCE, "confidence": "baseline_unverified",
                         "status": "needs_confirmation", "synthetic": synthetic}
                events.append(dict(event, id=_append(conn, "packaging_detected", video, event)))
            baseline[field] = after
            checked[field] = now.isoformat()
        _append(conn, "packaging_poll", video, {"observed_at": now.isoformat(), "values": baseline,
                                               "checked": checked, "synthetic": synthetic, "source": SOURCE,
                                               "channel_id": observed.get("channel_id")})
        # Only the latest successful comparison baseline is needed.
        for old in snapshots:
            conn.execute("DELETE FROM events WHERE id=?", (old["id"],))
    return events


def detections(conn, video, *, now=None):
    now = now or datetime.now(timezone.utc)
    confirmations = {row["detection_id"]: row for row in _events(conn, "packaging_confirmation", video)}
    result = []
    for row in _events(conn, "packaging_detected", video):
        if now - _instant(row["detected_at"]) >= timedelta(days=30):
            row.update(before=None, observed=None)
        if row["id"] in confirmations:
            row["confirmation"] = confirmations[row["id"]]
            row["status"] = row["confirmation"]["decision"]
        result.append(row)
    return result


def confirm(video, detection_id, *, decision, reviewer, evidence, effective_at=None, path=None):
    if decision not in ("confirmed_change", "same_packaging") or not reviewer.strip() or not evidence.strip():
        raise ValueError("Indicá decisión, revisor y evidencia.")
    with database(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        found = next((row for row in detections(conn, video) if row["id"] == detection_id), None)
        if not found or found["status"] != "needs_confirmation":
            raise ValueError("Detección inexistente o ya resuelta.")
        if decision == "confirmed_change" and (not effective_at or not _instant(found["earliest_at"]) <= _instant(effective_at) <= _instant(found["latest_at"])):
            raise ValueError("La fecha efectiva debe incluir zona horaria y pertenecer al intervalo detectado.")
        return _append(conn, "packaging_confirmation", video, dict(detection_id=detection_id, reviewer=reviewer,
                       evidence=evidence, decision=decision, effective_at=effective_at, recorded_at=datetime.now(timezone.utc).isoformat()))


def eligible_for_learning(row, changes, versions=()):
    for change in changes:
        if change["synthetic"] or change["status"] == "same_packaging":
            continue
        start = change.get("confirmation", {}).get("effective_at") or change["earliest_at"]
        if change["status"] == "confirmed_change" and str(pacific_day(start)) < row["start"] and any(
            _instant(version["effective_at"]) == _instant(start) for version in versions
        ):
            continue
        # Later windows need an explicitly registered complete replacement packaging version.
        if str(pacific_day(start)) <= row["end"]:
            return False
    return True


def status(conn):
    if conn is None:
        return {}
    row = conn.execute("SELECT value FROM sync_state WHERE key='packaging_v1'").fetchone()
    return json.loads(row["value"]) if row else {}


def sync(*, path=None, now=None, allow_network=False):
    if not allow_network:
        return {"status": "disabled"}
    now = now or datetime.now(timezone.utc)
    with database(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        previous = status(conn)
        if previous.get("next_at") and _instant(previous["next_at"]) > now:
            return previous
        publications = [pub for pub in _events(conn, "publication") if pub.get("format") == "long"]
        if not publications:
            return {"status": "no_long_publications"}
        # Redact old API titles/descriptions & image fingerprints while preserving the date exclusion.
        for kind in ("packaging_poll", "packaging_detected"):
            for row in _events(conn, kind):
                timestamp = row.get("observed_at") or row["detected_at"]
                if now - _instant(timestamp) < timedelta(days=30):
                    continue
                event_id = row.pop("id")
                if kind == "packaging_poll":
                    conn.execute("DELETE FROM events WHERE id=?", (event_id,))
                elif row["before"] is not None or row["observed"] is not None:
                    row.update(before=None, observed=None)
                    conn.execute("UPDATE events SET body=? WHERE id=?", (json.dumps(row, ensure_ascii=False), event_id))
        conn.execute("INSERT OR REPLACE INTO sync_state VALUES ('packaging_v1',?)",
                     (json.dumps(dict(previous, next_at=(now + timedelta(minutes=20)).isoformat())),))
    offset = (previous.get("offset", 0) % len(publications))
    batch = publications[offset:offset + 25]
    missing = []
    try:
        from youtube_oauth import f13_read_identity
        token, channel = f13_read_identity("packaging")
        verified = fetch_batch(token, channel, [pub["youtube_video_id"] for pub in batch])
        for pub in batch:
            video = pub["youtube_video_id"]
            if video not in verified:
                missing.append(video)
                continue
            observe(path, pub, verified[video], now=now)
        result = {"status": "partial_visibility" if missing else "ready", "last_sync": now.isoformat(),
                  "unavailable_video_ids": missing, "offset": (offset + len(batch)) % len(publications)}
        delay = 6 if offset + len(batch) >= len(publications) else 0.25
    except (ReportingError, requests.RequestException, RuntimeError, KeyError, ValueError) as exc:
        result = dict(previous, status=str(exc) if isinstance(exc, ReportingError) else "connection_or_permission_error")
        delay = getattr(exc, "delay_hours", 6)
    result["next_at"] = (now + timedelta(hours=delay)).isoformat()
    with database(path) as conn:
        conn.execute("INSERT OR REPLACE INTO sync_state VALUES ('packaging_v1',?)", (json.dumps(result),))
    return result
