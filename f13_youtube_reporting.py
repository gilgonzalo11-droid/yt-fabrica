"""Read-only F13 collection from the documented YouTube channel reach report."""
from __future__ import annotations

import argparse
import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import io
import json
import os
from urllib.parse import quote, urlsplit

import requests

from f13_editorial_analytics import _append, _events, _instant, database, window
from thumbnail_editorial_intelligence import digest

TYPE = "channel_reach_basic_a1"
NAME = "REINICIA F13 Reach Basic"
BASE = "https://youtubereporting.googleapis.com/v1"
DIMENSIONS = {"date", "channel_id", "video_id"}
IMPRESSIONS = "video_thumbnail_impressions"
CTR = "video_thumbnail_impressions_ctr"


class ReportingError(RuntimeError):
    def __init__(self, code, delay_hours=6):
        super().__init__(code)
        self.delay_hours = delay_hours


def state(conn):
    if conn is None:
        return {}
    row = conn.execute("SELECT value FROM sync_state WHERE key='reporting_v1'").fetchone()
    return json.loads(row["value"]) if row else {}


def save_state(conn, value):
    conn.execute("INSERT OR REPLACE INTO sync_state VALUES ('reporting_v1',?)", (json.dumps(value),))


def status(conn):
    return dict(state(conn), enabled=os.getenv("F13_YOUTUBE_REPORTING") == "1",
                ctr_unit=os.getenv("F13_REPORTING_CTR_UNIT") or "unverified",
                weighted_ctr_enabled=os.getenv("F13_YOUTUBE_DERIVED_APPROVED") == "1")


def check_response(response):
    if response.status_code in (401, 403, 429):
        try:
            reason = response.json()["error"]["errors"][0]["reason"]
        except (ValueError, KeyError, IndexError, TypeError):
            reason = ""
        if response.status_code == 429 or reason in {"quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded",
                                                       "userRateLimitExceeded"}:
            retry = response.headers.get("Retry-After", "")
            raise ReportingError("quota_or_rate_limit", max(6, int(retry) / 3600) if retry.isdecimal() else 6)
        raise ReportingError("permission_or_api_disabled", 24)
    if not 200 <= response.status_code < 300:
        raise ReportingError(f"http_{response.status_code}")


class Client:
    def __init__(self, token, channel):
        self.auth = {"Authorization": f"Bearer {token}"}
        self.channel = channel

    def pages(self, endpoint, collection, **params):
        token = None
        seen = set()
        for _ in range(200):
            response = requests.get(BASE + endpoint, headers=self.auth, timeout=15, allow_redirects=False,
                                    params=dict(params, **({"pageToken": token} if token else {})))
            check_response(response)
            page = response.json()
            yield from page.get(collection, [])
            token = page.get("nextPageToken")
            if not token:
                return
            if token in seen:
                break
            seen.add(token)
        raise ReportingError("pagination_incomplete")

    def create_job(self):
        response = requests.post(BASE + "/jobs", headers=self.auth, timeout=15, allow_redirects=False,
                                 json={"name": NAME, "reportTypeId": TYPE})
        check_response(response)
        return response.json()

    def download(self, report):
        url = report["downloadUrl"]
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or parsed.netloc not in {"youtubereporting.googleapis.com", "www.googleapis.com"}
                or not parsed.path.startswith(("/v1/media/", "/download/v1/media/", "/download/youtubereporting/v1/media/", "/v1/jobs/"))):
            raise ReportingError("unexpected_download_url")
        with requests.get(url, headers=self.auth, timeout=(10, 45), stream=True, allow_redirects=False,
                          params=None if "alt=" in parsed.query else {"alt": "media"}) as response:
            check_response(response)
            chunks = bytearray()
            for chunk in response.iter_content(64 * 1024):
                chunks.extend(chunk)
                if len(chunks) > 32 * 1024 * 1024:
                    raise ReportingError("csv_exceeds_limit")
        return bytes(chunks)


def _csv_date(value):
    if len(value) == 8 and value.isdecimal():
        value = f"{value[:4]}-{value[4:6]}-{value[6:]}"
    return date.fromisoformat(value)


def _number(value, *, ctr=False, unit=None):
    value = (value or "").strip()
    if value in ("", "N/A", "-", "—"):
        return None
    percent = ctr and (value.endswith("%") or unit == "percent")
    number = Decimal(value.removesuffix("%") if ctr else value)
    if not number.is_finite() or number < 0:
        raise ValueError("invalid_number")
    if ctr:
        if percent:
            number /= 100
        if unit is None and not percent:
            return None
        if number > 1:
            raise ValueError("ctr_scale_mismatch")
        return float(number)
    if number != int(number) or number > 2**53:
        raise ValueError("invalid_impressions")
    return int(number)


def import_report(path, job, channel, report, raw, *, ctr_unit=None, synthetic=False):
    """Keep immutable revisions. The latest report for each day replaces its entire old dataset."""
    if ctr_unit not in (None, "percent", "fraction"):
        raise ValueError("invalid_ctr_unit")
    start = _instant(report["startTime"])
    end = _instant(report["endTime"])
    day = start.date()
    if (not timedelta(hours=23) <= end - start <= timedelta(hours=25)
            or start.hour not in (7, 8) or start.minute or start.second or start.microsecond
            or end.date() != day + timedelta(days=1)):
        raise ValueError("unexpected_report_period")
    created = _instant(report["createTime"]).isoformat()
    report_id = report["id"]
    checksum = sha256(raw).hexdigest()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
    columns = reader.fieldnames or []
    if (not DIMENSIONS <= set(columns) or set(columns) - DIMENSIONS - {IMPRESSIONS, CTR}
            or len(columns) != len(set(columns))):
        raise ValueError("unexpected_reach_dimensions")
    with database(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        allowed = {p["youtube_video_id"] for p in _events(conn, "publication") if p.get("format") == "long"}
        roster = digest(sorted(allowed))
        existing = _events(conn, "reporting_revision", job)
        for revision in existing:
            if revision["report_id"] == report_id:
                if revision["sha256"] != checksum:
                    raise ValueError("report_id_content_changed")
                if revision.get("ctr_unit") == ctr_unit and revision.get("roster") == roster and revision["synthetic"] == synthetic:
                    return False
        rows = {}
        try:
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError("invalid_csv_row")
                if _csv_date(row["date"]) != day:
                    raise ValueError("date_differs_from_report")
                if row["channel_id"] and row["channel_id"] != channel:
                    raise ValueError("channel_mismatch")
                video = row["video_id"]
                if not row["channel_id"] or video not in allowed:
                    continue
                values = {"impressions": _number(row.get(IMPRESSIONS)), "ctr": _number(row.get(CTR), ctr=True, unit=ctr_unit)}
                if video in rows and rows[video] != values:
                    raise ValueError("conflicting_duplicate_dimensions")
                rows[video] = values
        except InvalidOperation as exc:
            raise ValueError("invalid_csv_metric") from exc
        _append(conn, "reporting_revision", job, {
            "report_id": report_id, "job_id": job, "report_type": TYPE, "date": str(day), "channel_id": channel,
            "start_time": start.isoformat(), "end_time": end.isoformat(), "created_at": created, "sha256": checksum,
            "ctr_unit": ctr_unit, "rows": rows, "roster": roster, "synthetic": synthetic, "dimensions": sorted(DIMENSIONS),
        })
    return True


def reach_windows(conn, publications, *, source_state=None, allow_weighting=None, now=None):
    source_state = state(conn) if source_state is None else source_state
    allow_weighting = os.getenv("F13_YOUTUBE_DERIVED_APPROVED") == "1" if allow_weighting is None else allow_weighting
    now = now or datetime.now(timezone.utc)
    job = source_state.get("job_id")
    verified = source_state.get("authorization_checked_at")
    if (not job or not verified or now - _instant(verified) >= timedelta(days=30)):
        return []
    by_day = {}
    for report in _events(conn, "reporting_revision", job):
        if (report["channel_id"] != source_state.get("channel_id") or report["synthetic"] != source_state.get("synthetic", False)
                or ("ctr_unit_at_sync" in source_state and report.get("ctr_unit") != source_state["ctr_unit_at_sync"])):
            continue
        current = by_day.get(report["date"])
        if current is None or (report["created_at"], report["report_id"]) >= (current["created_at"], current["report_id"]):
            by_day[report["date"]] = report
    for pending in _events(conn, "reporting_revision_pending", job):
        current = by_day.get(pending["date"])
        if current and (pending["created_at"], pending["report_id"]) > (current["created_at"], current["report_id"]):
            by_day.pop(pending["date"])
    result = []
    for publication in publications:
        if publication.get("format") != "long":
            continue
        video = publication["youtube_video_id"]
        for day in (1, 7, 28):
            start, end = window(publication, day)
            reports = [by_day.get(str(start + timedelta(days=n))) for n in range(day)]
            rows = [report["rows"].get(video) if report else None for report in reports]
            if not any(row is not None for row in rows):
                continue
            metrics = {}
            if all(row is not None and row["impressions"] is not None for row in rows) and (day == 1 or allow_weighting):
                total = sum(row["impressions"] for row in rows)
                metrics["impressions"] = total
                if total > 0 and all(row["ctr"] is not None or row["impressions"] == 0 for row in rows):
                    metrics["ctr"] = sum(row["impressions"] * (row["ctr"] or 0) for row in rows) / total
            result.append({
                "video_id": video, "day": day, "traffic_source": "all", "start": str(start), "end": str(end),
                "source": "youtube_reporting_api", "synthetic": source_state.get("synthetic", False),
                "quality": "official_daily" if day == 1 else "compatible_daily_impression_weighted",
                "metrics": metrics, "provenance": {
                    "job_id": job, "report_type": TYPE, "covered_days": sum(row is not None for row in rows),
                    "required_days": day, "reports": [{key: report[key] for key in ("report_id", "date", "sha256", "ctr_unit")}
                                                    for report in reports if report],
                },
            })
    return result


def sync(*, path=None, client=None, now=None, limit=6, allow_network=False, create=False, expected_channel=None,
         force=False, ctr_unit=None):
    if client is None and not allow_network:
        return {"status": "disabled"}
    now = now or datetime.now(timezone.utc)
    with database(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        previous = state(conn)
        if previous.get("lease_until") and _instant(previous["lease_until"]) > now:
            return dict(previous, status="sync_locked")
        if not force and previous.get("next_at") and _instant(previous["next_at"]) > now:
            return previous
        save_state(conn, dict(previous, lease_until=(now + timedelta(minutes=20)).isoformat()))
    current = dict(previous)
    try:
        if client is None:
            from youtube_oauth import f13_read_identity
            access, channel = f13_read_identity("reporting")
            client = Client(access, channel)
        if expected_channel and client.channel != expected_channel:
            raise ReportingError("channel_mismatch")
        if previous.get("channel_id") not in (None, client.channel):
            raise ReportingError("previous_channel_mismatch")
        types = list(client.pages("/reportTypes", "reportTypes"))
        jobs = list(client.pages("/jobs", "jobs"))
        current.update(channel_id=client.channel, report_types=[item["id"] for item in types],
                       authorization_checked_at=now.isoformat(), synthetic=False)
        matching = [item for item in jobs if item.get("reportTypeId") == TYPE]
        selected = next((item for item in matching if item["id"] == current.get("job_id")), None)
        selected = selected or next(iter(sorted(matching, key=lambda item: (item.get("createTime", ""), item["id"]))), None)
        if not selected and create:
            if not expected_channel or TYPE not in current["report_types"]:
                raise ReportingError("creation_requires_confirmed_channel_and_supported_report")
            selected = client.create_job()
        if not selected:
            current.update(job_id=None, status="job_required" if TYPE in current["report_types"] else "report_type_unavailable")
        else:
            job = selected["id"]
            if current.get("job_id") != job:
                current.pop("checkpoint", None)
            current["job_id"] = job
            unit = ctr_unit or os.getenv("F13_REPORTING_CTR_UNIT") or None
            if current.get("ctr_unit_at_sync") != unit:
                current.pop("checkpoint", None)
            with database(path, readonly=True) as conn:
                roster = digest(sorted(p["youtube_video_id"] for p in _events(conn, "publication") if p.get("format") == "long"))
                known = {row["report_id"] for row in _events(conn, "reporting_revision", job)
                         if row.get("ctr_unit") == unit and row.get("roster") == roster and not row["synthetic"]}
            if current.get("roster_at_sync") != roster:
                current.pop("checkpoint", None)
            current.update(ctr_unit_at_sync=unit, roster_at_sync=roster)
            params = {}
            if current.get("checkpoint"):
                overlap = _instant(current["checkpoint"]) - timedelta(days=1)
                params["createdAfter"] = overlap.isoformat().replace("+00:00", "Z")
            reports = sorted(client.pages(f"/jobs/{quote(job, safe='')}/reports", "reports", **params),
                             key=lambda row: (_instant(row["createTime"]), row["id"]))
            pending = [report for report in reports if report["id"] not in known]
            if pending:
                with database(path) as conn:
                    for report in pending:
                        _append(conn, "reporting_revision_pending", job, {
                            "report_id": report["id"], "date": str(_instant(report["startTime"]).date()),
                            "created_at": _instant(report["createTime"]).isoformat(),
                        })
            imported = 0
            backlog = False
            for report in reports:
                if report["id"] not in known:
                    if imported >= limit:
                        backlog = True
                        break
                    import_report(path, job, client.channel, report, client.download(report), ctr_unit=unit)
                    known.add(report["id"])
                    imported += 1
                moment = _instant(report["createTime"]).isoformat()
                current["checkpoint"] = max(current.get("checkpoint") or moment, moment)
            current.update(status="backlog" if backlog else ("ready" if known else "awaiting_reports"),
                           records_imported=imported, ctr_unit_at_sync=unit)
        current.update(last_sync=now.isoformat(), next_at=(now + timedelta(minutes=15 if current["status"] == "backlog" else 360)).isoformat())
    except (ReportingError, requests.RequestException, ValueError, KeyError, TypeError, RuntimeError) as exc:
        code = str(exc) if isinstance(exc, ReportingError) else (
            "csv_or_protocol_error" if isinstance(exc, (ValueError, KeyError, TypeError)) else "connection_or_permission_error")
        current.update(status=code, last_attempt=now.isoformat(),
                       next_at=(now + timedelta(hours=getattr(exc, "delay_hours", 6))).isoformat())
        if code in ("permission_or_api_disabled", "oauth_read_scope_missing", "oauth_channel_identity_unverified",
                    "previous_channel_mismatch") or (code == "connection_or_permission_error" and client is None):
            current.pop("authorization_checked_at", None)
    finally:
        current.pop("lease_until", None)
        with database(path) as conn:
            save_state(conn, current)
    return current


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--sync", action="store_true")
    cli.add_argument("--create-job-for-channel")
    args = cli.parse_args()
    if args.sync or args.create_job_for_channel:
        result = sync(allow_network=True, force=True, create=bool(args.create_job_for_channel),
                      expected_channel=args.create_job_for_channel)
    else:
        with database(readonly=True) as connection:
            result = status(connection)
    print(json.dumps(result, ensure_ascii=False, indent=2))
