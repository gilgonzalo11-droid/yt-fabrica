#!/usr/bin/env python3
"""Zero-dependency deterministic procedural SFX synthesizer for Fábrica 13 (48 kHz PCM, MIT/original).

Complements the 115 verified recorded Foley WAVs with 100% original, copyright-free micro-SFX
(UI clicks, pops, ticks, whooshes, sub-thumps, dings, chimes, risers, shutters, heartbeats, stamps)
using pure NumPy + stdlib wave (no SciPy required). Music remains DISABLED by default.
"""
from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

SR = 48000
SUPPORTED_KINDS = (
    "pop",
    "click",
    "tick",
    "whoosh",
    "thump",
    "ding",
    "chime",
    "riser",
    "shutter",
    "heartbeat",
    "stamp",
)


def _t(dur: float) -> np.ndarray:
    n = max(1, int(round(dur * SR)))
    return np.arange(n, dtype=np.float64) / SR


def _fft_filter(x: np.ndarray, lo: float | None = None, hi: float | None = None) -> np.ndarray:
    """Zero-dependency smooth spectral filter using real FFT (no SciPy needed)."""
    n = len(x)
    if n < 8:
        return x
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    spec = np.fft.rfft(x)
    mask = np.ones_like(freqs)
    if lo is not None and lo > 0:
        lo_c = max(15.0, float(lo))
        mask *= 1.0 / np.sqrt(1.0 + (lo_c / np.maximum(freqs, 1e-3)) ** 4)
    if hi is not None and hi > 0:
        hi_c = min(SR * 0.48, float(hi))
        mask *= 1.0 / np.sqrt(1.0 + (freqs / hi_c) ** 4)
    return np.fft.irfft(spec * mask, n=n)


def _norm(x: np.ndarray, peak: float = 0.92) -> np.ndarray:
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    return (x * (peak / m)) if m > 1e-9 else x


def _fade_edges(x: np.ndarray, in_sec: float = 0.003, out_sec: float = 0.008) -> np.ndarray:
    y = x.copy()
    fi = min(len(y) // 4, int(in_sec * SR))
    fo = min(len(y) // 3, int(out_sec * SR))
    if fi > 1:
        y[:fi] *= np.linspace(0.0, 1.0, fi)
    if fo > 1:
        y[-fo:] *= np.linspace(1.0, 0.0, fo)
    return y


def synth_sfx(kind: str, pitch: float = 1.0, duration: float | None = None, seed: int = 7) -> np.ndarray:
    k = str(kind or "click").strip().lower()
    p = max(0.35, min(3.0, float(pitch or 1.0)))
    rng = np.random.default_rng(int(seed))

    if k == "pop":
        d = duration or 0.11
        tt = _t(d)
        freq = (420.0 + 960.0 * (tt / d)) * p
        sig = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-tt / 0.024)
        return _fade_edges(_norm(sig) * 0.82)

    if k == "click":
        d = duration or 0.045
        tt = _t(d)
        noise = _fft_filter(rng.standard_normal(len(tt)), lo=2400.0) * np.exp(-tt / 0.0022)
        ping = np.sin(2 * np.pi * 2400.0 * p * tt) * np.exp(-tt / 0.007) * 0.45
        return _fade_edges(_norm(noise + ping) * 0.78, in_sec=0.001)

    if k == "tick":
        d = duration or 0.036
        tt = _t(d)
        sig = np.sin(2 * np.pi * 1750.0 * p * tt) * np.exp(-tt / 0.005)
        sig += _fft_filter(rng.standard_normal(len(tt)), lo=1800.0, hi=5200.0) * np.exp(-tt / 0.003) * 0.5
        return _fade_edges(_norm(sig) * 0.7, in_sec=0.001)

    if k == "whoosh":
        d = duration or 0.34
        tt = _t(d)
        raw = rng.standard_normal(len(tt))
        # Sweeping resonant band via overlapping windowed spectral bands
        lo_band = _fft_filter(raw, lo=220.0 * p, hi=750.0 * p)
        mid_band = _fft_filter(raw, lo=700.0 * p, hi=1900.0 * p)
        hi_band = _fft_filter(raw, lo=1600.0 * p, hi=3800.0 * p)
        u = tt / d
        w_lo = np.sin(np.pi * np.clip(u * 1.3, 0.0, 1.0)) ** 1.4
        w_mid = np.sin(np.pi * u) ** 1.8
        w_hi = np.sin(np.pi * np.clip((u - 0.18) * 1.25, 0.0, 1.0)) ** 2.0
        sig = (lo_band * w_lo * 0.75 + mid_band * w_mid + hi_band * w_hi * 0.75) * (np.sin(np.pi * u) ** 1.3)
        return _fade_edges(_norm(sig) * 0.78)

    if k == "thump":
        d = duration or 0.32
        tt = _t(d)
        f = 82.0 * p * np.exp(-tt * 4.0) + 34.0
        sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.075)
        punch = _fft_filter(rng.standard_normal(len(tt)), hi=280.0) * np.exp(-tt / 0.016) * 0.5
        return _fade_edges(_norm(sub + punch) * 0.9, in_sec=0.002)

    if k == "stamp":
        d = duration or 0.24
        tt = _t(d)
        body = np.sin(2 * np.pi * np.cumsum(115.0 * p * np.exp(-tt * 7.5) + 46.0) / SR) * np.exp(-tt / 0.045)
        slap = _fft_filter(rng.standard_normal(len(tt)), lo=350.0, hi=2600.0) * np.exp(-tt / 0.011) * 0.72
        return _fade_edges(_norm(body + slap) * 0.88, in_sec=0.001)

    if k == "ding":
        d = duration or 1.15
        tt = _t(d)
        partials = [(880.0, 1.0, 0.42), (1320.0, 0.45, 0.30), (1760.0, 0.28, 0.20), (2640.0, 0.14, 0.11)]
        sig = sum(a * np.sin(2 * np.pi * f * p * tt) * np.exp(-tt / tau) for f, a, tau in partials)
        return _fade_edges(_norm(sig) * 0.72, in_sec=0.002)

    if k == "chime":
        d = duration or 0.85
        tt = _t(d)
        sig = (
            np.sin(2 * np.pi * 659.25 * p * tt) * np.exp(-tt / 0.32)
            + 0.62 * np.sin(2 * np.pi * 987.77 * p * tt) * np.exp(-np.maximum(0.0, tt - 0.07) / 0.32) * (tt >= 0.07)
        )
        return _fade_edges(_norm(sig) * 0.68, in_sec=0.002)

    if k == "riser":
        d = duration or 1.05
        tt = _t(d)
        u = tt / d
        raw = rng.standard_normal(len(tt))
        lo = _fft_filter(raw, lo=220.0 * p, hi=900.0 * p)
        hi = _fft_filter(raw, lo=1100.0 * p, hi=3600.0 * p)
        tone = np.sin(2 * np.pi * np.cumsum((180.0 + 920.0 * (u ** 2.2)) * p) / SR) * 0.28
        sig = (lo * (1.0 - 0.5 * u) + hi * (u ** 1.6) + tone) * (u ** 1.55)
        return _fade_edges(_norm(sig) * 0.75, in_sec=0.02, out_sec=0.025)

    if k == "shutter":
        d = duration or 0.18
        tt = _t(d)
        s1 = _fft_filter(rng.standard_normal(len(tt)), lo=1200.0, hi=4800.0) * np.exp(-tt / 0.011)
        off = int(0.055 * SR)
        s2 = np.zeros_like(s1)
        if off < len(s1):
            s2[off:] = s1[: len(s1) - off] * 0.82
        return _fade_edges(_norm(s1 + s2) * 0.74, in_sec=0.001)

    if k == "heartbeat":
        a = synth_sfx("thump", pitch=0.85 * p, duration=0.22, seed=seed)
        b = synth_sfx("thump", pitch=0.72 * p, duration=0.25, seed=seed + 1) * 0.72
        out = np.zeros(int(0.55 * SR), dtype=np.float64)
        out[: len(a)] += a
        off = int(0.21 * SR)
        end = min(len(out), off + len(b))
        out[off:end] += b[: end - off]
        return _fade_edges(_norm(out) * 0.86, in_sec=0.002)

    return synth_sfx("click", pitch=p, duration=duration, seed=seed)


def write_procedural_wav(
    out_wav: Path,
    kind: str,
    pitch: float = 1.0,
    duration: float | None = None,
    seed: int = 7,
) -> Path:
    sig = synth_sfx(kind, pitch=pitch, duration=duration, seed=seed)
    pcm = np.clip(sig * 32767.0, -32768.0, 32767.0).astype(np.int16)
    stereo = np.stack([pcm, pcm], axis=1).reshape(-1)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(stereo.tobytes())
    return out_wav
