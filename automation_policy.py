"""Centralized persistent Automation Policy & Duration Calibration for Reinicia Studio.

Controls Autonomous Production Mode globally so the user sets policy once (e.g. mode='automatico',
0 USD paid API budget by default, existing Chrome Flow & configured voice enabled, zero per-stage
confirmations, YouTube publishing strictly separated) and the entire 13-stage pipeline honors it.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from typing import Any

from media_tools import atomic_write_json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POLICY_PATH = os.path.join(BASE_DIR, "config", "automation_policy.json")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
_POLICY_LOCK = threading.RLock()

VALID_MODES = ("automatico", "hibrido", "manual")
VALID_RENDER_QUALITIES = ("preview", "quality_check", "final")
VALID_VISUAL_MODES = ("hybrid", "flow_required", "motion_only")
EXTRA_BUDGET_USD = 0.0

DEFAULT_POLICY: dict[str, Any] = {
    "schema_version": 2,
    "mode": "automatico",
    "default_visual_mode": "hybrid",
    "hybrid_max_flow_ratio": 0.50,
    "default_autonomous_free_voice": "edge-tts",
    "default_edge_voice": "es-MX-JorgeNeural",
    "default_edge_speed": 1.10,
    "default_voice_expressivity": "equilibrada",
    "auto_refresh_analytics_28d": False,
    "local_free_operations": True,
    "existing_browser_automation": True,
    "existing_configured_voice_provider": True,
    "automatic_flow_batches": True,
    "automatic_subtitle_generation": True,
    "automatic_motion_design": True,
    "automatic_remotion_render": True,
    "automatic_video_qa": True,
    "automatic_seo_packaging": True,
    "ask_before_every_stage": False,
    "ask_before_every_batch": False,
    "ask_before_every_generation": False,
    "ask_before_paid_usage": False,
    "publish_to_youtube_automatically": False,
    "paid_api_budget_usd": 0.0,
    "allow_new_paid_services": False,
    "allow_gemini_image_fallback": False,
    "allow_kokoro_fallback": False,
    "adaptive_audiovisual_director": True,
    "visual_style_preference": "auto",
    "visual_complexity": "auto",
    "render_engine_preference": "auto",
    "enable_autonomous_generative_scenes": True,
    "default_render_quality": "final",
    "duration_min_ratio": 0.80,
    "duration_max_ratio": 1.30,
    "qa_max_retries": 2,
    "flow_max_retries": 2,
    "flow_wave_timeout_sec": 420,
    "voice_wpm_estimates": {
        "kokoro-local": 127.0,
        "edge-tts": 162.8,
        "chatterbox-local": 142.0,
        "external-audio": 145.0,
        "gemini-tts": 146.0,
        "voicestudio": 145.0,
        "elevenlabs-v4": 148.0,
        "default": 162.8,
    },
    "updated_at": "",
}


def _read_json_safe(path: str, default: Any = None) -> Any:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError, TypeError):
        return {} if default is None else default


def normalize_policy(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Merge *raw* over DEFAULT_POLICY with strict type validation and safety invariants."""
    merged: dict[str, Any] = json.loads(json.dumps(DEFAULT_POLICY))
    src = raw if isinstance(raw, dict) else {}

    mode = str(src.get("mode") or merged["mode"]).strip().lower()
    if mode == "automatic":
        mode = "automatico"
    elif mode == "hybrid":
        mode = "hibrido"
    if mode not in VALID_MODES:
        mode = "automatico"
    merged["mode"] = mode

    bool_keys = (
        "local_free_operations",
        "existing_browser_automation",
        "existing_configured_voice_provider",
        "automatic_flow_batches",
        "automatic_subtitle_generation",
        "automatic_motion_design",
        "automatic_remotion_render",
        "automatic_video_qa",
        "automatic_seo_packaging",
        "ask_before_every_stage",
        "ask_before_every_batch",
        "ask_before_every_generation",
        "ask_before_paid_usage",
        "allow_new_paid_services",
        "allow_gemini_image_fallback",
        "allow_kokoro_fallback",
        "adaptive_audiovisual_director",
        "enable_autonomous_generative_scenes",
        "auto_refresh_analytics_28d",
    )
    for k in bool_keys:
        if k in src:
            merged[k] = bool(src[k])

    vmode = str(src.get("default_visual_mode") or merged["default_visual_mode"]).strip().lower()
    if vmode in ("hibrido", "híbrido", "hybrid_flow_motion"):
        vmode = "hybrid"
    elif vmode in ("motion-only", "remotion_only"):
        vmode = "motion_only"
    merged["default_visual_mode"] = vmode if vmode in VALID_VISUAL_MODES else "hybrid"
    style_pref = str(src.get("visual_style_preference") or merged.get("visual_style_preference") or "auto").strip().lower()
    merged["visual_style_preference"] = style_pref or "auto"
    comp_pref = str(src.get("visual_complexity") or merged.get("visual_complexity") or "auto").strip().lower()
    merged["visual_complexity"] = comp_pref if comp_pref in ("auto", "low", "medium", "high") else "auto"
    eng_pref = str(src.get("render_engine_preference") or merged.get("render_engine_preference") or "auto").strip().lower()
    merged["render_engine_preference"] = eng_pref if eng_pref in ("auto", "remotion", "hyperframes", "hybrid") else "auto"

    try:
        hr = float(src.get("hybrid_max_flow_ratio", merged["hybrid_max_flow_ratio"]))
        merged["hybrid_max_flow_ratio"] = round(max(0.15, min(1.0, hr)), 3)
    except (TypeError, ValueError):
        pass

    voice = str(src.get("default_autonomous_free_voice") or "edge-tts").strip().lower()
    merged["default_autonomous_free_voice"] = (
        voice if voice in ("edge-tts", "kokoro-local", "chatterbox-local", "gemini-tts", "external-audio") else "edge-tts"
    )
    edge_v = str(src.get("default_edge_voice") or merged.get("default_edge_voice") or "es-MX-JorgeNeural").strip()
    merged["default_edge_voice"] = edge_v if edge_v.lower().startswith("es-") else "es-MX-JorgeNeural"
    try:
        spd = float(src.get("default_edge_speed", merged.get("default_edge_speed", 1.10)))
        merged["default_edge_speed"] = round(max(0.75, min(1.50, spd)), 2)
    except (TypeError, ValueError):
        merged["default_edge_speed"] = 1.10
    expression = str(src.get('default_voice_expressivity') or 'equilibrada').strip().lower()
    merged['default_voice_expressivity'] = expression if expression in ('natural','equilibrada','cinematografica') else 'equilibrada'
    merged["voice_wpm_estimates"]["edge-tts"] = round(148.0 * merged["default_edge_speed"], 1)
    merged["voice_wpm_estimates"]["default"] = merged["voice_wpm_estimates"]["edge-tts"]

    # Hard safety invariant: never publish automatically to YouTube!
    merged["publish_to_youtube_automatically"] = False

    merged["paid_api_budget_usd"] = EXTRA_BUDGET_USD
    merged["EXTRA_BUDGET_USD"] = EXTRA_BUDGET_USD
    merged["allow_new_paid_services"] = False
    merged["allow_gemini_image_fallback"] = False

    rq = str(src.get("default_render_quality") or merged["default_render_quality"]).strip().lower()
    if rq == "final_1080p":
        rq = "final"
    merged["default_render_quality"] = rq if rq in VALID_RENDER_QUALITIES else "final"

    try:
        dmin = float(src.get("duration_min_ratio", merged["duration_min_ratio"]))
        merged["duration_min_ratio"] = round(max(0.55, min(0.95, dmin)), 3)
    except (TypeError, ValueError):
        pass
    try:
        dmax = float(src.get("duration_max_ratio", merged["duration_max_ratio"]))
        merged["duration_max_ratio"] = round(max(1.05, min(1.80, dmax)), 3)
    except (TypeError, ValueError):
        pass

    for ik, lo, hi in (("qa_max_retries", 0, 5), ("flow_max_retries", 0, 5), ("flow_wave_timeout_sec", 30, 1800)):
        try:
            merged[ik] = max(lo, min(hi, int(src.get(ik, merged[ik]))))
        except (TypeError, ValueError):
            pass

    if isinstance(src.get("voice_wpm_estimates"), dict):
        wpm_map = dict(merged["voice_wpm_estimates"])
        for k, v in src["voice_wpm_estimates"].items():
            try:
                val = float(v)
                if 80.0 <= val <= 240.0:
                    wpm_map[str(k).strip().lower()] = round(val, 1)
            except (TypeError, ValueError):
                continue
        merged["voice_wpm_estimates"] = wpm_map

    # Keep edge-tts WPM always consistent with active default_edge_speed (never stale 148.0 at 1.10x).
    merged["voice_wpm_estimates"]["edge-tts"] = round(148.0 * merged["default_edge_speed"], 1)
    merged["voice_wpm_estimates"]["default"] = merged["voice_wpm_estimates"]["edge-tts"]

    merged["updated_at"] = str(src.get("updated_at") or merged.get("updated_at") or "")
    return merged


def load_policy(ensure_file: bool = True) -> dict[str, Any]:
    """Load persistent automation policy from config/automation_policy.json."""
    with _POLICY_LOCK:
        if os.path.isfile(POLICY_PATH):
            raw = _read_json_safe(POLICY_PATH, {})
            return normalize_policy(raw)
        policy = normalize_policy(DEFAULT_POLICY)
        policy["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        if ensure_file:
            try:
                os.makedirs(os.path.dirname(POLICY_PATH), exist_ok=True)
                atomic_write_json(POLICY_PATH, policy, indent=2)
            except OSError:
                pass
        return policy


def save_policy(updates: dict[str, Any]) -> dict[str, Any]:
    """Persist updated automation policy safely."""
    with _POLICY_LOCK:
        current = load_policy(ensure_file=False)
        merged_in = {**current, **(updates or {})}
        normalized = normalize_policy(merged_in)
        normalized["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        os.makedirs(os.path.dirname(POLICY_PATH), exist_ok=True)
        atomic_write_json(POLICY_PATH, normalized, indent=2)
        return normalized


def parse_rate_multiplier(edge_rate: str = "-2%") -> float:
    """Convert an Edge-TTS rate string like '-2%' or '+5%' to a speaking-speed multiplier."""
    m = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*%\s*$", str(edge_rate or "0%"))
    if not m:
        return 1.0
    pct = max(-35.0, min(35.0, float(m.group(1))))
    return round(1.0 + (pct / 100.0), 4)


def get_active_voice_wpm(
    provider: str = "",
    edge_rate: str = "",
    edge_speed: float | None = None,
) -> tuple[float, str]:
    """Estimate natural spoken words-per-minute for the selected voice provider (centralized F13-safe source)."""
    policy = load_policy(ensure_file=False)
    prov = str(provider or policy.get("default_autonomous_free_voice") or "edge-tts").strip().lower()
    wpm_map = policy.get("voice_wpm_estimates") or DEFAULT_POLICY["voice_wpm_estimates"]
    if prov == "edge-tts":
        if edge_speed is not None:
            try:
                spd = max(0.75, min(1.50, float(edge_speed)))
            except (TypeError, ValueError):
                spd = float(policy.get("default_edge_speed") or 1.10)
            base_wpm = round(148.0 * spd, 1)
        elif str(edge_rate or "").strip():
            base_wpm = round(148.0 * parse_rate_multiplier(edge_rate), 1)
        else:
            spd = float(policy.get("default_edge_speed") or 1.10)
            base_wpm = round(148.0 * spd, 1)
    else:
        base_wpm = float(wpm_map.get(prov) or wpm_map.get("default") or 162.8)
    return max(100.0, min(225.0, round(base_wpm, 1))), prov


def resolve_f13_voice_settings(
    dossier: dict[str, Any] | None = None,
    *,
    provider_override: str = "",
    edge_voice_override: str = "",
    edge_speed_override: float | None = None,
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Resolve effective F13 voice provider, Edge voice/speed, and WPM without inheriting legacy config.json."""
    pol = policy or load_policy(ensure_file=False)
    dos = dossier if isinstance(dossier, dict) else {}
    raw_prov = str(
        provider_override
        or dos.get("voice_provider")
        or dos.get("preferred_voice_provider")
        or pol.get("default_autonomous_free_voice")
        or "edge-tts"
    ).strip().lower()
    allowed = ("edge-tts", "kokoro-local", "chatterbox-local", "external-audio", "gemini-tts")
    prov = raw_prov if raw_prov in allowed else "edge-tts"
    edge_voice = str(
        edge_voice_override
        or dos.get("edge_voice")
        or pol.get("default_edge_voice")
        or "es-MX-JorgeNeural"
    ).strip() or "es-MX-JorgeNeural"
    raw_speed = (
        edge_speed_override
        if edge_speed_override is not None
        else (dos.get("edge_speed") if dos.get("edge_speed") is not None else pol.get("default_edge_speed", 1.10))
    )
    try:
        edge_speed = round(max(0.75, min(1.50, float(raw_speed))), 2)
    except (TypeError, ValueError):
        edge_speed = 1.10
    wpm, resolved_prov = get_active_voice_wpm(
        provider=prov,
        edge_speed=(edge_speed if prov == "edge-tts" else None),
    )
    return {
        "provider": resolved_prov,
        "edge_voice": edge_voice,
        "edge_speed": edge_speed,
        "effective_wpm": wpm,
    }


def compute_duration_targets(
    target_duration_min: float,
    provider: str = "",
    edge_rate: str = "",
    policy: dict[str, Any] | None = None,
    edge_speed: float | None = None,
) -> dict[str, Any]:
    """Compute exact target/min/max word counts and seconds for a requested video duration."""
    pol = policy or load_policy(ensure_file=False)
    dur_min = max(0.25, float(target_duration_min or 4.0))
    wpm, prov = get_active_voice_wpm(provider=provider, edge_rate=edge_rate, edge_speed=edge_speed)
    min_ratio = float(pol.get("duration_min_ratio") or 0.80)
    max_ratio = float(pol.get("duration_max_ratio") or 1.30)
    target_sec = round(dur_min * 60.0, 2)
    target_words = max(25, int(round(dur_min * wpm)))
    min_words = max(20, int(round(target_words * min_ratio)))
    max_words = max(min_words + 20, int(round(target_words * max_ratio)))
    return {
        "target_duration_min": round(dur_min, 2),
        "target_sec": target_sec,
        "min_sec": round(target_sec * min_ratio, 2),
        "max_sec": round(target_sec * max_ratio, 2),
        "voice_provider": prov,
        "wpm": wpm,
        "target_words": target_words,
        "min_words": min_words,
        "max_words": max_words,
        "duration_min_ratio": min_ratio,
        "duration_max_ratio": max_ratio,
    }


def evaluate_duration_compliance(
    actual_sec: float,
    target_duration_min: float,
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Check whether actual synthesized audio / MP4 duration satisfies the requested duration tolerance."""
    pol = policy or load_policy(ensure_file=False)
    target_sec = max(1.0, float(target_duration_min or 4.0) * 60.0)
    min_ratio = float(pol.get("duration_min_ratio") or 0.80)
    max_ratio = float(pol.get("duration_max_ratio") or 1.30)
    actual = max(0.0, float(actual_sec or 0.0))
    ratio = round(actual / target_sec, 3) if target_sec > 0 else 0.0
    too_short = actual < (target_sec * min_ratio)
    too_long = actual > (target_sec * max_ratio)
    ok = (actual > 0.0) and (not too_short) and (not too_long)
    msg = ""
    if actual <= 0.0:
        msg = "Duración real nula (0.0s)."
    elif too_short:
        msg = (
            f"Duración insuficiente: {actual / 60.0:.2f} min ({actual:.1f}s) frente al objetivo de "
            f"{target_sec / 60.0:.2f} min ({ratio * 100:.0f}%, mínimo exigido {min_ratio * 100:.0f}%)."
        )
    elif too_long:
        msg = (
            f"Duración excedida: {actual / 60.0:.2f} min ({actual:.1f}s) frente al objetivo de "
            f"{target_sec / 60.0:.2f} min ({ratio * 100:.0f}%, máximo permitido {max_ratio * 100:.0f}%)."
        )
    return {
        "ok": ok,
        "too_short": too_short,
        "too_long": too_long,
        "actual_sec": round(actual, 2),
        "actual_min": round(actual / 60.0, 2),
        "target_sec": round(target_sec, 2),
        "target_min": round(target_sec / 60.0, 2),
        "ratio": ratio,
        "min_ratio": min_ratio,
        "max_ratio": max_ratio,
        "message": msg,
    }


def allow_existing_paid_within_budget(
    policy: dict[str, Any] | None = None,
    known_cost_so_far_usd: float = 0.0,
    estimated_additional_usd: float = 0.0,
) -> bool:
    """Return True if global policy allows paid APIs within the configured USD budget."""
    pol = policy or load_policy(ensure_file=False)
    budget = float(pol.get("paid_api_budget_usd") or 0.0)
    spent = max(0.0, float(known_cost_so_far_usd or 0.0))
    add = max(0.0, float(estimated_additional_usd or 0.0))
    return budget > 0.0 and (spent + add) <= budget and spent < budget


def get_project_known_spend_usd(project_dir: str = "") -> float:
    """Read accumulated verified/known USD spend from *project_dir*/expediente.json safely (read-only)."""
    if not project_dir:
        return 0.0
    exp = _read_json_safe(os.path.join(os.path.abspath(project_dir), "expediente.json"), {}) or {}
    cu = exp.get("cost_usage") if isinstance(exp.get("cost_usage"), dict) else {}
    try:
        return max(0.0, float(cu.get("known_cost_usd", cu.get("estimated_usd", 0.0)) or 0.0))
    except (TypeError, ValueError):
        return 0.0


def evaluate_paid_budget_guard(
    *,
    provider: str = "",
    project_dir: str = "",
    estimated_cost_usd: float | None = None,
    cost_tier: str = "paid_metered",
    policy: dict[str, Any] | None = None,
    explicit_confirm_paid: bool = False,
) -> dict[str, Any]:
    """Single source of truth for paid API & external credit budget enforcement across F13.

    Rules (P2.1):
    - ``paid_api_budget_usd`` in ``automation_policy.json`` is the sole authoritative cap.
    - Free local/free providers (``cost_tier == 'free'``) are always allowed.
    - Budget ``$0`` ALWAYS blocks paid/metered providers before execution.
    - Unknown cost (``estimated_cost_usd is None``) is NEVER treated as ``$0``: requires
      budget > 0 AND explicit human confirmation (or non-paid tier).
    - Known cost that would exceed remaining budget is blocked BEFORE execution.
    """
    pol = policy or load_policy(ensure_file=False)
    budget = float(pol.get("paid_api_budget_usd") or 0.0)
    spent = get_project_known_spend_usd(project_dir)
    remaining = round(max(0.0, budget - spent), 6)
    tier = str(cost_tier or "paid_metered").strip().lower()

    if tier in ("free", "local", "free_or_session"):
        return {
            "allowed": True,
            "code": "FREE_PROVIDER",
            "provider": provider,
            "budget_usd": budget,
            "spent_usd": spent,
            "remaining_usd": remaining,
            "estimated_cost_usd": 0.0 if tier in ("free", "local") else None,
            "cost_known": tier in ("free", "local"),
            "reason": "",
        }

    if budget <= 0.0:
        return {
            "allowed": False,
            "code": "PAID_BUDGET_ZERO",
            "provider": provider,
            "budget_usd": budget,
            "spent_usd": spent,
            "remaining_usd": 0.0,
            "estimated_cost_usd": estimated_cost_usd,
            "cost_known": estimated_cost_usd is not None,
            "reason": (
                f"Bloqueado por presupuesto ($0.00): el proveedor '{provider}' ({tier}) requiere "
                "paid_api_budget_usd > 0 en config/automation_policy.json."
            ),
        }

    if estimated_cost_usd is None:
        if not allow_existing_paid_within_budget(pol, known_cost_so_far_usd=spent):
            return {
                "allowed": False,
                "code": "PAID_BUDGET_EXCEEDED",
                "provider": provider,
                "budget_usd": budget,
                "spent_usd": spent,
                "remaining_usd": remaining,
                "estimated_cost_usd": None,
                "cost_known": False,
                "reason": f"Bloqueado: el gasto acumulado (${spent:.4f}) alcanzó el tope (${budget:.4f}).",
            }
        if not explicit_confirm_paid:
            return {
                "allowed": False,
                "code": "UNKNOWN_COST_REQUIRES_CONFIRMATION",
                "provider": provider,
                "budget_usd": budget,
                "spent_usd": spent,
                "remaining_usd": remaining,
                "estimated_cost_usd": None,
                "cost_known": False,
                "reason": (
                    f"Bloqueado: el costo de '{provider}' es desconocido (no se asume $0) y requiere "
                    "confirmación explícita del usuario."
                ),
            }
        return {
            "allowed": True,
            "code": "OK_UNKNOWN_COST_CONFIRMED",
            "provider": provider,
            "budget_usd": budget,
            "spent_usd": spent,
            "remaining_usd": remaining,
            "estimated_cost_usd": None,
            "cost_known": False,
            "reason": "",
        }

    est = max(0.0, float(estimated_cost_usd))
    if not allow_existing_paid_within_budget(pol, known_cost_so_far_usd=spent, estimated_additional_usd=est):
        return {
            "allowed": False,
            "code": "PAID_BUDGET_EXCEEDED",
            "provider": provider,
            "budget_usd": budget,
            "spent_usd": spent,
            "remaining_usd": remaining,
            "estimated_cost_usd": est,
            "cost_known": True,
            "reason": (
                f"Bloqueado: '{provider}' estima ${est:.4f} y superaría el presupuesto restante "
                f"(${remaining:.4f} de ${budget:.4f})."
            ),
        }
    return {
        "allowed": True,
        "code": "OK_WITHIN_BUDGET",
        "provider": provider,
        "budget_usd": budget,
        "spent_usd": spent,
        "remaining_usd": round(max(0.0, remaining - est), 6),
        "estimated_cost_usd": est,
        "cost_known": True,
        "reason": "",
    }
