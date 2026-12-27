"""Procedural studio SFX generator for Reinicia V6 programmatic audio layer.

Generates crisp 44.1 kHz 16-bit PCM mono WAV effects inside ``remotion/public/sfx/``
without external dependencies or bloated sound libraries.
"""

from __future__ import annotations

import math
import os
import random
import struct
import wave

D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SFX_DIR = os.path.join(D, "remotion", "public", "sfx")
SR = 44100


def _write_wav(path: str, samples: list[float]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    peak = max((abs(x) for x in samples), default=1.0) or 1.0
    scale = 0.88 / max(1.0, peak)
    frames = bytearray()
    for s in samples:
        val = max(-32767, min(32767, int(round(s * scale * 32767.0))))
        frames += struct.pack("<h", val)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(frames))


def _env(i: int, total: int, attack_s: float = 0.005, release_s: float = 0.08) -> float:
    t = i / SR
    dur = total / SR
    a = min(1.0, t / max(1e-4, attack_s))
    r = min(1.0, max(0.0, (dur - t) / max(1e-4, release_s)))
    return a * r


def _gen_whoosh(dur: float, f0: float, f1: float, noise_mix: float = 0.55) -> list[float]:
    n = int(SR * dur)
    rng = random.Random(42)
    lp = 0.0
    out = []
    phase = 0.0
    for i in range(n):
        p = i / max(1, n - 1)
        bell = math.sin(math.pi * p) ** 1.4
        freq = f0 + (f1 - f0) * p
        phase += 2 * math.pi * freq / SR
        tone = math.sin(phase) * 0.45
        raw = rng.uniform(-1.0, 1.0)
        alpha = min(0.35, 0.03 + 0.25 * math.sin(math.pi * p))
        lp = lp + alpha * (raw - lp)
        out.append(bell * (noise_mix * lp + (1.0 - noise_mix) * tone))
    return out


def _gen_click(freq: float = 1650.0, dur: float = 0.075, dbl: bool = False) -> list[float]:
    n = int(SR * dur)
    rng = random.Random(7)
    out = []
    for i in range(n):
        t = i / SR
        env1 = math.exp(-t * 85.0)
        sig = (math.sin(2 * math.pi * freq * t) + 0.45 * rng.uniform(-1, 1)) * env1
        if dbl and t > 0.024:
            t2 = t - 0.024
            sig += 0.65 * math.sin(2 * math.pi * (freq * 0.72) * t2) * math.exp(-t2 * 95.0)
        out.append(sig)
    return out


def _gen_pop(f0: float, f1: float, dur: float = 0.14) -> list[float]:
    n = int(SR * dur)
    phase = 0.0
    out = []
    for i in range(n):
        t = i / SR
        p = i / max(1, n - 1)
        freq = f0 + (f1 - f0) * (1.0 - math.exp(-t * 28.0))
        phase += 2 * math.pi * freq / SR
        env = math.exp(-t * 22.0) * _env(i, n, 0.004, 0.04)
        out.append(math.sin(phase) * env + 0.2 * math.sin(phase * 2.0) * env)
    return out


def _gen_thud(dur: float = 0.28) -> list[float]:
    n = int(SR * dur)
    rng = random.Random(99)
    phase = 0.0
    out = []
    for i in range(n):
        t = i / SR
        freq = 145.0 * math.exp(-t * 14.0) + 46.0
        phase += 2 * math.pi * freq / SR
        boom = math.sin(phase) * math.exp(-t * 11.0)
        punch = rng.uniform(-0.8, 0.8) * math.exp(-t * 65.0)
        out.append(0.82 * boom + 0.35 * punch)
    return out


def _gen_sub_drop(dur: float = 0.65) -> list[float]:
    n = int(SR * dur)
    phase = 0.0
    out = []
    for i in range(n):
        t = i / SR
        freq = 110.0 * math.exp(-t * 3.8) + 34.0
        phase += 2 * math.pi * freq / SR
        env = _env(i, n, 0.008, 0.25) * math.exp(-t * 2.4)
        out.append(math.sin(phase) * env)
    return out


def _gen_typing(dur: float = 0.55) -> list[float]:
    n = int(SR * dur)
    out = [0.0] * n
    rng = random.Random(123)
    tap_times = [0.02, 0.09, 0.16, 0.22, 0.31, 0.38, 0.45]
    for tt in tap_times:
        start = int(tt * SR)
        click = _gen_click(freq=rng.uniform(1350.0, 2200.0), dur=0.045, dbl=False)
        for j, v in enumerate(click):
            if start + j < n:
                out[start + j] += v * rng.uniform(0.65, 1.0)
    return out


def generate_all(out_dir: str = SFX_DIR) -> dict[str, str]:
    """Build all 12 Reinicia V6 SFX WAV files and return {filename: abs_path}."""
    specs = {
        "mechanical_switch_click.wav": _gen_click(freq=1450.0, dur=0.09, dbl=True),
        "msg_send.wav": _gen_pop(520.0, 960.0, dur=0.14),
        "msg_receive.wav": _gen_pop(780.0, 560.0, dur=0.16),
        "card_swipe_air.wav": _gen_whoosh(0.30, 320.0, 180.0, noise_mix=0.78),
        "camera_servo_whoosh.wav": _gen_whoosh(0.45, 190.0, 440.0, noise_mix=0.62),
        "glass_whoosh.wav": _gen_whoosh(0.38, 620.0, 1280.0, noise_mix=0.52),
        "mech_keyboard_typing.wav": _gen_typing(0.55),
        "mouse_click.wav": _gen_click(freq=2100.0, dur=0.055, dbl=False),
        "stamp_thud.wav": _gen_thud(0.28),
        "pop_reveal.wav": _gen_pop(420.0, 880.0, dur=0.15),
        "laser_node_pop.wav": _gen_pop(980.0, 1680.0, dur=0.12),
        "sub_drop.wav": _gen_sub_drop(0.65),
    }
    created: dict[str, str] = {}
    for name, buf in specs.items():
        dest = os.path.join(out_dir, name)
        _write_wav(dest, buf)
        created[name] = dest
    return created


if __name__ == "__main__":
    res = generate_all()
    print(f"Generated {len(res)} SFX files in {SFX_DIR}")
