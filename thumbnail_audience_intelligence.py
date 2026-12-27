"""Local audience evidence and auditable, reversible analytics observations."""
from __future__ import annotations
import hashlib
import math
from datetime import datetime, timezone
from pathlib import Path
from thumbnail_editorial_intelligence import read_json, write_artifact, digest

ROOT = Path(__file__).resolve().parent


def analyze_audience(brief, *, analytics_path=None, comments_path=None):
    analytics_path = Path(analytics_path) if analytics_path else ROOT / "work/channel_studio_28d.json"
    sources, observations = [], []
    if analytics_path.is_file():
        doc = read_json(analytics_path)
        sources.append({"path": str(analytics_path), "sha256": hashlib.sha256(analytics_path.read_bytes()).hexdigest(),
                        "window": {"start": doc.get("start_date"), "end": doc.get("end_date")}, "scope": "channel_not_episode"})
        observations.append({"kind": "local_analytics_snapshot", "status": "observed_in_local_export",
                             "channel": (doc.get("channel") or {}).get("title"), "metrics": doc.get("analytics") or {},
                             "source_index": 0, "note": "Agregado del canal: no demuestra preferencias ni CTR de esta propuesta."})
        segments = {"long": [], "short": [], "unknown": []}
        for video in doc.get("videos") or []:
            flag = video.get("is_short")
            segment = "short" if flag is True else "long" if flag is False else "unknown"
            segments[segment].append({k: video[k] for k in ("video_id", "title", "views", "duration_sec",
                                                             "avg_view_sec", "avg_view_percentage") if k in video})
        observations.append({"kind": "channel_history", "segments": segments, "source_index": 0,
                             "traffic_sources": doc.get("traffic_sources") or [],
                             "scope": "channel aggregate traffic; format-separated video rows"})
    if comments_path and Path(comments_path).is_file():
        doc = read_json(comments_path)
        rows = doc if isinstance(doc, list) else doc.get("comments", [])
        sources.append({"path": str(comments_path), "sha256": hashlib.sha256(Path(comments_path).read_bytes()).hexdigest()})
        for i, row in enumerate(rows):
            # Exclude names, IDs and avatars from editorial exports.
            text = row.get("text", "") if isinstance(row, dict) else str(row)
            if text:
                observations.append({"kind": "comment", "text": text, "row": i, "source_index": len(sources)-1,
                                     "status": "observed_comment_not_representative_preference"})
    fields = brief["fields"]
    hypotheses = []
    for name, field in (("daily_problem", "viewer_problem"), ("desire", "promised_transformation"),
                        ("frustration", "main_conflict"), ("curiosity", "revealed_cause")):
        hypotheses.append({"dimension": name, "value": fields[field]["value"], "evidence_ids": fields[field]["evidence_ids"],
                           "status": "editorial_hypothesis" if fields[field]["value"] else "unknown"})
    hypotheses.extend([
        {"dimension": "objection", "value": "¿Esto describe lo que me pasa?", "status": "editorial_hypothesis"},
        {"dimension": "viewer_question", "value": brief["title"] or None, "status": "editorial_hypothesis"},
        {"dimension": "natural_language", "value": "Voseo rioplatense del canal; validar con comentarios.", "status": "editorial_hypothesis"},
        {"dimension": "knowledge_level", "value": None, "status": "unknown"},
    ])
    return {"schema_version": 1, "project_id": brief["project_id"], "script_sha256": brief["script_sha256"],
            "target_audience": fields["target_audience"], "sources": sources, "observations": observations,
            "hypotheses": hypotheses, "preference_status": "hypotheses_not_demonstrated_preferences",
            "external_calls": 0, "applied_score_adjustment": 0}


def record_measurement(project_id, measurement, registry_path=None):
    """Append versioned observations without contaminating legacy real_results/priors."""
    import thumbnail_copy_director as copy
    path = registry_path or copy.default_registry_path()
    doc = copy._load_registry(path)
    ep = copy._episode(doc, project_id)
    required = ("video_id", "variant_id", "impressions", "ctr", "views", "initial_retention",
                "average_view_duration", "traffic_source", "title", "thumbnail_sha256", "psychological_concept",
                "visual_style", "published_at", "window_start", "window_end", "source", "cohort", "audience_segment")
    if any(k not in measurement for k in required):
        raise ValueError("Medición incompleta: deben declararse métricas ausentes como null y contexto de comparación.")
    if measurement["source"] != "youtube_analytics":
        raise ValueError("Solo resultados declarados de YouTube Analytics; no estimaciones.")
    for key in ("impressions", "views", "average_view_duration", "ctr", "initial_retention"):
        value = measurement[key]
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0):
            raise ValueError(f"Métrica inválida: {key}")
    for key in ("ctr", "initial_retention"):
        if measurement[key] is not None and measurement[key] > 1:
            raise ValueError(f"{key} usa fracción 0..1, no porcentaje")
    if not any(s["variant_id"] == measurement["variant_id"] for s in ep["proposals"]["selected"]):
        raise ValueError("Variante no registrada")
    start = datetime.fromisoformat(measurement["window_start"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(measurement["window_end"].replace("Z", "+00:00"))
    if end <= start: raise ValueError("Ventana inválida")
    entry = dict(measurement, measurement_id=digest(measurement), recorded_at=datetime.now(timezone.utc).isoformat())
    rows = ep.setdefault("editorial_measurements", [])
    if not any(r["measurement_id"] == entry["measurement_id"] for r in rows):
        rows.append(entry)
        write_artifact(path, doc)
    return entry


def compare_measurements(registry_path=None, *, min_videos=8, min_impressions=1000):
    import thumbnail_copy_director as copy
    minimum = max(min_videos, copy.MIN_VIDEOS_PER_ARM)
    impressions = max(min_impressions, copy.MIN_IMPRESSIONS_PER_VIDEO)
    doc = copy._load_registry(registry_path or copy.default_registry_path())
    groups = {}; excluded = []
    for ep in doc["episodes"].values():
        for r in ep.get("editorial_measurements", []):
            context = ("cohort", "audience_segment", "traffic_source", "published_at", "window_start", "window_end", "title", "thumbnail_sha256")
            if any(not r.get(k) for k in context) or r.get("ctr") is None or (r.get("impressions") or 0) < impressions:
                excluded.append(r["measurement_id"]); continue
            published = datetime.fromisoformat(r["published_at"].replace("Z", "+00:00"))
            start = datetime.fromisoformat(r["window_start"].replace("Z", "+00:00"))
            end = datetime.fromisoformat(r["window_end"].replace("Z", "+00:00"))
            key = (r["cohort"], r["audience_segment"], r["traffic_source"], (start-published).days, (end-start).total_seconds())
            groups.setdefault(key, []).append(r)
    comparisons = []
    for cohort, rows in groups.items():
        arms = {}
        for r in rows:
            # One observation per independent video per arm. Repeated snapshots are not extra videos.
            arms.setdefault(r["psychological_concept"], {})[r["video_id"]] = r
        stats = {}
        for arm, videos in arms.items():
            values = list(videos.values()); total = sum(r["impressions"] for r in values)
            stats[arm] = {"independent_videos": len(values), "impressions": total,
                          "observed_weighted_ctr": sum(r["impressions"]*r["ctr"] for r in values)/total,
                          "measurement_ids": [r["measurement_id"] for r in values]}
        sufficient = sum(v["independent_videos"] >= minimum for v in stats.values()) >= 2
        comparisons.append({"cohort": list(cohort), "arms": stats, "sample_sufficient": sufficient,
                            "confounders": ["title", "audience composition", "exposure", "visual style", "episode content"],
                            "causal_attribution": False})
    return {"comparisons": comparisons, "excluded_measurements": excluded, "minimum_videos_per_arm": minimum,
            "minimum_impressions_per_video": impressions, "automatic_weight_changes": {},
            "status": "observational_review_only", "reversible": True,
            "note": "Comparaciones descriptivas. Ningún ajuste se activa automáticamente; conservar mediciones para auditoría."}


def review_learning(cohort, approach, adjustment, *, note, registry_path=None):
    """Explicit local human review; bounded tie-breaker, never a causal conclusion.

    Call only after a human requests activation. The unchanged raw observations
    and this event remain available after revocation.
    """
    import thumbnail_copy_director as copy
    if adjustment not in (-2, -1, 0, 1, 2) or not note.strip():
        raise ValueError("Ajuste humano acotado a ±2 y justificación obligatoria")
    summary = compare_measurements(registry_path)
    group = next((g for g in summary["comparisons"] if g["cohort"] == list(cohort)), None)
    if not group or not group["sample_sufficient"] or approach not in group["arms"]:
        raise ValueError("Muestra comparable insuficiente; no se activan criterios")
    if group["arms"][approach]["independent_videos"] < summary["minimum_videos_per_arm"]:
        raise ValueError("Muestra insuficiente en el enfoque solicitado")
    path = registry_path or copy.default_registry_path()
    doc = copy._load_registry(path)
    event = {"cohort": list(cohort), "approach": approach, "adjustment": adjustment,
             "note": note, "by": "human", "action": "activate", "at": datetime.now(timezone.utc).isoformat(),
             "evidence_measurement_ids": group["arms"][approach]["measurement_ids"], "causal_claim": False}
    event["event_id"] = digest(event)
    doc.setdefault("editorial_learning_events", []).append(event)
    write_artifact(path, doc)
    return event


def revoke_learning(event_id, *, note, registry_path=None):
    import thumbnail_copy_director as copy
    path = registry_path or copy.default_registry_path()
    doc = copy._load_registry(path)
    if not note.strip() or not any(e["event_id"] == event_id for e in doc.get("editorial_learning_events", [])):
        raise ValueError("Revisión inexistente o motivo ausente")
    event = {"action": "revoke", "target_event_id": event_id, "note": note, "by": "human",
             "at": datetime.now(timezone.utc).isoformat()}
    event["event_id"] = digest(event)
    doc["editorial_learning_events"].append(event)
    write_artifact(path, doc)
    return event


def reviewed_priors(cohort, registry_path=None):
    """A review is usable only for its exact cohort while the sample remains valid."""
    if not cohort: return {}
    import thumbnail_copy_director as copy
    doc = copy._load_registry(registry_path or copy.default_registry_path())
    events = doc.get("editorial_learning_events", [])
    revoked = {e.get("target_event_id") for e in events if e["action"] == "revoke"}
    summary = compare_measurements(registry_path)
    group = next((g for g in summary["comparisons"] if g["cohort"] == list(cohort) and g["sample_sufficient"]), None)
    if not group: return {}
    result = {}
    for event in events:
        if event["action"] == "activate" and event["cohort"] == list(cohort):
            # A revoked latest decision does not silently reactivate an older one.
            result.pop(event["approach"], None)
            arm = group["arms"].get(event["approach"], {})
            if event["event_id"] not in revoked and arm.get("independent_videos", 0) >= summary["minimum_videos_per_arm"]:
                result[event["approach"]] = event["adjustment"]
    return result
