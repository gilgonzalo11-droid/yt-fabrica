"""Gemini voice generation with an externally verifiable zero-spend boundary."""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from hashlib import sha256
import base64
import os
import re
import time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import requests

from f13_retry_policy import TECHNICAL_RETRY_SCHEDULE_SEC as _GLOBAL_RETRY_SCHEDULE

_VERIFY_CACHE = {}
_VERIFY_CACHE_TTL_SEC = 300.0
_RETRY_DELAYS_SEC = _GLOBAL_RETRY_SCHEDULE


def clear_verification_cache():
    _VERIFY_CACHE.clear()

MODEL = "gemini-3.8-flash-tts"
LITE_MODEL = "gemini-3.8-flash-lite-tts"
PREVIEW_31_MODEL = "gemini-3.1-flash-tts-preview"
PREVIEW_25_MODEL = "gemini-2.5-flash-preview-tts"
INTERACTIONS_MODELS = frozenset((MODEL, LITE_MODEL))
GENERATE_CONTENT_MODELS = frozenset((PREVIEW_31_MODEL, PREVIEW_25_MODEL))
MODELS = (MODEL, LITE_MODEL, PREVIEW_31_MODEL, PREVIEW_25_MODEL)
MASTER_VOICE = "Orus"
STYLE = ("Voz masculina adulta, natural y cinematográfica. Español rioplatense de Buenos Aires, "
         "voseo y yeísmo rehilado. Ritmo medio regular, dicción clara, pausas breves en la puntuación "
         "y énfasis sobrio. Conservá el registro y volumen de principio a fin.")
FEMALE_STYLE = ("Voz femenina adulta, firme, cinematográfica y emocional. Español rioplatense natural "
                "de Buenos Aires con voseo, presencia íntima, dicción limpia, pausas expresivas en la "
                "puntuación y control dinámico parejo de principio a fin.")
TERMS = "https://ai.google.dev/gemini-api/terms"
API = "https://generativelanguage.googleapis.com/v1beta"
STUDIO_VOICES = {
    "Orus": "masculina, firme, segura y autoritativa",
    "Kore": "femenina, firme, cinematográfica y expresiva",
    "Charon": "masculina, profunda, serena y documental",
    "Leda": "femenina, juvenil y dinámica",
    "Algieba": "masculina, suave y reflexiva",
    "Despina": "femenina, suave y envolvente",
    "Achernar": "femenina, delicada e introspectiva",
    "Sulafat": "femenina, cálida, humana y cercana",
    "Gacrux": "femenina, madura, firme y documental",
    "Vindemiatrix": "femenina, amable y serena",
    "Puck": "masculina, animada y ágil",
    "Zephyr": "femenina, luminosa y clara",
    "Enceladus": "masculina, aireada e íntima",
    "Iapetus": "masculina, clara y directa",
    "Erinome": "femenina, clara y precisa",
    "Achird": "masculina, cercana y conversacional",
    "Alnilam": "masculina, segura y decidida",
    "Fenrir": "masculina, grave, intensa y enérgica",
    "Aoede": "ligera y aérea",
    "Autonoe": "luminosa",
    "Callirrhoe": "relajada",
    "Umbriel": "relajada",
    "Schedar": "pareja",
    "Pulcherrima": "directa",
    "Zubenelgenubi": "informal",
    "Sadachbia": "vivaz",
    "Sadaltager": "experimentada",
    "Rasalgethi": "informativa",
    "Laomedeia": "optimista",
    "Algenib": "áspera",
}
FEMALE_VOICES = frozenset(("Kore", "Leda", "Despina", "Achernar", "Sulafat", "Gacrux", "Vindemiatrix", "Zephyr", "Erinome", "Aoede"))
QUOTA_STATE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "f13_gemini_tts_quota.json")
TTS_DIAGNOSTICS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "f13_gemini_tts_diagnostics.jsonl")
RECOVERABLE_AUDIO_ERRORS = frozenset((
    "GEMINI_INVALID_AUDIO",
    "GEMINI_EMPTY_AUDIO",
    "GEMINI_TEXT_INSTEAD_OF_AUDIO",
    "GEMINI_TRUNCATED_AUDIO",
    "GEMINI_INVALID_BASE64",
    "GEMINI_TEMPORARILY_UNAVAILABLE",
    "GEMINI_CONNECTION_INTERRUPTED",
    "GEMINI_RESULT_UNCERTAIN",
))
NON_RETRYABLE_AUDIO_ERRORS = frozenset((
    "GEMINI_SAFETY_BLOCKED",
    "GEMINI_MODEL_OR_PERMISSION_UNAVAILABLE",
    "GEMINI_BILLING_NOT_PROVEN_OFF",
    "GEMINI_KEY_MISSING",
    "FREE_TIER_ACTIVATION_REQUIRED",
    "CLOUD_READ_PERMISSION_REQUIRED",
    "GEMINI_PROJECT_IDENTITY_UNVERIFIED",
    "GEMINI_PROJECT_MISMATCH",
))
SAFETY_FINISH_REASONS = frozenset(("SAFETY", "PROHIBITED_CONTENT", "RECITATION", "BLOCKLIST", "SPII", "IMAGE_SAFETY"))


def style_for_voice(voice):
    if voice in FEMALE_VOICES:
        return FEMALE_STYLE
    if STUDIO_VOICES.get(voice, "").startswith("masculina"):
        return STYLE
    return ("Español rioplatense natural con voseo, dicción clara y registro vocal estable. "
            "Interpretación conversacional y matices sobrios.")


class VoicePause(RuntimeError):
    def __init__(self, code, retry_at=None, *, error_kind="", model="", detail=""):
        super().__init__(code)
        self.retry_at = retry_at
        self.error_kind = str(error_kind or "")
        self.model = str(model or "")
        self.detail = str(detail or "")


def _cloud_get(url, headers, **kwargs):
    for attempt in range(3):
        try:
            response = requests.get(url, headers=headers, timeout=10, allow_redirects=False, **kwargs)
            if response.status_code == 200:
                return response.json()
            if response.status_code not in (502, 503, 504):
                raise VoicePause("FREE_PROJECT_VERIFICATION_FAILED")
        except requests.RequestException:
            pass
        except ValueError:
            raise VoicePause("FREE_PROJECT_VERIFICATION_FAILED") from None
        if attempt < 2:
            time.sleep(2 ** (attempt + 1))
    raise VoicePause("GEMINI_VERIFICATION_NETWORK_UNAVAILABLE", datetime.now(timezone.utc) + timedelta(minutes=5))


from contextvars import ContextVar

_ACTIVE_TTS_CALL_CTX: ContextVar[tuple[str, bool]] = ContextVar("f13_tts_call_ctx", default=("", False))


def retry_free_request(url, api_key, payload, *, timeout):
    import f13_retry_policy
    def authorized_post(*args, **kwargs):
        f13_retry_policy.reserve_request("tts")
        response = requests.post(*args, **kwargs)
        quota_kind, retry_ts = "", 0
        if response.status_code == 429:
            retry_at, quota_kind, _ = _classify_quota_response(response, datetime.now(timezone.utc))
            retry_ts = retry_at.timestamp()
        f13_retry_policy.record_request_response(response.status_code, quota_kind=quota_kind, retry_at_ts=retry_ts)
        return response


    ctx_model, single_turn = _ACTIVE_TTS_CALL_CTX.get()
    model = ctx_model
    active_budget = f13_retry_policy.get_active_budget()
    if active_budget is not None:
        turns = 1 if single_turn else active_budget.max_attempts
        last_resp = None
        for _ in range(turns):
            slot = active_budget.begin_attempt("f13_free_voice", "google_gemini_tts", model=model)
            if slot is None:
                if last_resp is not None:
                    return last_resp
                raise VoicePause(
                    "GEMINI_TEMPORARILY_UNAVAILABLE",
                    datetime.now(timezone.utc) + timedelta(minutes=2),
                    error_kind="retries_exhausted",
                    model=model,
                    detail="Presupuesto central F13 agotado para Gemini TTS.",
                )
            try:
                response = authorized_post(
                    url,
                    headers={"x-goog-api-key": api_key},
                    json=payload,
                    timeout=timeout,
                    allow_redirects=False,
                )
            except (requests.ConnectTimeout, requests.ConnectionError) as exc:
                active_budget.record_failure(
                    "f13_free_voice",
                    "google_gemini_tts",
                    model=model,
                    error_code="GEMINI_NETWORK_ERROR",
                    error_kind="network_error",
                    reason=str(exc),
                )
                if single_turn or not active_budget.can_continue_inline:
                    raise
                continue
            last_resp = response
            if response.status_code in (502, 503, 504) and not response.headers.get("Retry-After"):
                active_budget.record_failure(
                    "f13_free_voice",
                    "google_gemini_tts",
                    model=model,
                    error_code=f"HTTP_{response.status_code}",
                    error_kind="service_unavailable",
                    status_code=response.status_code,
                    reason=f"HTTP {response.status_code} Gemini TTS",
                )
                if single_turn or not active_budget.can_continue_inline:
                    return response
                continue
            if 200 <= response.status_code < 300:
                active_budget.record_success("f13_free_voice", "google_gemini_tts", model=model)
            else:
                ra_sec = 0.0
                if response.headers.get("Retry-After"):
                    try:
                        ra_sec = float(str(response.headers.get("Retry-After")).strip())
                    except ValueError:
                        ra_sec = 0.0
                active_budget.record_failure(
                    "f13_free_voice",
                    "google_gemini_tts",
                    model=model,
                    error_code=f"HTTP_{response.status_code}",
                    error_kind="quota_daily" if response.status_code == 429 else "http_error",
                    status_code=response.status_code,
                    retry_after_sec=ra_sec,
                    reason=f"HTTP {response.status_code} Gemini TTS",
                )
            return response
        return last_resp

    schedule = _RETRY_DELAYS_SEC[:2] if model in INTERACTIONS_MODELS else _RETRY_DELAYS_SEC
    if single_turn:
        schedule = (0,)
    for attempt, delay in enumerate(schedule):
        if delay:
            time.sleep(delay)
        try:
            response = authorized_post(url, headers={"x-goog-api-key": api_key}, json=payload,
                                     timeout=timeout, allow_redirects=False)
        except (requests.ConnectTimeout, requests.ConnectionError):
            if attempt == len(schedule) - 1:
                raise
            continue
        if response.status_code not in (502, 503, 504) or attempt == len(schedule) - 1 or response.headers.get("Retry-After"):
            return response


@lru_cache(maxsize=1)
def _cloud_credentials():
    import google.auth
    credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    return credentials


def _cloud_token(env=None):
    if env is None:
        env = os.environ
    if env.get("F13_GEMINI_CLOUD_ADC") != "1":
        return env.get("F13_CLOUD_READ_TOKEN", "")
    from google.auth.exceptions import TransportError
    try:
        from google.auth.transport.requests import Request
        credentials = _cloud_credentials()
        if not credentials.valid:
            credentials.refresh(Request())
        return credentials.token
    except TransportError:
        raise VoicePause("GEMINI_VERIFICATION_NETWORK_UNAVAILABLE", datetime.now(timezone.utc) + timedelta(minutes=5)) from None
    except Exception:
        raise VoicePause("CLOUD_READ_PERMISSION_REQUIRED") from None


def _load_env_map():
    vals = dict(os.environ)
    env_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.isfile(env_p):
        try:
            with open(env_p, encoding="utf-8-sig") as fh:
                for raw in fh:
                    ln = raw.strip()
                    if not ln or ln.startswith("#") or "=" not in ln:
                        continue
                    k, v = ln.split("=", 1)
                    vals.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        except OSError:
            pass
    return vals


def configured_free_project(env=None):
    if env is None:
        env = _load_env_map()
    project_id = env.get("F13_GEMINI_FREE_PROJECT", "")
    if env.get("F13_GEMINI_FREE_TTS") != "0" and re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project_id):
        return project_id
    return ""


def verify_key(api_key):
    """Resolve the exact key's owning project and check that cloud billing is off."""
    env = _load_env_map()
    return verify_free_project_key(api_key, configured_free_project(env), env)


def verify_free_project_key(api_key, project_id, env=None):
    """Verify the key's project and billing without enabling voice synthesis."""
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project_id):
        raise VoicePause("FREE_TIER_ACTIVATION_REQUIRED")
    access_token = _cloud_token() if env is None else _cloud_token(env)
    if not access_token:
        raise VoicePause("CLOUD_READ_PERMISSION_REQUIRED")
    if not api_key:
        raise VoicePause("GEMINI_KEY_MISSING")
    cache_enabled = (env if env is not None else os.environ).get("F13_VOICE_VERIFY_CACHE", "1") != "0"
    cache_key = (
        id(_cloud_get),
        sha256(str(api_key).encode("utf-8")).hexdigest(),
        project_id,
        sha256(str(access_token).encode("utf-8")).hexdigest(),
    )
    if cache_enabled:
        cached_exp = _VERIFY_CACHE.get(cache_key)
        if cached_exp and cached_exp > time.monotonic():
            return project_id
    headers = {"Authorization": f"Bearer {access_token}"}
    lookup_headers = {**headers, "x-goog-user-project": project_id}
    key_info = _cloud_get("https://apikeys.googleapis.com/v2/keys:lookupKey", lookup_headers,
                          params={"keyString": api_key})
    parent = re.fullmatch(r"projects/(\d+)/locations/global", key_info.get("parent", ""))
    if not parent or not key_info.get("name", "").startswith(parent[0] + "/keys/"):
        raise VoicePause("GEMINI_PROJECT_IDENTITY_UNVERIFIED")
    project = _cloud_get(f"https://cloudresourcemanager.googleapis.com/v3/projects/{parent[1]}", headers)
    if project.get("projectId") != project_id or project.get("name") != f"projects/{parent[1]}":
        raise VoicePause("GEMINI_PROJECT_MISMATCH")
    billing = _cloud_get(f"https://cloudbilling.googleapis.com/v1/projects/{project_id}/billingInfo", headers)
    if billing.get("billingEnabled") is not False or billing.get("billingAccountName"):
        raise VoicePause("GEMINI_BILLING_NOT_PROVEN_OFF")
    if cache_enabled:
        _VERIFY_CACHE[cache_key] = time.monotonic() + _VERIFY_CACHE_TTL_SEC
    return project_id


def _parse_duration_text(text):
    """Parse durations like '14h34m20s', '45s', '2m10.5s' from provider error messages."""
    m = re.search(r"retry\s+in\s+(?:(\d+)h)?(?:(\d+)m)?(\d+(?:\.\d+)?)s", str(text or ""), re.I)
    if not m:
        return 0.0
    hours = int(m.group(1) or 0)
    mins = int(m.group(2) or 0)
    secs = float(m.group(3) or 0.0)
    return hours * 3600.0 + mins * 60.0 + secs


def _classify_quota_response(response, now):
    delays = []
    retry_header = str(response.headers.get("Retry-After", "") or "").strip()
    if retry_header.isdecimal():
        delays.append(float(int(retry_header)))
    try:
        from email.utils import parsedate_to_datetime
        if retry_header and not retry_header.isdecimal():
            delays.append(max(0.0, (parsedate_to_datetime(retry_header) - now).total_seconds()))
    except (TypeError, ValueError):
        pass
    body_obj = {}
    try:
        body_obj = response.json() or {}
    except ValueError:
        body_obj = {}
    err_obj = body_obj.get("error") if isinstance(body_obj, dict) else {}
    if not isinstance(err_obj, dict):
        err_obj = {}
    msg = str(err_obj.get("message") or getattr(response, "text", "") or "")
    details = err_obj.get("details") or []
    details = [item for item in details if isinstance(item, dict)]

    parsed_msg_delay = _parse_duration_text(msg)
    if parsed_msg_delay > 0:
        delays.append(parsed_msg_delay)
    for item in details:
        delay = str(item.get("retryDelay", "")).removesuffix("s")
        if re.fullmatch(r"\d+(\.\d+)?", delay):
            delays.append(float(delay))

    low = (msg + " " + " ".join(str(d) for d in details)).lower()
    is_daily = (
        "requests per day" in low
        or "perday" in low.replace("_", "")
        or "per_day" in low
        or "daily" in low
        or (delays and max(delays) > 300.0)
    )
    is_rpm = (
        not is_daily
        and (
            "requests per minute" in low
            or "perminute" in low.replace("_", "")
            or "per_minute" in low
            or (delays and max(delays) <= 120.0)
        )
    )
    if is_rpm:
        wait_s = max(15.0, min(90.0, max(delays) if delays else 60.0))
        return now + timedelta(seconds=wait_s), "quota_rpm", msg[:280]
    if is_daily or not delays:
        if not delays:
            try:
                pacific = now.astimezone(ZoneInfo("America/Los_Angeles"))
                reset = (pacific + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                delays.append((reset.astimezone(timezone.utc) - now).total_seconds() + 60)
            except ZoneInfoNotFoundError:
                delays.append(25 * 3600)
        return now + timedelta(seconds=max(60.0, *delays)), "quota_daily", msg[:280]
    return now + timedelta(seconds=max(60.0, *delays)), "quota_temporary", msg[:280]


def _quota_retry(response, now):
    retry_at, _, _ = _classify_quota_response(response, now)
    return retry_at


def _load_quota_state():
    import json
    try:
        with open(QUOTA_STATE_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_quota_state(data):
    try:
        from media_tools import atomic_write_json
        os.makedirs(os.path.dirname(QUOTA_STATE_PATH), exist_ok=True)
        atomic_write_json(QUOTA_STATE_PATH, data)
    except Exception:
        pass


def record_model_quota_block(project_id, model, retry_at, *, error_kind="quota_daily", detail=""):
    if not model or not retry_at:
        return
    state = _load_quota_state()
    key = f"{project_id or 'default'}::{model}"
    state[key] = {
        "project_id": str(project_id or ""),
        "model": str(model),
        "error_kind": str(error_kind or "quota_daily"),
        "retry_at": retry_at.isoformat(),
        "detail": str(detail or "")[:280],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _save_quota_state(state)


def model_quota_retry_at(project_id, model, *, now=None):
    now = now or datetime.now(timezone.utc)
    state = _load_quota_state()
    row = state.get(f"{project_id or 'default'}::{model}") or {}
    raw_iso = row.get("retry_at")
    if not raw_iso:
        return None
    try:
        dt = datetime.fromisoformat(raw_iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt if dt > now else None
    except ValueError:
        return None


def get_tts_quota_status(project_id="", *, now=None):
    now = now or datetime.now(timezone.utc)
    pid = project_id or configured_free_project()
    out = {}
    for m in MODELS:
        r_dt = model_quota_retry_at(pid, m, now=now)
        out[m] = {
            "available": r_dt is None,
            "retry_at": r_dt.isoformat() if r_dt else "",
        }
    return out


def select_available_models(project_id="", *, block_count=1, preferred_model="", now=None):
    """Choose the emotional models in order, honoring explicit or established choices."""
    now = now or datetime.now(timezone.utc)
    pid = project_id or configured_free_project()
    preferred = (MODEL, LITE_MODEL)
    if preferred_model:
        if preferred_model not in MODELS:
            raise ValueError("Modelo Gemini TTS fuera de la ruta gratuita.")
        if preferred_model in GENERATE_CONTENT_MODELS:
            return (preferred_model,)
        preferred = (preferred_model, *(model for model in preferred if model != preferred_model))
    ready = tuple(m for m in preferred if model_quota_retry_at(pid, m, now=now) is None)
    return ready if ready else preferred


def voice_catalog(api_key, *, models=None):
    """Only provider-supplied studio and regional voices are eligible.

    Regional /v1beta/voices IDs (e.g. es-419-assistant-*) are supported by /v1beta/interactions
    models (3.8), whereas :generateContent models (3.1/2.5 preview) accept the 30 Studio voices.
    """
    voices = dict(STUDIO_VOICES)
    use_regional = True
    if models is not None:
        m_list = tuple(models)
        use_regional = bool(m_list) and any(m in INTERACTIONS_MODELS for m in m_list[:1])
    if not use_regional:
        return voices
    try:
        result = requests.get(f"{API}/voices", headers={"x-goog-api-key": api_key}, timeout=(4, 10),
                              params=[("type", "prebuilt"), ("language_code", "es-AR"),
                                      ("language_code", "es-419"), ("page_size", "40")], allow_redirects=False)
        if result.ok:
            for row in result.json().get("voices", []):
                name = row.get("id", "")
                if row.get("type") == "prebuilt" and re.fullmatch(r"[\w.-]{1,120}", name, flags=re.ASCII):
                    voices[name] = " ".join(str(row.get(key) or "") for key in
                                             ("display_name", "accent", "gender", "persona", "description"))[:180]
    except (requests.RequestException, ValueError):
        pass
    return voices


def plan_direction(project_dir, blocks, catalog, feedback=()):
    from model_router import DEFAULT_ROUTER
    import json

    visual_profile = {}
    vp_path = os.path.join(project_dir, "visual_direction_profile.json")
    if os.path.isfile(vp_path):
        try:
            with open(vp_path, encoding="utf-8") as fh:
                vp = json.load(fh)
            if isinstance(vp, dict):
                visual_profile = {
                    k: vp.get(k) for k in ("style_id", "style_name", "tone", "mood", "pacing", "voice_tone")
                    if vp.get(k)
                }
        except (OSError, ValueError):
            pass

    context = [{"id": row["block_id"], "text": row["text_prepared"]} for row in blocks]
    result = DEFAULT_ROUTER.generate_structured_json(
        task_type="editorial", stage="audio", project_dir=project_dir,
        project_id=os.path.basename(project_dir), require_ai=True, timeout_sec=55,
        system_instructions=(
            "Dirigí la narración cinematográfica de REINICIA en español latinoamericano rioplatense. "
            "Elegí UNA sola narrator_voice exacta de las claves del catálogo (masculina o femenina según "
            "la emoción, tema y tono del guion y del AI Film Director: por ejemplo Kore/Sulafat/Gacrux "
            "para narración femenina firme, cinematográfica y emocional; Orus/Charon/Fenrir para narración "
            "masculina firme o documental). Conservá esa voz en todo el video y no modifiques el texto. "
            "Devolvé SOLO un objeto JSON con claves narrator_voice y blocks (cada item con id, emotion, "
            "delivery, rhythm, pauses, intensity, emphasis, accent e intention)."
        ),
        prompt=json.dumps({
            "catalog": catalog,
            "visual_direction": visual_profile,
            "blocks": context,
            "feedback": list(feedback)[:3],
        }, ensure_ascii=False),
    )
    plan = result.get("data") or {}
    raw_voice = plan.get("narrator_voice")
    voice = ""
    if isinstance(raw_voice, str):
        cleaned = raw_voice.strip().split("(")[0].strip()
        if cleaned in catalog:
            voice = cleaned
        else:
            low_map = {k.lower(): k for k in catalog}
            voice = low_map.get(cleaned.lower(), "")
    if not voice:
        return {}
    keys = ("emotion", "delivery", "rhythm", "pauses", "intensity", "emphasis", "accent", "intention")
    rows = plan.get("blocks")
    directions = {row["id"]: {key: row[key].strip()[:100] for key in keys if isinstance(row.get(key), str)}
                  for row in rows if isinstance(row, dict) and isinstance(row.get("id"), str)} if isinstance(rows, list) else {}
    return {"narrator_voice": voice, "directions": directions, "source": result.get("active_model_name", "")}


def _pcm_to_wav_bytes(pcm_bytes, *, sample_rate=24000, channels=1, sampwidth=2):
    import io
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)
    return buf.getvalue()


def _log_tts_diagnostic(record):
    """Append safe structured Gemini TTS diagnostic JSONL (strictly without API keys or raw audio)."""
    import json
    safe = {}
    try:
        import security_utils
        for k, v in dict(record).items():
            safe[k] = security_utils.redact_secrets(v) if isinstance(v, str) else v
    except Exception:
        safe = dict(record)
    try:
        os.makedirs(os.path.dirname(TTS_DIAGNOSTICS_PATH), exist_ok=True)
        with open(TTS_DIAGNOSTICS_PATH, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(safe, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _inspect_and_normalize_audio(raw_bytes, mime_type=""):
    """Validate and normalize Gemini TTS payload into verified WAV bytes.

    Supports both native WAV (RIFF/WAVE — never double-wrapped!) and raw PCM
    (audio/l16, audio/pcm — wrapped cleanly with detected rate/channels).
    Returns (ok, wav_bytes, meta_dict, error_code, error_kind, rejection_reason).
    """
    import io
    import struct
    import wave

    mime_l = str(mime_type or "").strip().lower()
    byte_len = len(raw_bytes) if isinstance(raw_bytes, (bytes, bytearray)) else 0
    meta = {
        "mime_type": str(mime_type or ""),
        "byte_length": byte_len,
        "has_riff_wave": False,
        "sample_rate": 0,
        "channels": 0,
        "duration_sec": 0.0,
    }
    if byte_len == 0:
        return False, b"", meta, "GEMINI_EMPTY_AUDIO", "empty_audio", "Payload de audio vacío (0 bytes)."

    has_riff = byte_len >= 12 and raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WAVE"
    meta["has_riff_wave"] = has_riff

    if has_riff:
        # Verify RIFF header & WAV frames strictly; never double-add RIFF header!
        if byte_len < 44:
            return False, b"", meta, "GEMINI_TRUNCATED_AUDIO", "truncated_audio", f"WAV truncado ({byte_len} bytes < 44)."
        try:
            riff_declared = struct.unpack("<I", raw_bytes[4:8])[0]
        except struct.error:
            riff_declared = 0
        # Allow minor trailer slack, reject severely truncated RIFF payloads
        if riff_declared > 0 and riff_declared != 0xFFFFFFFF and (byte_len + 16) < (riff_declared + 8):
            return (
                False, b"", meta, "GEMINI_TRUNCATED_AUDIO", "truncated_audio",
                f"WAV truncado: recibidos {byte_len} bytes vs RIFF esperado {riff_declared + 8} bytes.",
            )
        try:
            with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
                ch = wf.getnchannels()
                sw = wf.getsampwidth()
                sr = wf.getframerate()
                nframes = wf.getnframes()
                frames = wf.readframes(nframes)
        except (wave.Error, EOFError, ValueError) as exc:
            return False, b"", meta, "GEMINI_TRUNCATED_AUDIO", "truncated_audio", f"Encabezado/frames WAV corruptos: {exc}"
        if sr < 8000 or ch not in (1, 2) or sw not in (1, 2, 3, 4) or nframes <= 0:
            return (
                False, b"", meta, "GEMINI_INVALID_AUDIO", "invalid_audio",
                f"Parámetros WAV inválidos (sr={sr}, ch={ch}, sw={sw}, frames={nframes}).",
            )
        expected_pcm = nframes * ch * sw
        if len(frames) < int(expected_pcm * 0.9):
            return (
                False, b"", meta, "GEMINI_TRUNCATED_AUDIO", "truncated_audio",
                f"Frames PCM incompletos en WAV ({len(frames)}/{expected_pcm} bytes).",
            )
        dur = round(len(frames) / float(sr * ch * sw), 3)
        meta.update(sample_rate=sr, channels=ch, duration_sec=dur)
        if byte_len <= 512 or dur < 0.15:
            return (
                False, b"", meta, "GEMINI_TRUNCATED_AUDIO", "truncated_audio",
                f"Audio WAV demasiado corto ({dur:.3f}s, {byte_len} bytes).",
            )
        return True, bytes(raw_bytes), meta, "", "", ""

    # Non-WAV payload: reject text/HTML/JSON masquerading as binary audio
    if mime_l.startswith("text/") or "json" in mime_l or "html" in mime_l:
        return (
            False, b"", meta, "GEMINI_TEXT_INSTEAD_OF_AUDIO", "text_instead_of_audio",
            f"Mime-type no es audio ({mime_type}).",
        )
    head_trim = bytes(raw_bytes[:64]).lstrip()
    if head_trim.startswith((b"{", b"[", b"<html", b"<!DOCTYPE", b"Error:", b"error:")):
        return (
            False, b"", meta, "GEMINI_TEXT_INSTEAD_OF_AUDIO", "text_instead_of_audio",
            "Payload contiene texto/JSON/HTML en lugar de PCM/WAV.",
        )

    # Raw PCM (audio/l16, audio/pcm, or unlabeled headerless PCM16)
    m_sr = re.search(r"rate=(\d+)", mime_l)
    m_ch = re.search(r"channels=(\d+)", mime_l)
    sr = int(m_sr.group(1)) if m_sr else 24000
    ch = int(m_ch.group(1)) if m_ch else 1
    if sr < 8000 or sr > 96000:
        sr = 24000
    if ch not in (1, 2):
        ch = 1
    pcm = bytes(raw_bytes)
    frame_align = ch * 2
    if len(pcm) % frame_align != 0:
        pcm = pcm[: len(pcm) - (len(pcm) % frame_align)]
    dur = round(len(pcm) / float(sr * frame_align), 3) if pcm else 0.0
    meta.update(sample_rate=sr, channels=ch, duration_sec=dur)
    if len(pcm) <= 468 or dur < 0.15:
        return (
            False, b"", meta, "GEMINI_TRUNCATED_AUDIO", "truncated_audio",
            f"PCM demasiado corto/truncado ({dur:.3f}s, {len(pcm)} bytes, sr={sr}, ch={ch}).",
        )
    wav_bytes = _pcm_to_wav_bytes(pcm, sample_rate=sr, channels=ch, sampwidth=2)
    return True, wav_bytes, meta, "", "", ""


MAX_INTERACTIONS_SPEAKERS = 2


def compose_speech_style(base_style="", local_style="", delivery=""):
    """Combine common vocal base, optional local style, and per-turn delivery without duplicating the base."""
    base = str(base_style or "").strip()
    local = str(local_style or "").strip()
    deliv = str(delivery or "").strip()
    pieces = []
    if base and not (local and local.startswith(base)):
        pieces.append(base)
    if local and local not in pieces:
        pieces.append(local)
    if deliv and deliv not in pieces:
        pieces.append(deliv)
    return " ".join(pieces).strip()


def normalize_multipart_request(parts, *, voice="", style=None, cast=None):
    """Validate and normalize multipart Gemini Interactions TTS turns and speaker cast (1 or 2 speakers)."""
    if not isinstance(parts, (list, tuple)) or not parts:
        raise ValueError("parts debe ser una lista no vacía de fragmentos para síntesis multiparte.")

    cast_by_speaker = {}
    cast_order = []
    if cast is not None:
        if not isinstance(cast, (list, tuple)) or not 1 <= len(cast) <= MAX_INTERACTIONS_SPEAKERS:
            raise ValueError(f"cast debe definir entre 1 y {MAX_INTERACTIONS_SPEAKERS} hablantes.")
        for entry in cast:
            if not isinstance(entry, dict):
                raise ValueError("Cada entrada de cast debe ser un objeto con speaker y voice.")
            sp = str(entry.get("speaker") or "").strip()
            vc = str(entry.get("voice") or "").strip()
            if not sp or not vc:
                raise ValueError("Cada entrada de cast requiere speaker y voice no vacíos.")
            if sp in cast_by_speaker:
                raise ValueError(f"Hablante duplicado en cast: {sp!r}.")
            cast_by_speaker[sp] = {
                "speaker": sp,
                "voice": vc,
                "style": str(entry.get("style") or entry.get("style_prompt") or "").strip(),
            }
            cast_order.append(sp)

    default_voice = str(voice or "").strip()
    if not default_voice and cast_order:
        default_voice = cast_by_speaker[cast_order[0]]["voice"]

    norm_parts = []
    used_speakers = {}
    used_order = []
    for idx, raw_part in enumerate(parts):
        if not isinstance(raw_part, dict):
            raise ValueError(f"Parte #{idx + 1} inválida: se esperaba un objeto.")
        p_text = str(raw_part.get("text") or "").strip()
        if not p_text:
            raise ValueError(f"Parte #{idx + 1} tiene text vacío.")

        p_speaker = str(raw_part.get("speaker") or "").strip()
        p_voice = str(raw_part.get("voice") or "").strip()

        if cast_by_speaker:
            if not p_speaker:
                if len(cast_order) == 1:
                    p_speaker = cast_order[0]
                elif p_voice:
                    matches = [sp for sp, info in cast_by_speaker.items() if info["voice"] == p_voice]
                    if len(matches) == 1:
                        p_speaker = matches[0]
            if p_speaker not in cast_by_speaker:
                raise ValueError(f"Parte #{idx + 1} refiere a un speaker ausente en cast: {p_speaker!r}.")
            cast_entry = cast_by_speaker[p_speaker]
            if p_voice and p_voice != cast_entry["voice"]:
                raise ValueError(
                    f"Parte #{idx + 1} contradice la voz del cast para {p_speaker!r}: {p_voice!r} vs {cast_entry['voice']!r}."
                )
            p_voice = cast_entry["voice"]
            speaker_base = cast_entry["style"]
        else:
            p_voice = p_voice or default_voice or MASTER_VOICE
            p_speaker = p_speaker or p_voice
            speaker_base = ""

        if p_speaker in used_speakers and used_speakers[p_speaker]["voice"] != p_voice:
            raise ValueError(
                f"El hablante {p_speaker!r} usa voces distintas en la misma solicitud: "
                f"{used_speakers[p_speaker]['voice']!r} vs {p_voice!r}."
            )
        if p_speaker not in used_speakers:
            used_speakers[p_speaker] = {"speaker": p_speaker, "voice": p_voice}
            used_order.append(p_speaker)

        base_style = speaker_base or (style_for_voice(p_voice) if style is None else str(style or "").strip())
        local_style = str(raw_part.get("style") or raw_part.get("style_prompt") or "").strip()
        p_delivery = str(raw_part.get("delivery") or "").strip()
        full_style = compose_speech_style(base_style, local_style, p_delivery)

        norm_parts.append({
            "text": p_text,
            "style": full_style,
            "speaker": p_speaker,
            "voice": p_voice,
        })

    if not 1 <= len(used_order) <= MAX_INTERACTIONS_SPEAKERS:
        raise ValueError(
            f"Gemini 3.8 TTS admite hasta {MAX_INTERACTIONS_SPEAKERS} hablantes por solicitud (recibidos: {len(used_order)})."
        )

    eff_cast = [used_speakers[sp] for sp in used_order]
    primary_voice = eff_cast[0]["voice"]
    return norm_parts, eff_cast, primary_voice


def build_interactions_payload(model, *, text="", voice="", delivery="", style=None, parts=None, cast=None):
    """Build a valid Gemini v1beta/interactions TTS payload for single-part or multipart synthesis."""
    if parts is not None:
        norm_parts, eff_cast, primary_voice = normalize_multipart_request(
            parts, voice=voice, style=style, cast=cast,
        )
        multi_speaker = len(eff_cast) == 2
        content = []
        for item in norm_parts:
            ann = {"type": "speech_metadata"}
            if item["style"]:
                ann["style"] = item["style"]
            if multi_speaker:
                ann["speaker"] = item["speaker"]
            part_obj = {"type": "text", "text": item["text"]}
            if len(ann) > 1:
                part_obj["annotations"] = [ann]
            content.append(part_obj)
        speech_config = (
            {"speakers": [{"speaker": s["speaker"], "voice": s["voice"]} for s in eff_cast]}
            if multi_speaker else [{"voice": primary_voice}]
        )
        payload = {
            "model": model,
            "store": False,
            "input": [{"type": "user_input", "content": content}],
            "response_format": {"type": "audio"},
            "generation_config": {"speech_config": speech_config},
        }
        summary = {
            "parts_count": len(norm_parts),
            "multipart": len(norm_parts) > 1,
            "cast": eff_cast,
            "voice": primary_voice,
            "text_chars": sum(len(item["text"]) for item in norm_parts),
            "multi_speaker": multi_speaker,
            "norm_parts": norm_parts,
        }
        return payload, summary

    eff_voice = str(voice or MASTER_VOICE).strip()
    eff_style = style_for_voice(eff_voice) if style is None else str(style or "").strip()
    full_style = compose_speech_style(eff_style, "", delivery)
    payload = {
        "model": model,
        "store": False,
        "input": [{"type": "user_input", "content": [
            {"type": "text", "text": text, "annotations": [{"type": "speech_metadata", "style": full_style}]},
        ]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": eff_voice}]},
    }
    summary = {
        "parts_count": 1,
        "multipart": False,
        "cast": [{"speaker": eff_voice, "voice": eff_voice}],
        "voice": eff_voice,
        "text_chars": len(str(text or "")),
        "multi_speaker": False,
        "norm_parts": [{"text": str(text or ""), "style": full_style, "speaker": eff_voice, "voice": eff_voice}],
    }
    return payload, summary


def _generate_model(text, voice, api_key, model, delivery, style, *, block_id="", single_turn=False, parts=None, cast=None):
    now = datetime.now(timezone.utc)
    use_generate_content = model in GENERATE_CONTENT_MODELS
    api_endpoint = f"v1beta/models/{model}:generateContent" if use_generate_content else "v1beta/interactions"
    parts_count = len(parts) if parts else 1
    is_multipart = bool(parts and len(parts) > 1)
    speakers_count = 1
    text_chars = len(str(text or ""))
    eff_voice = str(voice or MASTER_VOICE)

    if use_generate_content:
        # Send clean verbatim transcript to :generateContent TTS models (3.1/2.5):
        # prepending markdown headers causes 3.1/2.5 TTS to return empty/text responses or read instructions aloud.
        if parts is not None:
            norm_parts, eff_cast, primary_voice = normalize_multipart_request(parts, voice=voice, style=style, cast=cast)
            speakers_count = len(eff_cast)
            if speakers_count > 1:
                raise VoicePause(
                    "GEMINI_CONTRACT_OR_CONFIG_ERROR",
                    error_kind="contract_mismatch",
                    model=model,
                    detail="Modelo :generateContent no soporta diálogo multiparte con speech_metadata.",
                )
            joined_text = "\n\n".join(item["text"] for item in norm_parts)
            eff_voice = primary_voice if primary_voice in STUDIO_VOICES else MASTER_VOICE
            text_chars = len(joined_text)
        else:
            joined_text = text
            eff_voice = voice if voice in STUDIO_VOICES else MASTER_VOICE
        url = f"{API}/models/{model}:generateContent"
        payload = {
            "contents": [{"parts": [{"text": joined_text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": eff_voice}}},
            },
        }
    else:
        url = f"{API}/interactions"
        payload, summary = build_interactions_payload(
            model, text=text, voice=voice, delivery=delivery, style=style, parts=parts, cast=cast,
        )
        parts_count = summary["parts_count"]
        is_multipart = summary["multipart"]
        speakers_count = len(summary["cast"])
        eff_voice = summary["voice"]
        text_chars = summary["text_chars"]

    diag = {
        "at": now.isoformat(),
        "model": model,
        "api_endpoint": api_endpoint,
        "block_id": str(block_id or ""),
        "voice": str(eff_voice or ""),
        "text_chars": text_chars,
        "parts_count": parts_count,
        "multipart": is_multipart,
        "speakers_count": speakers_count,
        "http_status": 0,
        "response_id": "",
        "finish_reason": "",
        "block_reason": "",
        "mime_type": "",
        "byte_length": 0,
        "has_riff_wave": False,
        "sample_rate": 0,
        "channels": 0,
        "duration_sec": 0.0,
        "classification": "",
        "rejection_reason": "",
    }

    read_timeout = 160 if (is_multipart or text_chars > 1200) else 110
    _tok = _ACTIVE_TTS_CALL_CTX.set((model, bool(single_turn)))
    try:
        response = retry_free_request(url, api_key, payload, timeout=(10, read_timeout))
    except requests.ConnectTimeout:
        diag.update(classification="network_timeout", rejection_reason="ConnectTimeout hacia Gemini TTS")
        _log_tts_diagnostic(diag)
        raise VoicePause(
            "GEMINI_CONNECTION_INTERRUPTED",
            now + timedelta(minutes=2),
            error_kind="network_timeout",
            model=model,
            detail=diag["rejection_reason"],
        ) from None
    except requests.RequestException as exc:
        diag.update(classification="network_error", rejection_reason=f"RequestException: {type(exc).__name__}")
        _log_tts_diagnostic(diag)
        raise VoicePause(
            "GEMINI_RESULT_UNCERTAIN",
            now + timedelta(seconds=90),
            error_kind="network_error",
            model=model,
            detail=diag["rejection_reason"],
        ) from None
    finally:
        _ACTIVE_TTS_CALL_CTX.reset(_tok)

    diag["http_status"] = int(getattr(response, "status_code", 0) or 0)
    if response.status_code == 429:
        retry_at, err_kind, _ = _classify_quota_response(response, now)
        diag.update(classification=err_kind, rejection_reason=f"HTTP 429 ({err_kind})")
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_FREE_QUOTA", retry_at, error_kind=err_kind, model=model, detail=f"HTTP 429 ({err_kind})")
    if response.status_code == 404:
        detail = f"HTTP {response.status_code}"
        diag.update(classification="model_not_found", rejection_reason=detail)
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_MODEL_UNAVAILABLE", now + timedelta(minutes=30), error_kind="model_not_found", model=model, detail=detail)
    if response.status_code in (401, 403):
        kind = "authentication" if response.status_code == 401 else "permission"
        detail = f"HTTP {response.status_code}"
        diag.update(classification=kind, rejection_reason=detail)
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_MODEL_OR_PERMISSION_UNAVAILABLE", error_kind=kind, model=model, detail=detail)
    if response.status_code == 402:
        diag.update(classification="billing", rejection_reason="HTTP 402")
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_BILLING_NOT_PROVEN_OFF", error_kind="billing", model=model)
    if response.status_code == 503:
        retry_at = _quota_retry(response, now) if response.headers.get("Retry-After") else now + timedelta(minutes=5)
        detail = f"HTTP {response.status_code}"
        diag.update(classification="service_unavailable", rejection_reason=detail)
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_TEMPORARILY_UNAVAILABLE", retry_at, error_kind="service_unavailable", model=model, detail=detail)
    if response.status_code >= 500:
        detail = f"HTTP {response.status_code}"
        diag.update(classification="server_error", rejection_reason=detail)
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_TEMPORARILY_UNAVAILABLE", now + timedelta(minutes=2), error_kind="server_error", model=model, detail=detail)
    if response.status_code == 400:
        detail = f"HTTP {response.status_code}"
        diag.update(classification="contract_mismatch", rejection_reason=detail)
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_CONTRACT_OR_CONFIG_ERROR", error_kind="contract_mismatch", model=model, detail=detail)
    if not 200 <= response.status_code < 300:
        detail = f"HTTP {response.status_code}"
        diag.update(classification="invalid_request", rejection_reason=detail)
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_REQUEST_REJECTED", error_kind="invalid_request", model=model, detail=detail)

    try:
        body = response.json()
        if not isinstance(body, dict):
            raise ValueError("JSON root no es objeto")
    except (ValueError, TypeError) as exc:
        diag.update(classification="invalid_audio", rejection_reason=f"HTTP 200 sin JSON válido: {exc}")
        _log_tts_diagnostic(diag)
        raise VoicePause(
            "GEMINI_INVALID_AUDIO",
            now + timedelta(seconds=90),
            error_kind="invalid_audio",
            model=model,
            detail=diag["rejection_reason"],
        ) from None

    diag["response_id"] = str(body.get("responseId") or body.get("id") or "")
    prompt_fb = body.get("promptFeedback") if isinstance(body.get("promptFeedback"), dict) else {}
    block_reason = str(prompt_fb.get("blockReason") or body.get("blockReason") or "").strip().upper()
    diag["block_reason"] = block_reason
    if block_reason and block_reason != "BLOCK_REASON_UNSPECIFIED":
        diag.update(classification="safety_blocked", rejection_reason=f"promptFeedback.blockReason={block_reason}")
        _log_tts_diagnostic(diag)
        raise VoicePause("GEMINI_SAFETY_BLOCKED", None, error_kind="safety_blocked", model=model, detail=diag["rejection_reason"])

    b64_data = ""
    mime = ""
    text_snippets = []
    finish_reason = ""

    if use_generate_content:
        cands = body.get("candidates") or []
        cand0 = cands[0] if cands and isinstance(cands[0], dict) else {}
        finish_reason = str(cand0.get("finishReason") or "").strip().upper()
        diag["finish_reason"] = finish_reason
        if finish_reason in SAFETY_FINISH_REASONS:
            diag.update(classification="safety_blocked", rejection_reason=f"finishReason={finish_reason}")
            _log_tts_diagnostic(diag)
            raise VoicePause("GEMINI_SAFETY_BLOCKED", None, error_kind="safety_blocked", model=model, detail=diag["rejection_reason"])
        parts = ((cand0.get("content") or {}).get("parts") or []) if isinstance(cand0.get("content"), dict) else []
        for p in parts:
            if not isinstance(p, dict):
                continue
            inl = p.get("inlineData") or p.get("inline_data")
            if isinstance(inl, dict) and inl.get("data"):
                b64_data = str(inl.get("data") or "")
                mime = str(inl.get("mimeType") or inl.get("mime_type") or "")
                break
            if isinstance(p.get("text"), str) and p["text"].strip():
                text_snippets.append(p["text"].strip()[:120])
    else:
        finish_reason = str(body.get("status") or body.get("finishReason") or "").strip().upper()
        diag["finish_reason"] = finish_reason
        if finish_reason in SAFETY_FINISH_REASONS:
            diag.update(classification="safety_blocked", rejection_reason=f"status={finish_reason}")
            _log_tts_diagnostic(diag)
            raise VoicePause("GEMINI_SAFETY_BLOCKED", None, error_kind="safety_blocked", model=model, detail=diag["rejection_reason"])
        # Interactions API: support BOTH steps[].content[] AND outputs[] schemas!
        items_all = []
        output_audio = body.get("output_audio")
        if isinstance(output_audio, dict):
            items_all.append({"type": "audio", **output_audio})
        for step in (body.get("steps") or []):
            if isinstance(step, dict) and step.get("type") in ("model_output", "output", None):
                items_all.extend(item for item in (step.get("content") or []) if isinstance(item, dict))
        for out_item in (body.get("outputs") or []):
            if isinstance(out_item, dict):
                items_all.append(out_item)
                if isinstance(out_item.get("content"), list):
                    items_all.extend(sub for sub in out_item["content"] if isinstance(sub, dict))
        audio_items = [
            it for it in items_all
            if (it.get("type") == "audio" or str(it.get("mime_type") or it.get("mimeType") or "").lower().startswith("audio/"))
            and it.get("data")
        ]
        if audio_items:
            last_a = audio_items[-1]
            b64_data = str(last_a.get("data") or "")
            mime = str(last_a.get("mime_type") or last_a.get("mimeType") or "")
        else:
            for it in items_all:
                if it.get("type") == "text" and isinstance(it.get("text"), str) and it["text"].strip():
                    text_snippets.append(it["text"].strip()[:120])

    if not b64_data:
        if text_snippets:
            reason = f"HTTP 200 devolvió texto sin audio (finish={finish_reason or 'n/a'})."
            diag.update(classification="text_instead_of_audio", rejection_reason=reason)
            _log_tts_diagnostic(diag)
            raise VoicePause(
                "GEMINI_TEXT_INSTEAD_OF_AUDIO",
                now + timedelta(seconds=90),
                error_kind="text_instead_of_audio",
                model=model,
                detail=reason,
            )
        reason = f"HTTP 200 sin partes de audio (finish={finish_reason or 'n/a'}, responseId={diag['response_id'] or 'n/a'})."
        diag.update(classification="empty_audio", rejection_reason=reason)
        _log_tts_diagnostic(diag)
        raise VoicePause(
            "GEMINI_EMPTY_AUDIO",
            now + timedelta(seconds=90),
            error_kind="empty_audio",
            model=model,
            detail=reason,
        )

    try:
        raw_bytes = base64.b64decode(re.sub(r"\s+", "", b64_data), validate=True)
    except (ValueError, TypeError) as exc:
        reason = f"Base64 inválido en payload de audio: {exc}"
        diag.update(mime_type=mime, classification="invalid_base64", rejection_reason=reason)
        _log_tts_diagnostic(diag)
        raise VoicePause(
            "GEMINI_INVALID_BASE64",
            now + timedelta(seconds=90),
            error_kind="invalid_base64",
            model=model,
            detail=reason,
        ) from None

    ok, wav_bytes, meta, err_code, err_kind, rej_reason = _inspect_and_normalize_audio(raw_bytes, mime)
    diag.update(meta)
    if not ok:
        diag.update(classification=err_kind, rejection_reason=rej_reason)
        _log_tts_diagnostic(diag)
        raise VoicePause(
            err_code,
            now + timedelta(seconds=90),
            error_kind=err_kind,
            model=model,
            detail=rej_reason,
        )

    diag.update(classification="valid_wav" if meta["has_riff_wave"] else "valid_pcm_wrapped", rejection_reason="")
    _log_tts_diagnostic(diag)
    return wav_bytes, now, meta


def generate(text, voice, api_key, *, delivery="", models=(MODEL,), style=None, block_id="", parts=None, cast=None):
    if not models or any(model not in MODELS for model in models):
        raise ValueError("Modelo Gemini TTS fuera de la ruta gratuita.")
    norm_parts = None
    eff_cast = None
    eff_voice = voice
    if parts is not None:
        norm_parts, eff_cast, eff_voice = normalize_multipart_request(parts, voice=voice, style=style, cast=cast)
    project = verify_key(api_key)
    eff_style = style_for_voice(eff_voice) if style is None else style
    failures = []
    now_utc = datetime.now(timezone.utc)
    fallback_eligible = frozenset((
        "GEMINI_FREE_QUOTA",
        "GEMINI_TEMPORARILY_UNAVAILABLE",
        "GEMINI_MODEL_UNAVAILABLE",
        "GEMINI_CONTRACT_OR_CONFIG_ERROR",
        "GEMINI_TEXT_INSTEAD_OF_AUDIO",
        "GEMINI_EMPTY_AUDIO",
        "GEMINI_TRUNCATED_AUDIO",
        "GEMINI_INVALID_BASE64",
        "GEMINI_INVALID_AUDIO",
    ))

    def _build_meta(model, now, audio_meta):
        meta_out = {
            "provider": "Google Gemini API",
            "plan": "unpaid_standard",
            "project_id": project,
            "model": model,
            "voice": eff_voice,
            "multipart": bool(norm_parts and len(norm_parts) > 1),
            "parts_count": len(norm_parts) if norm_parts is not None else 1,
            "terms": TERMS,
            "generated_at": now.isoformat(),
            "audio_meta": audio_meta,
            "model_fallbacks": [
                {"model": failed, "reason": str(exc), "error_kind": exc.error_kind, "detail": exc.detail[:160]}
                for failed, exc in failures
            ],
        }
        if eff_cast is not None:
            meta_out["cast"] = eff_cast
        return meta_out

    import f13_retry_policy
    active_budget = f13_retry_policy.get_active_budget()
    multi_model_budgeted = bool(active_budget is not None and len(models) > 1)
    if multi_model_budgeted:
        # Rotate across models inside the single central 1+5 budget so total physical calls NEVER multiply by len(models)!
        non_retry_models: set[str] = set()
        rr = 0
        while active_budget.can_continue_inline and len(non_retry_models) < len(models):
            model = models[rr % len(models)]
            rr += 1
            if model in non_retry_models:
                continue
            r_dt = model_quota_retry_at(project, model, now=now_utc)
            if r_dt is not None:
                failures.append((model, VoicePause("GEMINI_FREE_QUOTA", r_dt, error_kind="quota_daily", model=model)))
                non_retry_models.add(model)
                continue
            try:
                gen_res = _generate_model(
                    text, eff_voice, api_key, model, delivery, eff_style,
                    block_id=block_id, single_turn=True, parts=norm_parts, cast=eff_cast,
                )
                if len(gen_res) == 3:
                    raw, now, audio_meta = gen_res
                else:
                    raw, now = gen_res
                    audio_meta = {}
            except VoicePause as exc:
                if str(exc) == "GEMINI_FREE_QUOTA" and exc.retry_at is not None:
                    record_model_quota_block(project, model, exc.retry_at, error_kind=exc.error_kind or "quota_daily", detail=exc.detail)
                    non_retry_models.add(model)
                if str(exc) in NON_RETRYABLE_AUDIO_ERRORS or str(exc) not in fallback_eligible:
                    raise
                failures.append((model, exc))
                continue
            return raw, _build_meta(model, now, audio_meta)
        non_skipped = [(m, exc) for m, exc in failures if exc.detail or str(exc) != "GEMINI_FREE_QUOTA"]
        pool = non_skipped if non_skipped else failures
        if pool:
            raise min((exc for _, exc in pool), key=lambda exc: exc.retry_at or datetime.max.replace(tzinfo=timezone.utc))
        raise VoicePause(
            "GEMINI_TEMPORARILY_UNAVAILABLE",
            datetime.now(timezone.utc) + timedelta(minutes=2),
            error_kind="retries_exhausted",
            model=models[0],
            detail="Presupuesto central F13 agotado para Gemini TTS.",
        )

    for model in models:
        r_dt = model_quota_retry_at(project, model, now=now_utc)
        if r_dt is not None:
            failures.append((model, VoicePause("GEMINI_FREE_QUOTA", r_dt, error_kind="quota_daily", model=model)))
            continue
        try:
            gen_res = _generate_model(
                text, eff_voice, api_key, model, delivery, eff_style,
                block_id=block_id, parts=norm_parts, cast=eff_cast,
            )
            if len(gen_res) == 3:
                raw, now, audio_meta = gen_res
            else:
                raw, now = gen_res
                audio_meta = {}
        except VoicePause as exc:
            if str(exc) == "GEMINI_FREE_QUOTA" and exc.retry_at is not None:
                record_model_quota_block(project, model, exc.retry_at, error_kind=exc.error_kind or "quota_daily", detail=exc.detail)
            if str(exc) in NON_RETRYABLE_AUDIO_ERRORS or str(exc) not in fallback_eligible:
                raise
            failures.append((model, exc))
            continue
        return raw, _build_meta(model, now, audio_meta)
    # Prefer returning an immediately-attempted non-quota error detail if all quota models were skipped,
    # otherwise the earliest retryable pause.
    non_skipped = [(m, exc) for m, exc in failures if exc.detail or str(exc) != "GEMINI_FREE_QUOTA"]
    pool = non_skipped if non_skipped else failures
    raise min((exc for _, exc in pool), key=lambda exc: exc.retry_at or datetime.max.replace(tzinfo=timezone.utc))


def generate_multipart(parts, api_key, *, voice="", cast=None, models=(MODEL,), style=None, block_id=""):
    """Synthesize multiple emotionally directed turns in a single Gemini 3.8 Interactions TTS request."""
    return generate("", voice, api_key, models=models, style=style, block_id=block_id, parts=parts, cast=cast)
