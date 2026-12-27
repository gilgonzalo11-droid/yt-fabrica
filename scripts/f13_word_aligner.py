#!/usr/bin/env python3
"""Optional local CPU word-level aligner for Fábrica 13 using Faster-Whisper (CTranslate2 int8).

Design goals:
- 100% independent inside C:\\Users\\Usuario\\yt-fabrica (model cache in work/f13_whisper_cache).
- Zero onnxruntime dependency (always decodes 16 kHz mono float32 via FFmpeg and runs vad_filter=False).
- Lightweight CPU defaults (model='base', compute_type='int8', cpu_threads=2).
- When reference script text is supplied, reconciles Whisper's acoustic word timestamps back onto
  the exact script tokens (preserving Rioplatense voseo, accents, punctuation, and negations).
- Graceful degradation: callers can check available() and fall back cleanly to FFmpeg speech intervals.
"""
from __future__ import annotations

import difflib
import os
import re
import subprocess
import tempfile
import time
import unicodedata
import wave
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
WHISPER_CACHE_DIR = ROOT / "work" / "f13_whisper_cache"
DEFAULT_MODEL = "base"
ALLOWED_MODELS = ("tiny", "base", "small")

_MODEL_CACHE: dict[tuple[str, int], Any] = {}


def available() -> bool:
    try:
        import ctranslate2  # noqa: F401
        import faster_whisper  # noqa: F401
        return True
    except Exception:
        return False


def status_info() -> dict[str, Any]:
    avail = available()
    cached_models: list[str] = []
    cache_mb = 0.0
    if WHISPER_CACHE_DIR.is_dir():
        total_b = 0
        for p in WHISPER_CACHE_DIR.rglob("*"):
            if p.is_file():
                total_b += p.stat().st_size
        cache_mb = round(total_b / (1024 * 1024), 2)
        for m in ALLOWED_MODELS:
            if any(WHISPER_CACHE_DIR.glob(f"models--Systran--faster-whisper-{m}*")):
                cached_models.append(m)
    ver = ""
    ct2_ver = ""
    if avail:
        try:
            import ctranslate2
            import faster_whisper
            ver = getattr(faster_whisper, "__version__", "")
            ct2_ver = getattr(ctranslate2, "__version__", "")
        except Exception:
            pass
    return {
        "available": avail,
        "version": ver,
        "ctranslate2_version": ct2_ver,
        "device": "cpu",
        "compute_type": "int8",
        "default_model": DEFAULT_MODEL,
        "allowed_models": list(ALLOWED_MODELS),
        "cache_dir": str(WHISPER_CACHE_DIR),
        "cached_models": cached_models,
        "cache_size_mb": cache_mb,
        "vad_filter": False,
        "independent_of_reinicia_shorts": True,
    }


def _norm_token(tok: str) -> str:
    s = unicodedata.normalize("NFD", str(tok or "").lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "", s)


def _decode_to_16k_float32(audio_path: Path, ffmpeg_exe: str) -> tuple[np.ndarray, float]:
    with tempfile.TemporaryDirectory() as td:
        wav16 = Path(td) / "align_16k.wav"
        res = subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(audio_path),
                "-ar",
                "16000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                str(wav16),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
        )
        if res.returncode != 0 or not wav16.is_file():
            raise RuntimeError(f"FFmpeg falló decodificando a 16 kHz: {(res.stderr or '')[-300:]}")
        with wave.open(str(wav16), "rb") as wf:
            frames = wf.readframes(wf.getnframes())
            sr = wf.getframerate()
    arr = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
    dur = float(len(arr)) / float(sr or 16000)
    return arr, dur


def _get_model(model_size: str = DEFAULT_MODEL, cpu_threads: int = 4) -> Any:
    ms = str(model_size or DEFAULT_MODEL).strip().lower()
    if ms not in ALLOWED_MODELS:
        ms = DEFAULT_MODEL
    key = (ms, int(cpu_threads))
    if key in _MODEL_CACHE:
        return _MODEL_CACHE[key]
    from faster_whisper import WhisperModel

    WHISPER_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    # Keep HF cache confined inside yt-fabrica/work/f13_whisper_cache
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    model = WhisperModel(
        ms,
        device="cpu",
        compute_type="int8",
        cpu_threads=max(1, min(4, int(cpu_threads))),
        download_root=str(WHISPER_CACHE_DIR),
    )
    _MODEL_CACHE[key] = model
    return model


def _reconcile_script_tokens(
    script_tokens: list[str],
    whisper_words: list[dict[str, Any]],
    audio_dur: float,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Map acoustic timestamps from Whisper onto exact script tokens preserving spelling & punctuation."""
    if not script_tokens:
        return whisper_words, {"mode": "transcript_only", "matched_ratio": 1.0}
    if not whisper_words:
        return [], {"mode": "empty_whisper", "matched_ratio": 0.0}

    s_norm = [_norm_token(t) for t in script_tokens]
    w_norm = [_norm_token(w["text"]) for w in whisper_words]

    sm = difflib.SequenceMatcher(None, s_norm, w_norm, autojunk=False)
    assigned: list[tuple[float, float] | None] = [None] * len(script_tokens)
    matched = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                ww = whisper_words[j1 + k]
                assigned[i1 + k] = (float(ww["start_sec"]), float(ww["end_sec"]))
                matched += 1
        elif tag == "replace":
            # Span replacement: preserve exact acoustic boundaries [w_start, w_end] across substituted tokens
            w_start = float(whisper_words[j1]["start_sec"])
            w_end = float(whisper_words[j2 - 1]["end_sec"])
            sub_tokens = script_tokens[i1:i2]
            weights = [max(2, len(_norm_token(t))) for t in sub_tokens]
            tot_w = float(sum(weights) or 1)
            span = max(0.04 * len(sub_tokens), w_end - w_start)
            acc = 0.0
            for idx_k, wt in enumerate(weights):
                t0 = w_start + (acc / tot_w) * span
                acc += wt
                t1 = max(t0 + 0.03, w_start + (acc / tot_w) * span)
                assigned[i1 + idx_k] = (t0, t1)

    # Interpolate any remaining unmatched ('delete') script tokens monotonically between neighbors
    n = len(assigned)
    i = 0
    while i < n:
        if assigned[i] is not None:
            i += 1
            continue
        j = i
        while j < n and assigned[j] is None:
            j += 1
        left_t = assigned[i - 1][1] if i > 0 and assigned[i - 1] is not None else float(whisper_words[0]["start_sec"])
        right_t = assigned[j][0] if j < n and assigned[j] is not None else float(whisper_words[-1]["end_sec"])
        if right_t <= left_t:
            right_t = min(audio_dur, left_t + 0.12 * (j - i))
        sub_tokens = script_tokens[i:j]
        weights = [max(2, len(_norm_token(t))) for t in sub_tokens]
        tot_w = float(sum(weights) or 1)
        span = max(0.03 * (j - i), right_t - left_t)
        acc = 0.0
        for idx_k, wt in enumerate(weights):
            t0 = left_t + (acc / tot_w) * span
            acc += wt
            t1 = max(t0 + 0.03, left_t + (acc / tot_w) * span)
            assigned[i + idx_k] = (t0, t1)
        i = j

    out: list[dict[str, Any]] = []
    prev_start = 0.0
    for tok, pair in zip(script_tokens, assigned):
        st, en = pair if pair is not None else (prev_start, min(audio_dur, prev_start + 0.12))
        st = max(0.0, min(audio_dur, st))
        if st < prev_start:
            st = prev_start
        en = max(st + 0.03, min(audio_dur, en))
        out.append({
            "text": tok,
            "start_sec": round(st, 3),
            "end_sec": round(en, 3),
        })
        prev_start = st

    ratio = round(matched / max(1, len(script_tokens)), 3)
    return out, {
        "mode": "script_reconciled",
        "exact_anchor_ratio": ratio,
        "script_word_count": len(script_tokens),
        "whisper_word_count": len(whisper_words),
    }


def _detect_active_bounds(audio_16k: np.ndarray, sr: int = 16000) -> tuple[float, float]:
    """Find leading/trailing non-silent bounds in seconds using a fast 20 ms RMS envelope."""
    total_dur = float(len(audio_16k)) / float(sr)
    if len(audio_16k) < sr // 5:
        return 0.0, total_dur
    win = max(1, int(sr * 0.02))
    n_frames = len(audio_16k) // win
    if n_frames <= 0:
        return 0.0, total_dur
    trimmed = audio_16k[: n_frames * win].reshape(n_frames, win)
    rms = np.sqrt(np.mean(trimmed * trimmed, axis=1))
    # Threshold around -44 dBFS (0.0063)
    active_idx = np.flatnonzero(rms > 0.006)
    if len(active_idx) == 0:
        return 0.0, total_dur
    lead = max(0.0, (int(active_idx[0]) * win) / float(sr) - 0.12)
    tail = min(total_dur, ((int(active_idx[-1]) + 1) * win) / float(sr) + 0.18)
    return lead, max(lead + 0.1, tail)


def align_audio(
    audio_path: Path,
    ffmpeg_exe: str,
    reference_text: str = "",
    language: str = "es",
    model_size: str = DEFAULT_MODEL,
    cpu_threads: int = 4,
) -> dict[str, Any]:
    """Run local CPU Faster-Whisper word-level alignment and optionally reconcile to reference_text."""
    if not available():
        return {"ok": False, "error": "faster-whisper no instalado en este entorno."}
    t0 = time.perf_counter()
    audio_16k, dur = _decode_to_16k_float32(audio_path, ffmpeg_exe)
    lead_sec, tail_sec = _detect_active_bounds(audio_16k, sr=16000)
    s0 = int(round(lead_sec * 16000))
    s1 = int(round(tail_sec * 16000))
    clipped = audio_16k[s0:s1] if s1 > s0 + 1600 else audio_16k
    offset_sec = lead_sec if s1 > s0 + 1600 else 0.0

    model = _get_model(model_size=model_size, cpu_threads=cpu_threads)

    segments, info = model.transcribe(
        clipped,
        language=language or "es",
        word_timestamps=True,
        vad_filter=False,
        beam_size=2,
        condition_on_previous_text=True,
        initial_prompt=None,
    )
    whisper_words: list[dict[str, Any]] = []
    for seg in segments:
        if not seg.words:
            continue
        for w in seg.words:
            tok = str(w.word or "").strip()
            if not tok:
                continue
            st = max(0.0, min(dur, float(w.start) + offset_sec))
            en = max(st + 0.03, min(dur, float(w.end) + offset_sec))
            whisper_words.append({
                "text": tok,
                "start_sec": round(st, 3),
                "end_sec": round(en, 3),
                "prob": round(float(getattr(w, "probability", 1.0)), 3),
            })

    script_tokens = [t for t in re.split(r"\s+", reference_text.strip()) if t] if reference_text.strip() else []
    if script_tokens and whisper_words:
        final_words, rec_meta = _reconcile_script_tokens(script_tokens, whisper_words, dur)
    else:
        final_words = [
            {"text": w["text"], "start_sec": w["start_sec"], "end_sec": w["end_sec"]}
            for w in whisper_words
        ]
        rec_meta = {
            "mode": "transcript_only",
            "exact_anchor_ratio": 1.0 if whisper_words else 0.0,
            "script_word_count": len(script_tokens),
            "whisper_word_count": len(whisper_words),
        }

    elapsed = round(time.perf_counter() - t0, 2)
    return {
        "ok": bool(final_words),
        "aligner": f"faster-whisper:{model_size}",
        "model": model_size,
        "language": getattr(info, "language", language or "es"),
        "language_probability": round(float(getattr(info, "language_probability", 1.0)), 3),
        "duration_sec": round(dur, 3),
        "elapsed_sec": elapsed,
        "realtime_factor": round(dur / max(0.01, elapsed), 2),
        "reconciliation": rec_meta,
        "words": final_words,
    }
