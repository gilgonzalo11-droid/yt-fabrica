"""YouTube Analytics Cohort Evaluator & Editorial Learning Loop for Reinicia Studio.

Covers Section 18 of the Reinicia Studio architecture:
- Reads legitimately available YouTube Studio / OAuth data from verified local
  snapshots (``work/channel_studio_28d.json``) or read-only OAuth status —
  NEVER invents CTR, impressions, retention, or subscriber numbers.
- Strictly focuses on long-form videos (excludes Shorts from automated
  learning recommendations).
- Compares videos fairly within age cohorts (0-7d, 8-28d, 29-90d, 90d+) and
  explicitly warns against confusing correlation with causation.
- Converts observed patterns into evidence-backed recommendations for topics,
  hooks, durations, structures, visual styles, titles, and thumbnails, saved
  into ``memoria_studio.py`` with source and timestamp.
"""

from __future__ import annotations

import json
import os
import statistics
from datetime import datetime, timezone
from typing import Any

from media_tools import atomic_write_json
import memoria_studio
import youtube_oauth

D = os.path.dirname(os.path.abspath(__file__))
STUDIO_28D_CACHE = os.path.join(D, "work", "channel_studio_28d.json")


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _read_json(path: str, default):
    if not os.path.isfile(path) or os.path.getsize(path) <= 0:
        return default
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _age_days(published_at: str) -> int | None:
    raw = str(published_at or "").strip()
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = datetime.now(timezone.utc) - dt
        return max(0, int(delta.days))
    except ValueError:
        return None


def _age_cohort(days: int | None) -> str:
    if days is None:
        return "antiguedad_desconocida"
    if days <= 7:
        return "0-7d"
    if days <= 28:
        return "8-28d"
    if days <= 90:
        return "29-90d"
    return "90d+"


def _safe_float(val: Any) -> float | None:
    if val is None or val == "":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _cache_age_hours(path: str, data: dict | None = None) -> float | None:
    if isinstance(data, dict):
        raw = str(data.get("updated_at") or data.get("fetched_at") or "").strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
            try:
                dt = datetime.strptime(raw[:19], fmt)
                return round(max(0.0, (datetime.now() - dt).total_seconds() / 3600.0), 2)
            except ValueError:
                pass
    if path and os.path.isfile(path):
        try:
            age_s = max(0.0, datetime.now().timestamp() - os.path.getmtime(path))
            return round(age_s / 3600.0, 2)
        except OSError:
            pass
    return None


def refresh_channel_analytics_oauth(days: int = 28) -> dict:
    """Explicit user-triggered refresh of YouTube Studio Analytics via connected OAuth (never alters tokens)."""
    st = youtube_oauth.get_oauth_status()
    if not st.get("connected"):
        raise RuntimeError("Canal de YouTube no conectado vía OAuth. Conectalo desde la vista 'Mi Canal' sin modificar tokens manualmente.")
    fresh = youtube_oauth.fetch_full_channel_studio(days=days, force_refresh=True)
    return {"ok": True, "days": days, "updated_at": fresh.get("updated_at", _now_iso()), "studio_data": fresh}


def maybe_refresh_channel_analytics_readonly(
    *,
    policy: dict[str, Any] | None = None,
    stale_after_hours: float = 24.0,
    allow_network: bool = False,
    days: int = 28,
) -> dict[str, Any]:
    """P2.5: Periodic read-only OAuth cache refresh ONLY when explicitly enabled in policy and stale (>24h).

    Never modifies OAuth tokens, never runs during offline tests (``allow_network=False``),
    and never refreshes when ``auto_refresh_analytics_28d`` is False.
    """
    import automation_policy

    pol = automation_policy.normalize_policy(policy) if isinstance(policy, dict) else automation_policy.load_policy(ensure_file=False)
    if not bool(pol.get("auto_refresh_analytics_28d", False)):
        return {"ok": True, "refreshed": False, "code": "DISABLED_BY_POLICY"}
    if not allow_network:
        return {"ok": True, "refreshed": False, "code": "NETWORK_DISABLED"}

    st = youtube_oauth.get_oauth_status()
    if not st.get("connected"):
        return {"ok": True, "refreshed": False, "code": "OAUTH_NOT_CONNECTED"}

    cached = _read_json(STUDIO_28D_CACHE, None)
    age_h = _cache_age_hours(STUDIO_28D_CACHE, cached if isinstance(cached, dict) else None)
    if isinstance(cached, dict) and age_h is not None and age_h <= float(stale_after_hours):
        return {"ok": True, "refreshed": False, "code": "CACHE_FRESH", "cache_age_hours": age_h}

    try:
        ref = refresh_channel_analytics_oauth(days=days)
        return {
            "ok": True,
            "refreshed": True,
            "code": "REFRESHED_READONLY",
            "updated_at": ref.get("updated_at", _now_iso()),
            "previous_age_hours": age_h,
        }
    except Exception as exc:
        return {"ok": False, "refreshed": False, "code": "REFRESH_ERROR", "error": str(exc)[:300]}


def analyze_channel_performance(
    studio_data: dict | None = None,
    source_label: str = "",
    stale_after_hours: float = 24.0,
) -> dict:
    """Analyze legitimately available long-form YouTube metrics by comparable age cohort."""
    oauth_st = youtube_oauth.get_oauth_status()
    if studio_data is None:
        studio_data = _read_json(STUDIO_28D_CACHE, None)
        source_label = source_label or (
            "work/channel_studio_28d.json (caché OAuth verificada)"
            if isinstance(studio_data, dict)
            else "sin_datos_analytics"
        )

    cache_age_h = _cache_age_hours(STUDIO_28D_CACHE, studio_data if isinstance(studio_data, dict) else None)
    cache_stale = (studio_data is None) or (cache_age_h is not None and cache_age_h > float(stale_after_hours))
    cache_status = "ausente" if studio_data is None else ("desactualizada" if cache_stale else "actualizada")

    if not isinstance(studio_data, dict):
        return {
            "ok": True,
            "data_available": False,
            "oauth_connected": bool(oauth_st.get("connected")),
            "source": source_label,
            "cache_status": cache_status,
            "cache_age_hours": cache_age_h,
            "cache_stale": True,
            "analyzed_at": _now_iso(),
            "long_form_videos_count": 0,
            "long_videos": [],
            "daily_series": [],
            "channel_summary": {},
            "cohorts": {},
            "traffic_sources": [],
            "patterns_observed": [],
            "recommendations": {},
            "causation_warning": "No hay datos de YouTube Analytics disponibles todavía. No se inventan métricas ni recomendaciones.",
        }

    raw_videos = studio_data.get("videos") or studio_data.get("top_videos") or []
    traffic_sources = studio_data.get("traffic_sources") or studio_data.get("traffic") or []
    fetched_at = str(studio_data.get("fetched_at") or studio_data.get("updated_at") or _now_iso())

    long_videos = []
    skipped_shorts = 0
    skipped_unverified_format = 0
    for v in raw_videos:
        if not isinstance(v, dict):
            continue
        dur_sec = _safe_float(v.get("duration_sec") or v.get("duration_seconds"))
        title_low = str(v.get("title") or "").lower()
        is_short = (
            bool(v.get("is_short"))
            or str(v.get("type") or "").lower() == "short"
            or "#shorts" in title_low
            or "#short" in title_low
        )
        if is_short:
            skipped_shorts += 1
            continue
        confirmed_format = str(v.get("format") or v.get("type") or "").lower()
        if confirmed_format == "live" or (confirmed_format != "long" and (dur_sec is None or 0 <= dur_sec <= 180)):
            skipped_unverified_format += 1
            continue
        days = _age_days(v.get("published_at") or v.get("publishedAt") or "")
        views = _safe_float(v.get("views") or v.get("views_28d") or v.get("views_total"))
        avg_dur = _safe_float(v.get("average_view_duration") or v.get("avg_view_duration_sec") or v.get("avg_view_duration"))
        avg_pct = _safe_float(v.get("average_view_percentage") or v.get("avg_view_pct") or v.get("retention_pct") or v.get("period_retention_pct"))
        ctr = _safe_float(v.get("ctr") or v.get("impressions_ctr"))
        impressions = _safe_float(v.get("impressions"))
        subs = _safe_float(v.get("subscribers_gained") or v.get("subs_gained"))
        comments = _safe_float(v.get("comments") or v.get("comment_count"))
        long_videos.append({
            "video_id": str(v.get("video_id") or v.get("id") or ""),
            "title": str(v.get("title") or ""),
            "duration_sec": dur_sec,
            "age_days": days,
            "cohort": _age_cohort(days),
            "views": views,
            "impressions": impressions,
            "ctr": ctr,
            "avg_view_duration_sec": avg_dur,
            "avg_view_percentage": avg_pct,
            "subscribers_gained": subs,
            "comments": comments,
        })

    # Group and normalize within each comparable age cohort
    cohorts: dict[str, dict] = {}
    by_cohort: dict[str, list[dict]] = {}
    for lv in long_videos:
        by_cohort.setdefault(lv["cohort"], []).append(lv)

    for cname, items in by_cohort.items():
        v_list = [x["views"] for x in items if x["views"] is not None]
        ret_list = [x["avg_view_percentage"] for x in items if x["avg_view_percentage"] is not None]
        ctr_list = [x["ctr"] for x in items if x["ctr"] is not None]
        med_views = statistics.median(v_list) if v_list else None
        med_ret = statistics.median(ret_list) if ret_list else None
        med_ctr = statistics.median(ctr_list) if ctr_list else None
        for it in items:
            if med_views and med_views > 0 and it["views"] is not None:
                it["relative_to_cohort_median"] = round(it["views"] / med_views, 2)
            else:
                it["relative_to_cohort_median"] = None
        cohorts[cname] = {
            "count": len(items),
            "median_views": round(med_views, 1) if med_views is not None else None,
            "median_retention_pct": round(med_ret, 1) if med_ret is not None else None,
            "median_ctr_pct": round(med_ctr, 2) if med_ctr is not None else None,
            "top_relative": sorted(
                items,
                key=lambda x: (x["relative_to_cohort_median"] if x["relative_to_cohort_median"] is not None else -1.0, x["views"] or 0.0),
                reverse=True,
            )[:5],
        }

    # Extract strictly evidence-backed patterns (never claiming causation!)
    patterns = []
    outperformers = [x for x in long_videos if (x.get("relative_to_cohort_median") or 0.0) >= 1.5]
    high_ret = [x for x in long_videos if (x.get("avg_view_percentage") or 0.0) >= 40.0]
    low_ret = [x for x in long_videos if x.get("avg_view_percentage") is not None and 0.0 < x["avg_view_percentage"] < 25.0]
    dur_out = [x["duration_sec"] for x in outperformers if x["duration_sec"]]

    if outperformers:
        patterns.append({
            "observation": f"{len(outperformers)} vídeo(s) largo(s) rindieron >= 1.5x sobre la mediana de su cohorte de antigüedad.",
            "evidence_video_ids": [x["video_id"] for x in outperformers[:5]],
            "provenance": "resultado_verificado",
        })
    if high_ret:
        patterns.append({
            "observation": f"{len(high_ret)} vídeo(s) largo(s) superaron 40% de porcentaje medio visto.",
            "evidence_video_ids": [x["video_id"] for x in high_ret[:5]],
            "provenance": "resultado_verificado",
        })
    if low_ret:
        patterns.append({
            "observation": f"{len(low_ret)} vídeo(s) largo(s) registraron < 25% de retención media; posible caída temprana en hook o ritmo.",
            "evidence_video_ids": [x["video_id"] for x in low_ret[:5]],
            "provenance": "resultado_verificado",
        })
    if traffic_sources:
        top_src = traffic_sources[0] if isinstance(traffic_sources, list) and traffic_sources else {}
        patterns.append({
            "observation": f"Principal fuente de tráfico registrada: {top_src.get('source') or top_src.get('name') or 'ver tabla'}.",
            "evidence_traffic": top_src,
            "provenance": "fuente_externa",
        })

    # Convert verified patterns into testable editorial hypotheses (never claiming certainty)
    recommended_dur = (
        f"Mantener enfoque 3–5 min (referencia observada en vídeos sobre mediana: {round(statistics.median(dur_out) / 60.0, 1)} min)"
        if dur_out
        else "Mantener objetivo base 3–5 min hasta acumular muestra comparable suficiente."
    )
    recommendations = {
        "nuevos_temas": (
            f"Explorar ángulos derivados de los {len(outperformers)} temas sobre mediana sin repetir títulos previos."
            if outperformers
            else "Priorizar temas con señal outlier externa verificada y baja saturación."
        ),
        "hooks": (
            "Revisar los primeros 15 segundos y reforzar contraste inmediato en frame 0 (se detectaron vídeos con retención < 25%)."
            if low_ret
            else "Sostener apertura directa sin saludos y comparar 4 hooks antes de guionizar."
        ),
        "duraciones": recommended_dur,
        "estructuras": "Alternar estructuras narrativas (historia_contraste, mito_descubrimiento, escalera_habitos) evitando monotonía.",
        "estilos_visuales": "Mantener cortes cada 5–8s en 3D con identidad canónica del Trío y placas Dark Mode solo tras 0:15.",
        "titulos": "Comparar 3 opciones con palabra clave al inicio y promesa concreta sin clickbait.",
        "miniaturas": "Probar variantes de <= 3 palabras con alto contraste; validar con datos reales de CTR cuando estén disponibles.",
    }

    return {
        "ok": True,
        "data_available": len(long_videos) > 0,
        "oauth_connected": bool(oauth_st.get("connected")),
        "source": source_label,
        "source_fetched_at": fetched_at,
        "cache_status": cache_status,
        "cache_age_hours": cache_age_h,
        "cache_stale": cache_stale,
        "analyzed_at": _now_iso(),
        "long_form_videos_count": len(long_videos),
        "shorts_excluded_count": skipped_shorts,
        "unverified_short_duration_count": skipped_unverified_format,
        "channel_summary": {
            "channel_title": str((studio_data.get("channel") or {}).get("title") or oauth_st.get("channel_title") or ""),
            "subscribers": (studio_data.get("channel") or {}).get("subscribers"),
            "period_totals": studio_data.get("analytics") or {},
        },
        "daily_series": list(studio_data.get("daily_series") or [])[-28:],
        "long_videos": sorted(long_videos, key=lambda x: x["views"] or 0.0, reverse=True)[:25],
        "metrics_coverage": {
            "has_impressions": any(x["impressions"] is not None for x in long_videos),
            "has_ctr": any(x["ctr"] is not None for x in long_videos),
            "has_retention": any(x["avg_view_percentage"] is not None for x in long_videos),
            "has_subscribers": any(x["subscribers_gained"] is not None for x in long_videos),
            "has_comments": any(x["comments"] is not None for x in long_videos),
        },
        "cohorts": cohorts,
        "traffic_sources": traffic_sources[:10] if isinstance(traffic_sources, list) else [],
        "patterns_observed": patterns,
        "recommendations": recommendations,
        "causation_warning": "Advertencia metodológica: los patrones observados son correlaciones históricas en la muestra disponible y NO demuestran causalidad directa.",
    }


def run_analytics_learning_stage(project_dir: str, studio_data: dict | None = None) -> dict:
    """Orchestrator entrypoint for Stage 13 (Analítica y Aprendizaje)."""
    abs_dir = os.path.abspath(project_dir)
    report = analyze_channel_performance(studio_data=studio_data)
    out_path = os.path.join(abs_dir, "analytics_learning_report.json")
    atomic_write_json(out_path, report, indent=2)

    if report["data_available"]:
        memoria_studio.record_editorial_entry(
            kind="aprendizaje",
            title=f"Aprendizaje Analítico ({report['long_form_videos_count']} vídeos largos)",
            payload={
                "source": report["source"],
                "patterns_count": len(report["patterns_observed"]),
                "recommendations": report["recommendations"],
                "causation_warning": report["causation_warning"],
            },
            provenance="resultado_verificado",
            source=report["source"],
            project_id=os.path.basename(abs_dir),
        )

    return {
        "ok": True,
        "model_used": "local-deterministic-engine",
        "provenance": "resultado_verificado" if report["data_available"] else "hipotesis_ia",
        "artifacts": ["analytics_learning_report.json"],
        "outputs": {
            "data_available": report["data_available"],
            "oauth_connected": report["oauth_connected"],
            "long_form_videos_count": report["long_form_videos_count"],
            "shorts_excluded_count": report["shorts_excluded_count"],
            "patterns_count": len(report["patterns_observed"]),
        },
    }


_SPANISH_STOPWORDS = {
    "para", "como", "cómo", "porque", "porqué", "cuando", "cuándo", "donde", "dónde",
    "sobre", "desde", "hasta", "entre", "hacia", "esta", "este", "estos", "estas",
    "todo", "toda", "todos", "todas", "solo", "sólo", "pero", "sino", "algo", "nada",
    "cada", "mucho", "poco", "más", "menos", "muy", "bien", "esto", "eso", "aqui",
    "aquí", "hacer", "haces", "hacés", "tener", "tenes", "tenés", "vida", "video",
    "vídeo", "canal", "reinicia", "hoy", "ayer", "mañana", "manana", "siempre", "nunca",
    "puede", "puedes", "podés", "quieres", "querés", "dejar", "cambiar", "short", "shorts",
}


def _extract_topic_tokens(title: str) -> list[str]:
    import re
    clean_t = re.sub(r"#[0-9a-zA-ZáéíóúüñÁÉÍÓÚÜÑ_]+", " ", str(title or ""))
    raw_tokens = re.findall(r"[a-zA-ZáéíóúüñÁÉÍÓÚÜÑ]{4,}", clean_t.lower())
    out: list[str] = []
    for tok in raw_tokens:
        if tok in _SPANISH_STOPWORDS:
            continue
        if tok not in out:
            out.append(tok)
    return out


def record_published_video_snapshot(
    project_dir: str,
    video_id: str,
    *,
    published_at: str = "",
    privacy: str = "private",
    extra_metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """P2.5: Link a real YouTube ``video_id`` to its F13 dossier & editorial hypotheses in ``memoria_studio.py``.

    NEVER invents video IDs or post-publication metrics.
    """
    vid = str(video_id or "").strip()
    if not vid:
        raise ValueError("Se requiere un youtube_video_id real y no vacío para vincular el expediente.")
    abs_dir = os.path.abspath(project_dir)
    dossier_p = os.path.join(abs_dir, "expediente.json")
    dossier = _read_json(dossier_p, {}) or {}
    ideas = _read_json(os.path.join(abs_dir, "ideas_editorial.json"), {}) or {}
    script = _read_json(os.path.join(abs_dir, "guion_estructurado.json"), {}) or {}
    sb = _read_json(os.path.join(abs_dir, "storyboard_continuidad.json"), {}) or {}
    seo = _read_json(os.path.join(abs_dir, "empaque_seo.json"), {}) or {}
    qa = _read_json(os.path.join(abs_dir, "qa_report.json"), {}) or {}

    selected_idea = ideas.get("selected") if isinstance(ideas.get("selected"), dict) else {}
    selected_hook = ((script.get("hooks") or {}).get("seleccionado") or {}) if isinstance(script.get("hooks"), dict) else {}
    streams = ((qa.get("technical") or {}).get("streams") or {}) if isinstance(qa, dict) else {}
    actual_dur_sec = _safe_float(streams.get("duration_sec")) or _safe_float(script.get("estimated_total_sec"))
    pub_ts = str(published_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))

    snapshot: dict[str, Any] = {
        "schema_version": 1,
        "youtube_video_id": vid,
        "project_id": str(dossier.get("project_id") or os.path.basename(abs_dir)),
        "project_dir": abs_dir,
        "published_at": pub_ts,
        "privacy": str(privacy or "private").strip().lower(),
        "tema": str(dossier.get("tema") or selected_idea.get("tema") or script.get("tema") or ""),
        "enfoque_id": str(selected_idea.get("enfoque_id") or ""),
        "hook_id": str(selected_hook.get("id") or ""),
        "hook_formula": str(selected_hook.get("formula") or ""),
        "structure_name": str(script.get("structure_name") or ""),
        "visual_mode": str(sb.get("visual_mode") or dossier.get("visual_mode") or ""),
        "selected_title": str(seo.get("titulo_ganador") or ""),
        "selected_thumbnail_id": str(seo.get("selected_thumbnail_id") or ""),
        "actual_duration_sec": round(actual_dur_sec, 2) if actual_dur_sec is not None else None,
        "qa_score": _safe_float(qa.get("score")),
        "checkpoints": {"D+1": None, "D+7": None, "D+28": None},
        "recorded_at": _now_iso(),
    }
    if isinstance(extra_metadata, dict) and extra_metadata:
        snapshot["extra_metadata"] = dict(extra_metadata)

    from f13_editorial_analytics import creative_snapshot, packaging_metadata, register_publication
    if dossier.get("project_authority") == "fabrica_13" or dossier.get("managed_by") == "fabrica_13":
        snapshot["creative"] = creative_snapshot(abs_dir, dossier)
    packaging = packaging_metadata(abs_dir, seo)
    packaging["hook"] = snapshot["hook_formula"] or snapshot["hook_id"]
    if actual_dur_sec:
        packaging["duration_band"] = f"{int(actual_dur_sec // 120) * 2}–{int(actual_dur_sec // 120) * 2 + 2} min"
    declared_format = "long" if seo.get("formato") == "video_largo_16_9" else "unknown"
    snapshot.update(format=(extra_metadata or {}).get("format", declared_format), category=packaging["category"])
    snapshot["packaging"] = packaging
    if snapshot["privacy"] in ("public", "unlisted"):
        guard = (dossier.get("monetization_guard") or {}).get("gates", {}).get("M3", {})
        approved = next((item for item in reversed(dossier.get("approvals") or []) if item.get("status") == "approved"), {})
        if guard.get("status") in ("PASS", "PASS_WITH_WARNINGS") and guard.get("decision_fingerprint") == approved.get("monetization_fingerprint"):
            try:
                import monetization_guard
                guard = monetization_guard.evaluate(abs_dir, "M3", dossier=dossier)
            except ImportError:
                pass
        if guard.get("status") in ("PASS", "PASS_WITH_WARNINGS") and guard.get("decision_fingerprint") == approved.get("monetization_fingerprint"):
            for axis in ("originality", "educational_depth", "storytelling"):
                value = (guard.get("editorial", {}).get("axes") or {}).get(axis)
                weight = (guard.get("editorial", {}).get("weights") or {}).get(axis)
                if value is not None and weight:
                    packaging["guard_" + axis] = ">=75% interno" if value / weight >= .75 else "<75% interno"
            packaging["guard_rules_version"] = guard.get("rules_version")
        snapshot.update(project_id=os.path.basename(abs_dir), packaging=packaging)
        register_publication(snapshot)

    if os.path.isfile(dossier_p):
        try:
            import project_state
            d_live = project_state.load_or_init_dossier(abs_dir)
            d_live["published_video_link"] = snapshot
            project_state.save_dossier(d_live)
        except Exception:
            pass

    memoria_studio.record_editorial_entry(
        kind="video_publicado",
        title=snapshot["selected_title"] or snapshot["tema"] or vid,
        payload=snapshot,
        provenance="resultado_verificado",
        source="analytics_engine.record_published_video_snapshot",
        project_id=snapshot["project_id"],
    )
    return {"ok": True, "snapshot": snapshot}


def get_active_editorial_learnings(
    studio_data: dict[str, Any] | None = None,
    *,
    min_sample: int = 2,
    source_label: str = "",
) -> dict[str, Any]:
    """P2.5: Structured closed-loop learning reader consumed by Stage 2–3, Director & SEO.

    Rules:
    - Excludes Shorts completely (only long-form videos analyzed via ``analyze_channel_performance``).
    - NEVER invents metrics (CTR/impressions remain None if omitted by YouTube API).
    - NEVER turns tiny samples (``sample_size < min_sample``) into hard rules or weighting boosts.
    - NEVER discards ideas when analytics data is absent.
    - Always includes explicit correlation != causation warning and evidence video IDs.
    """
    report = analyze_channel_performance(studio_data=studio_data, source_label=source_label)
    long_videos = list(report.get("long_videos") or [])
    sample_size = len(long_videos)
    min_req = max(1, int(min_sample))
    reliable = bool(report.get("data_available") and sample_size >= min_req)

    outperformers = [
        v for v in long_videos
        if ((v.get("relative_to_cohort_median") or 0.0) >= 1.5)
        or ((v.get("avg_view_percentage") or 0.0) >= 40.0)
    ]
    low_ret = [
        v for v in long_videos
        if v.get("avg_view_percentage") is not None and 0.0 < float(v["avg_view_percentage"]) < 25.0
    ]

    # Cross-reference with recorded published video hypotheses in memoria_studio
    published_entries = memoria_studio.get_editorial_memory(kind="video_publicado", limit=40)
    pub_by_vid: dict[str, dict[str, Any]] = {}
    for entry in published_entries:
        pl = entry.get("payload") if isinstance(entry.get("payload"), dict) else {}
        vid = str(pl.get("youtube_video_id") or "").strip()
        if vid and vid not in pub_by_vid:
            pub_by_vid[vid] = pl

    # Extract outperformer keywords and linked editorial patterns
    kw_counts: dict[str, int] = {}
    preferred_structures: list[str] = []
    preferred_hook_formulas: list[str] = []
    preferred_enfoques: list[str] = []
    for ov in outperformers:
        for tok in _extract_topic_tokens(ov.get("title", "")):
            kw_counts[tok] = kw_counts.get(tok, 0) + 1
        linked = pub_by_vid.get(str(ov.get("video_id") or ""))
        if linked:
            st_n = str(linked.get("structure_name") or "").strip()
            hf = str(linked.get("hook_formula") or "").strip()
            enf = str(linked.get("enfoque_id") or "").strip()
            if st_n and st_n not in preferred_structures:
                preferred_structures.append(st_n)
            if hf and hf not in preferred_hook_formulas:
                preferred_hook_formulas.append(hf)
            if enf and enf not in preferred_enfoques:
                preferred_enfoques.append(enf)

    preferred_keywords = [
        k for k, _cnt in sorted(kw_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    ]

    low_ret_warnings: list[dict[str, Any]] = []
    flagged_hook_formulas: list[str] = []
    for lv in low_ret[:5]:
        vid = str(lv.get("video_id") or "")
        linked = pub_by_vid.get(vid) or {}
        hf = str(linked.get("hook_formula") or "").strip()
        if hf and hf not in flagged_hook_formulas:
            flagged_hook_formulas.append(hf)
        low_ret_warnings.append({
            "video_id": vid,
            "title": str(lv.get("title") or "")[:90],
            "avg_view_percentage": lv.get("avg_view_percentage"),
            "linked_hook_formula": hf or None,
            "linked_enfoque_id": linked.get("enfoque_id") or None,
            "warning": (
                f"Retención baja observada ({lv.get('avg_view_percentage')}% < 25%) en '{str(lv.get('title') or vid)[:60]}'; "
                "revisar tensión y contraste visual en los primeros 15 segundos (correlación, no causalidad confirmada)."
            ),
        })

    dur_candidates = [float(v["duration_sec"]) for v in outperformers if v.get("duration_sec")]
    observed_median_min = round(statistics.median(dur_candidates) / 60.0, 2) if dur_candidates else None
    if observed_median_min is not None:
        lo_m = round(max(3.0, min(4.5, observed_median_min - 0.6)), 1)
        hi_m = round(max(lo_m + 0.5, min(5.0, observed_median_min + 0.6)), 1)
        rec_dur_range = [lo_m, hi_m]
    else:
        rec_dur_range = [3.0, 5.0]

    has_ctr = bool((report.get("metrics_coverage") or {}).get("has_ctr"))
    thumbnail_guidance = (
        "Validar variantes de miniatura de <= 3 palabras con alto contraste frente a la mediana real de CTR de su cohorte."
        if has_ctr
        else "CTR/impresiones no disponibles en la respuesta actual de YouTube API; no se declara ganador A/B ni se inventa CTR."
    )

    evidence_ids = []
    for v in outperformers + low_ret:
        vid = str(v.get("video_id") or "")
        if vid and vid not in evidence_ids:
            evidence_ids.append(vid)
    if not evidence_ids:
        evidence_ids = [str(v.get("video_id") or "") for v in long_videos[:5] if v.get("video_id")]

    if not report.get("data_available"):
        caution = "Sin muestra de vídeos largos verificados; no se aplica ponderación analítica ni se descartan propuestas."
    elif not reliable:
        caution = (
            f"Muestra insuficiente ({sample_size} < {min_req} vídeos largos comparables); "
            "las observaciones son informativas y NO se convierten en reglas rígidas ni ponderaciones automáticas."
        )
    else:
        caution = report.get("causation_warning") or (
            "Advertencia metodológica: los patrones observados son correlaciones históricas en la muestra disponible y NO demuestran causalidad directa."
        )

    from f13_editorial_analytics import summarize
    editorial_feedback = summarize()
    return {
        "schema_version": 1,
        "editorial_feedback": editorial_feedback,
        "available": bool(report.get("data_available")),
        "sample_size": sample_size,
        "min_sample": min_req,
        "reliable_for_weighting": reliable,
        "max_score_boost_pts": 4.0 if reliable else 0.0,
        "shorts_excluded_count": int(report.get("shorts_excluded_count", 0) or 0),
        "source": str(report.get("source") or "sin_datos_analytics"),
        "cache_status": str(report.get("cache_status") or "ausente"),
        "evidence_video_ids": evidence_ids[:10],
        "outperformers_count": len(outperformers),
        "low_retention_count": len(low_ret),
        "preferred_topic_keywords": preferred_keywords,
        "preferred_patterns": {
            "structures": preferred_structures,
            "hook_formulas": preferred_hook_formulas,
            "enfoques": preferred_enfoques,
        },
        "flagged_hook_formulas": flagged_hook_formulas,
        "low_retention_warnings": low_ret_warnings,
        "recommended_duration_range_min": rec_dur_range,
        "observed_outperformer_median_min": observed_median_min,
        "has_ctr": has_ctr,
        "thumbnail_guidance": thumbnail_guidance,
        "provenance": "resultado_verificado" if report.get("data_available") else "sin_datos",
        "causation_warning": caution,
        "generated_at": _now_iso(),
    }


def evaluate_video_checkpoint_tracking(
    project_dir: str,
    studio_data: dict[str, Any] | None = None,
    *,
    video_id: str = "",
    now_dt: datetime | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    """P2.5: Track published F13 video performance at D+1, D+7, and D+28 against its cohort & hypotheses.

    Never invents CTR, impressions, retention, or subscriber counts (leaves absent metrics as None).
    """
    abs_dir = os.path.abspath(project_dir)
    dossier_p = os.path.join(abs_dir, "expediente.json")
    dossier = _read_json(dossier_p, {}) or {}
    link = dossier.get("published_video_link") if isinstance(dossier.get("published_video_link"), dict) else {}
    pkg = _read_json(os.path.join(abs_dir, "publish_package.json"), {}) or {}
    yt_draft = pkg.get("youtube_draft") if isinstance(pkg.get("youtube_draft"), dict) else {}

    vid = str(video_id or link.get("youtube_video_id") or yt_draft.get("video_id") or "").strip()
    if not vid:
        return {
            "ok": True,
            "linked": False,
            "code": "NOT_YET_LINKED",
            "youtube_video_id": "",
            "active_milestone": None,
            "checkpoints": {"D+1": {"status": "pendiente"}, "D+7": {"status": "pendiente"}, "D+28": {"status": "pendiente"}},
            "message": "El expediente todavía no tiene un youtube_video_id vinculado.",
        }

    report = analyze_channel_performance(studio_data=studio_data)
    matched = next(
        (v for v in (report.get("long_videos") or []) if str(v.get("video_id") or "") == vid),
        None,
    )
    # Also scan raw studio_data in case video wasn't in top 25 slice
    if matched is None:
        raw_src = studio_data if isinstance(studio_data, dict) else (_read_json(STUDIO_28D_CACHE, {}) or {})
        for rv in (raw_src.get("videos") or raw_src.get("top_videos") or []):
            if isinstance(rv, dict) and str(rv.get("video_id") or rv.get("id") or "") == vid:
                dur_s = _safe_float(rv.get("duration_sec") or rv.get("duration_seconds"))
                pub_raw = str(rv.get("published_at") or rv.get("publishedAt") or link.get("published_at") or "")
                matched = {
                    "video_id": vid,
                    "title": str(rv.get("title") or link.get("selected_title") or ""),
                    "duration_sec": dur_s,
                    "published_at": pub_raw,
                    "views": _safe_float(rv.get("views") or rv.get("views_28d")),
                    "impressions": _safe_float(rv.get("impressions")),
                    "ctr": _safe_float(rv.get("ctr") or rv.get("impressions_ctr")),
                    "avg_view_duration_sec": _safe_float(rv.get("average_view_duration") or rv.get("avg_view_duration_sec")),
                    "avg_view_percentage": _safe_float(rv.get("average_view_percentage") or rv.get("retention_pct") or rv.get("period_retention_pct")),
                    "subscribers_gained": _safe_float(rv.get("subscribers_gained") or rv.get("subs_gained")),
                    "relative_to_cohort_median": None,
                }
                break

    # Compute age in days accurately using now_dt when supplied (for deterministic testing)
    ref_now = now_dt if now_dt is not None else datetime.now(timezone.utc)
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=timezone.utc)
    pub_str = str(
        (matched.get("published_at") if isinstance(matched, dict) else "")
        or link.get("published_at")
        or ""
    ).strip()
    days_elapsed: int | None = None
    if pub_str:
        try:
            dt_pub = datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
            if dt_pub.tzinfo is None:
                dt_pub = dt_pub.replace(tzinfo=timezone.utc)
            days_elapsed = max(0, int((ref_now - dt_pub).days))
        except ValueError:
            days_elapsed = None
    if days_elapsed is None and isinstance(matched, dict) and matched.get("age_days") is not None:
        days_elapsed = int(matched["age_days"])

    if days_elapsed is None:
        active_ms = "desconocido"
    elif days_elapsed >= 28:
        active_ms = "D+28"
    elif days_elapsed >= 7:
        active_ms = "D+7"
    elif days_elapsed >= 1:
        active_ms = "D+1"
    else:
        active_ms = "D+0"

    cohort_name = _age_cohort(days_elapsed)
    cohort_info = (report.get("cohorts") or {}).get(cohort_name) or {}
    cohort_med_views = cohort_info.get("median_views")

    metrics_snapshot = None
    if isinstance(matched, dict):
        v_views = matched.get("views")
        rel_med = matched.get("relative_to_cohort_median")
        if rel_med is None and cohort_med_views and cohort_med_views > 0 and v_views is not None:
            rel_med = round(float(v_views) / float(cohort_med_views), 2)
        metrics_snapshot = {
            "views": v_views,
            "impressions": matched.get("impressions"),
            "ctr": matched.get("ctr"),
            "avg_view_duration_sec": matched.get("avg_view_duration_sec"),
            "avg_view_percentage": matched.get("avg_view_percentage"),
            "subscribers_gained": matched.get("subscribers_gained"),
            "cohort": cohort_name,
            "cohort_median_views": cohort_med_views,
            "relative_to_cohort_median": rel_med,
            "captured_at": _now_iso(),
        }

    existing_cps = dict(link.get("checkpoints") or {})
    checkpoints: dict[str, Any] = {}
    for label, min_days in (("D+1", 1), ("D+7", 7), ("D+28", 28)):
        prev_val = existing_cps.get(label)
        if days_elapsed is not None and days_elapsed >= min_days and metrics_snapshot is not None:
            if label == active_ms or prev_val is None:
                checkpoints[label] = {"status": "capturado", "days_elapsed": days_elapsed, **metrics_snapshot}
            else:
                checkpoints[label] = prev_val
        elif isinstance(prev_val, dict):
            checkpoints[label] = prev_val
        else:
            checkpoints[label] = {
                "status": "pendiente",
                "target_day": min_days,
                "days_remaining": max(0, min_days - days_elapsed) if days_elapsed is not None else None,
            }

    if persist and os.path.isfile(dossier_p) and isinstance(link, dict) and link.get("youtube_video_id") == vid:
        try:
            import project_state
            d_live = project_state.load_or_init_dossier(abs_dir)
            if isinstance(d_live.get("published_video_link"), dict):
                d_live["published_video_link"]["checkpoints"] = checkpoints
                d_live["published_video_link"]["last_tracked_at"] = _now_iso()
                project_state.save_dossier(d_live)
        except Exception:
            pass

    from f13_editorial_analytics import project_view
    editorial = project_view(abs_dir)
    fixed = next((item for item in editorial["publications"] if item["youtube_video_id"] == vid), {})
    return {
        "ok": True,
        "linked": True,
        "youtube_video_id": vid,
        "found_in_analytics": matched is not None,
        "days_since_publish": days_elapsed,
        "active_milestone": active_ms,
        "cohort": cohort_name,
        "metrics_current": metrics_snapshot,
        "fixed_youtube_windows": fixed.get("observations", []),
        "reporting": editorial["reporting"],
        "checkpoints": checkpoints,
        "hypothesis_snapshot": {
            "enfoque_id": link.get("enfoque_id", ""),
            "hook_id": link.get("hook_id", ""),
            "hook_formula": link.get("hook_formula", ""),
            "structure_name": link.get("structure_name", ""),
            "visual_mode": link.get("visual_mode", ""),
            "selected_title": link.get("selected_title", ""),
            "selected_thumbnail_id": link.get("selected_thumbnail_id", ""),
            "actual_duration_sec": link.get("actual_duration_sec"),
        },
        "source": str(report.get("source") or "sin_datos_analytics"),
        "causation_warning": report.get("causation_warning", ""),
    }
