"""Centralized F13 Technical Retry Policy & Single-Flight Resource Guard.

Applies uniformly to transient technical failures (Flow, image downloads, Gemini TTS,
OpenCode, Model Router, structured generation, temporary render errors, recoverable
external services) without ever overlapping attempts on the same resource or conflating
technical retries with creative QA auto-corrections.

Policy:
- Initial attempt + 5 automatic retries with intervals: 10s, 15s, 20s, 25s, 30s.
- Always respects Retry-After, daily quotas, provider limits, and cooldowns when longer.
- Never auto-retries permanent errors, CAPTCHA, safety blocks, or required human auth.
- Persists retry counts, states, and timestamps atomically so Dashboard restarts resume cleanly.
"""

from __future__ import annotations

import contextlib
import contextvars
import hashlib
import json
import os
import threading
import time
from datetime import datetime
from typing import Any, Callable

from media_tools import atomic_write_json

D = os.path.dirname(os.path.abspath(__file__))
_DEFAULT_RETRY_STATE_PATH = os.path.join(D, "work", "f13_technical_retry_state.json")
RETRY_STATE_PATH = _DEFAULT_RETRY_STATE_PATH


def _resolve_retry_state_path(state_path: str | None = None) -> str:
    """Resolve retry state path honoring explicit arg, monkeypatched RETRY_STATE_PATH, or F13_RETRY_STATE_PATH env."""
    if state_path:
        return os.path.abspath(state_path)
    if RETRY_STATE_PATH != _DEFAULT_RETRY_STATE_PATH:
        return os.path.abspath(RETRY_STATE_PATH)
    env_path = os.environ.get("F13_RETRY_STATE_PATH", "").strip()
    if env_path:
        return os.path.abspath(env_path)
    return os.path.abspath(RETRY_STATE_PATH)

TECHNICAL_RETRY_INTERVALS_SEC: tuple[int, ...] = (10, 15, 20, 25, 30)
TECHNICAL_RETRY_SCHEDULE_SEC: tuple[int, ...] = (0, 10, 15, 20, 25, 30)
MAX_TECHNICAL_RETRIES: int = len(TECHNICAL_RETRY_INTERVALS_SEC)
MAX_TECHNICAL_ATTEMPTS: int = 1 + MAX_TECHNICAL_RETRIES

VALID_OPERATION_KINDS: tuple[str, ...] = (
    "generation",
    "download",
    "status_poll",
    "reconciliation",
    "creative_repair",
)
_INLINE_RETRY_WAIT_CAP_SEC: float = 35.0
_MAX_ATTEMPT_HISTORY: int = 24
_ACTIVE_BUDGET: contextvars.ContextVar["OperationBudget | None"] = contextvars.ContextVar(
    "f13_active_operation_budget", default=None
)

NON_RETRYABLE_CODES: frozenset[str] = frozenset((
    "FLOW_CAPTCHA_OR_AUTH_BLOCKED",
    "FLOW_IDENTITY_PROTOCOL_MISSING",
    "GEMINI_SAFETY_BLOCKED",
    "GEMINI_MODEL_OR_PERMISSION_UNAVAILABLE",
    "GEMINI_BILLING_NOT_PROVEN_OFF",
    "GEMINI_KEY_MISSING",
    "FREE_TIER_ACTIVATION_REQUIRED",
    "CLOUD_READ_PERMISSION_REQUIRED",
    "GEMINI_PROJECT_IDENTITY_UNVERIFIED",
    "GEMINI_PROJECT_MISMATCH",
    "VOICE_CONTINUITY_VIOLATION",
    "HISTORICAL_VOICE_PROTECTED",
    "F13_MONETIZATION_M1",
    "F13_MONETIZATION_M2",
    "F13_MONETIZATION_M3",
    "ZERO_BUDGET_VOICE_PROVIDER_BLOCKED",
))

NON_RETRYABLE_KINDS: frozenset[str] = frozenset((
    "safety_blocked",
    "auth_or_permission",
    "auth_or_billing",
    "invalid_api_key",
    "permission_denied",
    "captcha",
    "human_auth_required",
))

_STATE_LOCK = threading.RLock()
_FLIGHT_LOCK = threading.Lock()
_IN_FLIGHT_RESOURCES: dict[str, dict[str, Any]] = {}


def is_non_retryable(code: str = "", error_kind: str = "", message: str = "") -> bool:
    """Return True if an error is permanent, CAPTCHA, safety-blocked, or requires human auth."""
    c_up = str(code or "").strip().upper()
    k_lo = str(error_kind or "").strip().lower()
    m_lo = str(message or "").strip().lower()
    if c_up in NON_RETRYABLE_CODES or k_lo in NON_RETRYABLE_KINDS:
        return True
    if any(
        tok in m_lo
        for tok in (
            "captcha",
            "recaptcha",
            "verify you are human",
            "turnstile",
            "safety_blocked",
            "prohibited_content",
            "billing_not_proven_off",
            "requiere intervención humana",
            "permission_denied",
            "invalid api key",
            "api key not valid",
        )
    ):
        return True
    return False


def retry_interval_for_attempt(retry_number: int) -> int:
    """Return the configured wait interval (10, 15, 20, 25, 30s) for 1-based retry_number."""
    idx = max(0, min(len(TECHNICAL_RETRY_INTERVALS_SEC) - 1, int(retry_number) - 1))
    return int(TECHNICAL_RETRY_INTERVALS_SEC[idx])


def compute_next_retry_ts(
    retry_number: int,
    *,
    retry_after_sec: float = 0.0,
    cooldown_until_ts: float = 0.0,
    now_ts: float | None = None,
) -> float:
    """Compute next valid retry timestamp respecting base schedule, Retry-After, and cooldowns."""
    now = float(now_ts if now_ts is not None else time.time())
    base_wait = float(retry_interval_for_attempt(retry_number))
    eff_wait = max(base_wait, float(retry_after_sec or 0.0))
    target = now + eff_wait
    if cooldown_until_ts and float(cooldown_until_ts) > target:
        target = float(cooldown_until_ts)
    return round(target, 3)


def format_retry_iso(ts: float) -> str:
    if not ts or ts <= 0:
        return ""
    return datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M:%S")


def try_acquire_resource(resource_key: str, *, owner: str = "") -> bool:
    """Single-flight guard: acquire exclusive recovery slot for resource_key."""
    key = str(resource_key or "").strip()
    if not key:
        return True
    with _FLIGHT_LOCK:
        if key in _IN_FLIGHT_RESOURCES:
            return False
        _IN_FLIGHT_RESOURCES[key] = {
            "owner": str(owner or f"pid:{os.getpid()}"),
            "started_at": time.time(),
            "pid": os.getpid(),
        }
        return True


def release_resource(resource_key: str) -> None:
    key = str(resource_key or "").strip()
    if not key:
        return
    with _FLIGHT_LOCK:
        _IN_FLIGHT_RESOURCES.pop(key, None)


def is_resource_in_flight(resource_key: str) -> bool:
    key = str(resource_key or "").strip()
    with _FLIGHT_LOCK:
        return key in _IN_FLIGHT_RESOURCES


@contextlib.contextmanager
def single_flight(resource_key: str, *, owner: str = ""):
    """Context manager guaranteeing at most one active recovery attempt per resource."""
    acquired = try_acquire_resource(resource_key, owner=owner)
    try:
        yield acquired
    finally:
        if acquired:
            release_resource(resource_key)


def load_retry_state(state_path: str | None = None) -> dict[str, Any]:
    path = _resolve_retry_state_path(state_path)
    with _STATE_LOCK:
        if not os.path.isfile(path):
            return {"schema_version": 1, "resources": {}}
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict) and isinstance(data.get("resources"), dict):
                return data
        except (OSError, ValueError):
            pass
        return {"schema_version": 1, "resources": {}}


def get_resource_retry_state(resource_key: str, *, state_path: str | None = None) -> dict[str, Any]:
    doc = load_retry_state(state_path)
    return dict((doc.get("resources") or {}).get(str(resource_key)) or {})


def record_retry_attempt(
    resource_key: str,
    *,
    stage: str = "",
    operation_kind: str = "generation",
    error_code: str = "",
    error_kind: str = "",
    reason: str = "",
    retry_after_sec: float = 0.0,
    cooldown_until_ts: float = 0.0,
    max_retries: int = MAX_TECHNICAL_RETRIES,
    now_ts: float | None = None,
    state_path: str | None = None,
) -> dict[str, Any]:
    """Persist a technical retry attempt and compute the next non-stale retry timestamp."""
    path = _resolve_retry_state_path(state_path)
    now = float(now_ts if now_ts is not None else time.time())
    key = str(resource_key or "").strip()
    op_kind = normalize_operation_kind(operation_kind)
    with _STATE_LOCK:
        doc = load_retry_state(path)
        resources = doc.setdefault("resources", {})
        prev = dict(resources.get(key) or {})
        retries_used = int(prev.get("retries_used") or 0) + 1
        err_class = classify_error(error_code, error_kind, reason)
        non_retry = err_class == "non_retryable"
        exhausted = non_retry or retries_used > int(max_retries)
        if exhausted:
            # If a future provider cooldown exists (e.g. daily quota), keep that valid window; else clear stale time
            next_ts = round(float(cooldown_until_ts), 3) if (not non_retry and float(cooldown_until_ts or 0.0) > now) else 0.0
            status = "non_retryable" if non_retry else ("cooldown_scheduled" if next_ts > now else "retries_exhausted")
        else:
            next_ts = compute_next_retry_ts(
                retries_used,
                retry_after_sec=retry_after_sec,
                cooldown_until_ts=cooldown_until_ts,
                now_ts=now,
            )
            status = "retry_scheduled"
        hist = list(prev.get("attempt_history") or [])
        hist.append({
            "attempt_no": retries_used,
            "ts": round(now, 3),
            "iso": format_retry_iso(now),
            "layer": str(stage or "f13_retry_policy"),
            "provider": str(stage or ""),
            "model": "",
            "outcome": "error",
            "error_code": str(error_code or ""),
            "error_kind": str(error_kind or ""),
            "error_classification": err_class,
            "delay_sec": round(max(0.0, next_ts - now), 3) if next_ts > now else 0.0,
            "reason": str(reason or "")[:240],
        })
        entry = {
            "resource_key": key,
            "operation_id": key,
            "operation_kind": op_kind,
            "stage": str(stage or prev.get("stage") or ""),
            "attempts_used": retries_used,
            "retries_used": retries_used,
            "max_retries": int(max_retries),
            "max_attempts": 1 + int(max_retries),
            "intervals_sec": list(TECHNICAL_RETRY_INTERVALS_SEC),
            "status": status,
            "recovery_state": status,
            "error_classification": err_class,
            "error_code": str(error_code or ""),
            "error_kind": str(error_kind or ""),
            "last_reason": str(reason or "")[:300],
            "next_retry_ts": next_ts,
            "next_retry_at": format_retry_iso(next_ts),
            "attempt_history": hist[-_MAX_ATTEMPT_HISTORY:],
            "updated_at": format_retry_iso(now),
        }
        resources[key] = entry
        os.makedirs(os.path.dirname(path), exist_ok=True)
        atomic_write_json(path, doc)
        return dict(entry)


def clear_retry_state(resource_key: str, *, state_path: str | None = None) -> None:
    path = _resolve_retry_state_path(state_path)
    key = str(resource_key or "").strip()
    with _STATE_LOCK:
        doc = load_retry_state(path)
        resources = doc.get("resources") or {}
        if key in resources:
            resources.pop(key, None)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            atomic_write_json(path, doc)


def normalize_operation_kind(operation_kind: str | None) -> str:
    k = str(operation_kind or "generation").strip().lower()
    return k if k in VALID_OPERATION_KINDS else "generation"


def make_operation_id(
    operation_kind: str,
    project_dir: str = "",
    scope: str = "",
    logical_key: str = "",
) -> str:
    """Create a stable deterministic logical operation identifier separating operation kinds."""
    kind = normalize_operation_kind(operation_kind)
    proj_norm = os.path.normcase(os.path.realpath(os.path.abspath(project_dir))) if project_dir else ""
    raw = f"{kind}|{proj_norm}|{str(scope or '').strip().lower()}|{str(logical_key or '').strip()}"
    digest = hashlib.sha256(raw.encode("utf-8", errors="ignore")).hexdigest()[:20]
    return f"f13:{kind}:{digest}"


def classify_error(
    code: str = "",
    error_kind: str = "",
    message: str = "",
    status_code: int | None = None,
) -> str:
    """Classify an error into 'non_retryable', 'quota_cooldown', or 'retryable'."""
    if is_non_retryable(code, error_kind, message):
        return "non_retryable"
    if status_code in (400, 401, 403, 404):
        if status_code == 404 and str(error_kind or "").lower() == "model_not_found":
            return "retryable"
        return "non_retryable"
    c_up = str(code or "").strip().upper()
    k_lo = str(error_kind or "").strip().lower()
    m_lo = str(message or "").strip().lower()
    if (
        status_code == 429
        or k_lo in ("quota_exhausted", "quota_daily", "rate_limit", "resource_exhausted")
        or "GEMINI_FREE_QUOTA" in c_up
        or "quota" in m_lo
        or "rate limit" in m_lo
        or "resource_exhausted" in m_lo
        or "429" in m_lo
    ):
        return "quota_cooldown"
    return "retryable"


class OperationBudget:
    """Shared persistent logical-operation retry budget across F13 supervisor, router, adapters, and bridge.

    Guarantees at most 1 initial attempt + 5 retries (6 total physical attempts) across ALL nested layers,
    with intervals 10/15/20/25/30s (respecting longer provider Retry-After / cooldowns), single-flight
    exclusion, persistent attempt history, and zero automatic counter resets on repeated failure.
    """

    def __init__(
        self,
        operation_id: str,
        *,
        operation_kind: str = "generation",
        stage: str = "",
        provider: str = "",
        owner_layer: str = "",
        max_retries: int = MAX_TECHNICAL_RETRIES,
        state_path: str | None = None,
        sleep_fn: Callable[[float], None] | None = None,
        acquired: bool = True,
    ) -> None:
        self.operation_id = str(operation_id).strip()
        self.operation_kind = normalize_operation_kind(operation_kind)
        self.stage = str(stage or "")
        self.provider = str(provider or "")
        self.owner_layer = str(owner_layer or "")
        self.max_retries = max(0, int(max_retries))
        self.max_attempts = 1 + self.max_retries
        self.state_path = _resolve_retry_state_path(state_path)
        self._sleep_fn = sleep_fn
        self.acquired = bool(acquired)
        self._pending_inline_delay_sec: float = 0.0

    def _sleep(self, sec: float) -> None:
        if sec <= 0:
            return
        if self._sleep_fn is not None:
            self._sleep_fn(sec)
        else:
            time.sleep(sec)

    def snapshot(self) -> dict[str, Any]:
        with _STATE_LOCK:
            doc = load_retry_state(self.state_path)
            rec = dict((doc.get("resources") or {}).get(self.operation_id) or {})
        if not rec:
            return {
                "resource_key": self.operation_id,
                "operation_id": self.operation_id,
                "operation_kind": self.operation_kind,
                "stage": self.stage,
                "provider": self.provider,
                "attempts_used": 0,
                "retries_used": 0,
                "max_retries": self.max_retries,
                "max_attempts": self.max_attempts,
                "intervals_sec": list(TECHNICAL_RETRY_INTERVALS_SEC),
                "status": "idle",
                "recovery_state": "idle",
                "error_classification": "",
                "error_code": "",
                "error_kind": "",
                "last_reason": "",
                "next_retry_ts": 0.0,
                "next_retry_at": "",
                "cooldown_until_ts": 0.0,
                "attempt_history": [],
                "updated_at": "",
            }
        rec.setdefault("operation_id", self.operation_id)
        rec.setdefault("operation_kind", self.operation_kind)
        rec.setdefault("max_retries", self.max_retries)
        rec.setdefault("max_attempts", self.max_attempts)
        rec.setdefault("attempts_used", int(rec.get("retries_used") or 0))
        rec.setdefault("recovery_state", str(rec.get("status") or "idle"))
        rec.setdefault("attempt_history", [])
        return rec

    def _persist_record(self, rec: dict[str, Any]) -> dict[str, Any]:
        with _STATE_LOCK:
            doc = load_retry_state(self.state_path)
            resources = doc.setdefault("resources", {})
            resources[self.operation_id] = rec
            os.makedirs(os.path.dirname(self.state_path), exist_ok=True)
            atomic_write_json(self.state_path, doc)
        return dict(rec)

    @property
    def attempts_used(self) -> int:
        return int(self.snapshot().get("attempts_used") or 0)

    @property
    def remaining_attempts(self) -> int:
        return max(0, self.max_attempts - self.attempts_used)

    @property
    def can_continue_inline(self) -> bool:
        if not self.acquired:
            return False
        snap = self.snapshot()
        rstate = str(snap.get("recovery_state") or snap.get("status") or "idle")
        if rstate in ("non_retryable", "retries_exhausted", "succeeded"):
            return False
        if int(snap.get("attempts_used") or 0) >= self.max_attempts:
            return False
        if rstate == "cooldown_scheduled":
            rem = float(snap.get("next_retry_ts") or 0.0) - time.time()
            if rem > _INLINE_RETRY_WAIT_CAP_SEC:
                return False
        return True

    def begin_attempt(
        self,
        layer: str,
        provider: str,
        *,
        model: str = "",
        now_ts: float | None = None,
        wait_if_needed: bool = True,
    ) -> dict[str, Any] | None:
        """Reserve 1 physical attempt from the central persistent budget. Returns None if exhausted/blocked."""
        if not self.acquired:
            return None
        now = float(now_ts if now_ts is not None else time.time())
        snap = self.snapshot()
        rstate = str(snap.get("recovery_state") or snap.get("status") or "idle")
        used = int(snap.get("attempts_used") or 0)
        if rstate in ("non_retryable", "retries_exhausted", "succeeded") or used >= self.max_attempts:
            return None

        # Enforce wait interval before issuing a retry attempt
        wait_sec = 0.0
        if used > 0:
            next_ts = float(snap.get("next_retry_ts") or 0.0)
            if self._pending_inline_delay_sec > 0:
                wait_sec = self._pending_inline_delay_sec
            elif next_ts > now:
                wait_sec = round(next_ts - now, 3)
            if rstate == "cooldown_scheduled" and wait_sec > _INLINE_RETRY_WAIT_CAP_SEC:
                return None
            if wait_sec > _INLINE_RETRY_WAIT_CAP_SEC and rstate != "retry_scheduled":
                return None
            if wait_if_needed and wait_sec > 0:
                self._sleep(wait_sec)
            self._pending_inline_delay_sec = 0.0

        attempt_no = used + 1
        snap["attempts_used"] = attempt_no
        snap["retries_used"] = max(0, attempt_no - 1)
        snap["stage"] = str(self.stage or snap.get("stage") or "")
        snap["provider"] = str(provider or self.provider or snap.get("provider") or "")
        snap["status"] = "in_flight"
        snap["recovery_state"] = "in_flight"
        snap["updated_at"] = format_retry_iso(now)
        self._persist_record(snap)
        return {
            "operation_id": self.operation_id,
            "operation_kind": self.operation_kind,
            "attempt_no": attempt_no,
            "max_attempts": self.max_attempts,
            "remaining_after": max(0, self.max_attempts - attempt_no),
            "waited_sec": wait_sec,
            "layer": str(layer or ""),
            "provider": str(provider or ""),
            "model": str(model or ""),
        }

    def record_success(
        self,
        layer: str,
        provider: str,
        *,
        model: str = "",
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        now = float(now_ts if now_ts is not None else time.time())
        snap = self.snapshot()
        hist = list(snap.get("attempt_history") or [])
        hist.append({
            "attempt_no": int(snap.get("attempts_used") or 1),
            "ts": round(now, 3),
            "iso": format_retry_iso(now),
            "layer": str(layer or ""),
            "provider": str(provider or ""),
            "model": str(model or ""),
            "outcome": "ok",
            "error_code": "",
            "error_kind": "",
            "error_classification": "",
            "delay_sec": 0.0,
            "reason": "",
        })
        snap["attempt_history"] = hist[-_MAX_ATTEMPT_HISTORY:]
        snap["status"] = "succeeded"
        snap["recovery_state"] = "succeeded"
        snap["error_classification"] = ""
        snap["error_code"] = ""
        snap["error_kind"] = ""
        snap["last_reason"] = ""
        snap["next_retry_ts"] = 0.0
        snap["next_retry_at"] = ""
        snap["cooldown_until_ts"] = 0.0
        snap["updated_at"] = format_retry_iso(now)
        self._pending_inline_delay_sec = 0.0
        return self._persist_record(snap)

    def record_failure(
        self,
        layer: str,
        provider: str,
        *,
        model: str = "",
        error_code: str = "",
        error_kind: str = "",
        reason: str = "",
        status_code: int | None = None,
        retry_after_sec: float = 0.0,
        cooldown_until_ts: float = 0.0,
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        now = float(now_ts if now_ts is not None else time.time())
        snap = self.snapshot()
        used = max(1, int(snap.get("attempts_used") or 1))
        err_class = classify_error(error_code, error_kind, reason, status_code=status_code)
        exhausted = (err_class == "non_retryable") or (used >= self.max_attempts)

        delay_sec = 0.0
        eff_cooldown = float(cooldown_until_ts or 0.0)
        if retry_after_sec and float(retry_after_sec) > 0:
            eff_cooldown = max(eff_cooldown, now + float(retry_after_sec))

        if err_class == "non_retryable":
            rstate = "non_retryable"
            next_ts = 0.0
        elif exhausted:
            if eff_cooldown > now:
                rstate = "cooldown_scheduled"
                next_ts = round(eff_cooldown, 3)
                delay_sec = round(next_ts - now, 3)
            else:
                rstate = "retries_exhausted"
                next_ts = 0.0
        else:
            # Next retry number is `used` (after attempt 1 fails -> retry #1 uses interval[0]=10s ... retry #5 uses interval[4]=30s)
            base_wait = float(retry_interval_for_attempt(used))
            next_ts = compute_next_retry_ts(
                used,
                retry_after_sec=retry_after_sec,
                cooldown_until_ts=eff_cooldown,
                now_ts=now,
            )
            delay_sec = round(max(base_wait, next_ts - now), 3)
            if err_class == "quota_cooldown" and delay_sec > _INLINE_RETRY_WAIT_CAP_SEC:
                rstate = "cooldown_scheduled"
            else:
                rstate = "retry_scheduled"

        self._pending_inline_delay_sec = delay_sec if rstate == "retry_scheduled" else 0.0

        hist = list(snap.get("attempt_history") or [])
        hist.append({
            "attempt_no": used,
            "ts": round(now, 3),
            "iso": format_retry_iso(now),
            "layer": str(layer or ""),
            "provider": str(provider or ""),
            "model": str(model or ""),
            "outcome": "error",
            "error_code": str(error_code or ""),
            "error_kind": str(error_kind or ""),
            "error_classification": err_class,
            "delay_sec": delay_sec,
            "reason": str(reason or "")[:240],
        })
        snap["attempt_history"] = hist[-_MAX_ATTEMPT_HISTORY:]
        snap["attempts_used"] = used
        snap["retries_used"] = max(0, used - 1)
        snap["status"] = rstate
        snap["recovery_state"] = rstate
        snap["error_classification"] = err_class
        snap["error_code"] = str(error_code or "")
        snap["error_kind"] = str(error_kind or "")
        snap["last_reason"] = str(reason or "")[:300]
        snap["next_retry_ts"] = next_ts
        snap["next_retry_at"] = format_retry_iso(next_ts)
        snap["cooldown_until_ts"] = round(eff_cooldown, 3) if eff_cooldown > now else 0.0
        snap["updated_at"] = format_retry_iso(now)
        return self._persist_record(snap)


def get_active_budget(operation_kind: str | None = None) -> OperationBudget | None:
    """Return the active F13 OperationBudget in this call stack, optionally filtered by operation_kind."""
    cur = _ACTIVE_BUDGET.get()
    if cur is None:
        return None
    if operation_kind and cur.operation_kind != normalize_operation_kind(operation_kind):
        return None
    return cur


@contextlib.contextmanager
def operation_budget(
    operation_id: str,
    *,
    operation_kind: str = "generation",
    stage: str = "",
    provider: str = "",
    owner_layer: str = "",
    max_retries: int = MAX_TECHNICAL_RETRIES,
    state_path: str | None = None,
    sleep_fn: Callable[[float], None] | None = None,
):
    """Enter or join a shared persistent F13 logical-operation retry budget with single-flight protection."""
    existing = _ACTIVE_BUDGET.get()
    norm_kind = normalize_operation_kind(operation_kind)
    # Re-use active outer budget when nested within the same logical operation or compatible repair/generation scope
    if existing is not None and (
        existing.operation_id == operation_id
        or (existing.operation_kind == "creative_repair" and norm_kind == "generation")
    ):
        yield existing
        return

    acquired = try_acquire_resource(operation_id, owner=owner_layer or stage or norm_kind)
    budget = OperationBudget(
        operation_id,
        operation_kind=norm_kind,
        stage=stage,
        provider=provider,
        owner_layer=owner_layer,
        max_retries=max_retries,
        state_path=state_path,
        sleep_fn=sleep_fn,
        acquired=acquired,
    )
    tok = _ACTIVE_BUDGET.set(budget)
    try:
        yield budget
    finally:
        _ACTIVE_BUDGET.reset(tok)
        if acquired:
            release_resource(operation_id)


# Cumulative per-episode authorization is separate from revision/retry budgets.
class RequestAuthorizationError(RuntimeError):
    pass


_REQUEST_PROJECT = contextvars.ContextVar("f13_request_project", default="")
_REQUEST_OPERATION = contextvars.ContextVar("f13_request_operation", default="")


@contextlib.contextmanager
def request_scope(project_dir, operation=""):
    token = _REQUEST_PROJECT.set(os.path.abspath(project_dir))
    operation_token = _REQUEST_OPERATION.set(operation)
    try:
        yield
    finally:
        _REQUEST_PROJECT.reset(token)
        _REQUEST_OPERATION.reset(operation_token)


@contextlib.contextmanager
def _request_ledger(project_dir):
    from pathlib import Path
    import artifact_integrity
    project = Path(project_dir).absolute()
    if not artifact_integrity.is_f13_project(str(project)):
        yield None, None
        return
    from f13_context import writable
    project = writable(project)
    path = project / "request_authorization.json"
    if not path.is_file() or path.is_symlink():
        raise RequestAuthorizationError("F13_EXTERNAL_REQUEST_AUTHORIZATION_REQUIRED")
    lockpath = project / ".f13_request_authorization.lock"
    if lockpath.is_symlink():
        raise ValueError("Redirected request lock")
    with _STATE_LOCK, lockpath.open("a+b") as stream:
        stream.seek(0, 2)
        if not stream.tell():
            stream.write(b"0"); stream.flush()
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            state = json.loads(path.read_text(encoding="utf-8-sig"))
            yield path, state
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def _resume_expired_tts_rate_window(path, state, kind):
    if (kind == "tts" and state.get("stopped") and state.get("quota_pause_kind") == "quota_rpm"
            and state.get("stop_reason") == "Quota/billing HTTP 429"
            and 0 < float(state.get("quota_pause_until", 0)) <= time.time()):
        state.setdefault("events", []).append({"kind":"tts_rate_window_resumed", "time_ns":time.time_ns(), "counters_preserved":dict(state["used"])})
        state["stopped"] = False
        state.pop("quota_pause_kind", None); state.pop("quota_pause_until", None)
        atomic_write_json(str(path), state, indent=2)


def reserve_request(kind, project_dir="", operation=""):
    project_dir = project_dir or _REQUEST_PROJECT.get()
    if not project_dir:
        return False  # No F13 episode scope; preserve classic callers.
    if kind not in ("text", "tts"):
        raise ValueError("Unknown authorized request kind")
    with _request_ledger(project_dir) as (path, state):
        if state is None:
            return False
        _resume_expired_tts_rate_window(path, state, kind)
        operations = state.get("text_operations")
        if kind == "text" and operations is not None and (operation or _REQUEST_OPERATION.get()) not in operations:
            raise RequestAuthorizationError("F13_TEXT_OPERATION_NOT_AUTHORIZED")
        limit = state.get("limits", {}).get(kind)
        used = state.get("used", {}).get(kind)
        if (state.get("authorized") is not True or state.get("stopped")
                or type(limit) is not int or type(used) is not int
                or not 0 <= used < limit):
            raise RequestAuthorizationError("F13_REQUEST_AUTHORIZATION_EXHAUSTED:" + kind)
        state["used"][kind] += 1
        state.setdefault("events", []).append({"kind": kind, "ordinal": used + 1, "reserved_ns": time.time_ns()})
        atomic_write_json(str(path), state, indent=2)
        return True


def record_request_response(status_code, project_dir="", *, quota_kind="", retry_at_ts=0):
    project_dir = project_dir or _REQUEST_PROJECT.get()
    if not project_dir or status_code not in (402, 429):
        return
    with _request_ledger(project_dir) as (path, state):
        if state is not None:
            state.update(stopped=True, stop_reason="Quota/billing HTTP " + str(status_code))
            if status_code == 429 and quota_kind == "quota_rpm" and retry_at_ts > time.time():
                state.update(quota_pause_kind="quota_rpm", quota_pause_until=retry_at_ts)
            else:
                state.pop("quota_pause_kind", None); state.pop("quota_pause_until", None)
            atomic_write_json(str(path), state, indent=2)


def get_request_authorization_status(project_dir) -> dict:
    """Read-only inspection of per-project external request authorization ledger."""
    from pathlib import Path
    import artifact_integrity
    project = Path(project_dir).absolute()
    if not artifact_integrity.is_f13_project(str(project)):
        return {"required": False, "authorized": True, "exists": False, "limits": {}, "used": {}}
    path = project / "request_authorization.json"
    if not path.is_file() or path.is_symlink():
        return {
            "required": True,
            "exists": False,
            "authorized": False,
            "stopped": False,
            "stop_reason": "F13_EXTERNAL_REQUEST_AUTHORIZATION_REQUIRED",
            "limits": {"text": 0, "tts": 0},
            "used": {"text": 0, "tts": 0},
        }
    try:
        state = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, TypeError):
        state = {}
    return {
        "required": True,
        "exists": True,
        "authorized": state.get("authorized") is True,
        "stopped": bool(state.get("stopped")),
        "stop_reason": str(state.get("stop_reason") or ""),
        "quota_pause_kind": str(state.get("quota_pause_kind") or ""),
        "quota_pause_until": float(state.get("quota_pause_until") or 0),
        "limits": dict(state.get("limits") or {}),
        "used": dict(state.get("used") or {}),
        "text_operations": list(state.get("text_operations") or []),
        "authorized_by": str(state.get("authorized_by") or ""),
        "authorized_at": str(state.get("authorized_at") or ""),
    }


def authorize_project_requests(
    project_dir,
    *,
    text_limit: int = 24,
    tts_limit: int = 16,
    text_operations: list[str] | tuple[str, ...] | None = None,
    authorized_by: str = "usuario_dashboard",
    reset_counters: bool = False,
) -> dict:
    """Create or update cumulative per-project request authorization WITHOUT resetting used counters on resume."""
    from pathlib import Path
    import artifact_integrity
    from f13_context import writable

    project = writable(Path(project_dir).absolute())
    if not artifact_integrity.is_f13_project(str(project)):
        return {"ok": True, "required": False}
    path = project / "request_authorization.json"
    lockpath = project / ".f13_request_authorization.lock"
    if path.is_symlink() or lockpath.is_symlink():
        raise ValueError("Redirected request authorization file")
    t_lim = max(1, int(text_limit))
    tts_lim = max(1, int(tts_limit))
    default_ops = [
        "research", "strategy", "script", "direction", "packaging", "critique",
        "descubrimiento", "seleccion", "preproduccion", "direccion_visual", "empaquetado", "control_calidad",
    ]
    with _STATE_LOCK, lockpath.open("a+b") as stream:
        stream.seek(0, 2)
        if not stream.tell():
            stream.write(b"0"); stream.flush()
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            existing = {}
            if path.is_file():
                try:
                    existing = json.loads(path.read_text(encoding="utf-8-sig")) or {}
                except (OSError, ValueError, TypeError):
                    existing = {}
            prev_used = existing.get("used") if isinstance(existing.get("used"), dict) else {}
            used_text = 0 if reset_counters else max(0, int(prev_used.get("text") or 0))
            used_tts = 0 if reset_counters else max(0, int(prev_used.get("tts") or 0))
            if text_operations is not None:
                ops = list(text_operations)
            else:
                ops = list(dict.fromkeys(list(existing.get("text_operations") or []) + default_ops))
            state = dict(existing)
            state.update({
                "schema_version": 1,
                "authorized": True,
                "stopped": False,
                "stop_reason": "",
                "authorized_by": str(authorized_by or "usuario_dashboard"),
                "authorized_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "limits": {"text": max(used_text, t_lim), "tts": max(used_tts, tts_lim)},
                "used": {"text": used_text, "tts": used_tts},
                "text_operations": ops,
            })
            state.pop("quota_pause_kind", None)
            state.pop("quota_pause_until", None)
            events = list(existing.get("events") or [])
            events.append({
                "kind": "authorized_from_dashboard",
                "by": state["authorized_by"],
                "time_ns": time.time_ns(),
                "limits": dict(state["limits"]),
                "counters_preserved": dict(state["used"]),
            })
            state["events"] = events[-100:]
            atomic_write_json(str(path), state, indent=2)
            return state
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def check_request_authorization(kind, project_dir="", operation=""):
    project_dir = project_dir or _REQUEST_PROJECT.get()
    if not project_dir:
        return
    with _request_ledger(project_dir) as (path, state):
        if state is None:
            return
        _resume_expired_tts_rate_window(path, state, kind)
        operations = state.get("text_operations")
        if kind == "text" and operations is not None and (operation or _REQUEST_OPERATION.get()) not in operations:
            raise RequestAuthorizationError("F13_TEXT_OPERATION_NOT_AUTHORIZED")
        limit = state.get("limits", {}).get(kind)
        used = state.get("used", {}).get(kind)
        if (state.get("authorized") is not True or state.get("stopped")
                or type(limit) is not int or type(used) is not int or not 0 <= used < limit):
            raise RequestAuthorizationError("F13_REQUEST_AUTHORIZATION_EXHAUSTED:" + kind)
