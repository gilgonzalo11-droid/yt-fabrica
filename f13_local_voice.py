"""Offline Kokoro voice for the production stages of F13."""
import json
import math
import os
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from artifact_integrity import sha256_file
from media_tools import run_ffmpeg

ROOT = Path(__file__).resolve().parent / "work" / "f13_kokoro"
CLI = ROOT / "sherpa-onnx-v1.13.6-win-x64-shared-MD-Release/bin/sherpa-onnx-offline-tts.exe"
MODEL = ROOT / "kokoro-multi-lang-v1_0"
LICENSE_URL = "https://huggingface.co/hexgrad/Kokoro-82M"
MODEL_SHA256 = "b40f62b166ac8164b0627ef48a0b358eda0985e272fb03ef5252e7206305da11"


@lru_cache(maxsize=2)
def _model_digest(path, size, modified_ns):
    return sha256_file(path)


def model_digest():
    path = MODEL / "model.onnx"
    info = path.stat()
    return _model_digest(str(path), info.st_size, info.st_mtime_ns)


def available():
    return CLI.is_file() and all((MODEL / name).is_file() for name in ("model.onnx", "voices.bin", "tokens.txt")) and (MODEL / "espeak-ng-data").is_dir()


def verified():
    if not available():
        return False
    try:
        report = json.loads((ROOT / "prueba.json").read_text(encoding="utf-8"))
        return report.get("utf8") is True and report.get("model_sha256") == MODEL_SHA256 == model_digest()
    except (OSError, ValueError, AttributeError):
        return False


def plan_blocks(blocks, *, feedback=()):
    """Assign deterministic local Kokoro voice direction per block (no OpenCode dependency)."""
    del feedback
    character_voices = {}
    for block in blocks:
        voice = 29
        if block.get("voice_mode") == "character_dialogue":
            voice = character_voices.setdefault(block.get("personaje"), 29)
        block["voice_direction"] = {
            "source": "default_local",
            "voice": voice,
            "speed": 1.0,
            "pause": 0.0,
            "emotion": "",
            "emphasis": "",
        }


def synthesize(text, out_mp3, direction, align_words):
    if not available():
        raise RuntimeError("Kokoro local no está instalado.")
    model_hash = model_digest()
    if model_hash != MODEL_SHA256:
        raise RuntimeError("Kokoro local cambió respecto del modelo verificado.")
    # El ejecutable usa argv estrecho en Windows y el fonetizador espera UTF-8.
    argument = text
    if os.name == "nt":
        encoded = text.encode("utf-8")
        argument = encoded.decode("mbcs")
        if argument.encode("mbcs") != encoded:
            raise ValueError("La página de códigos local no admite transportar este texto a Kokoro.")
    with tempfile.TemporaryDirectory(dir=Path(out_mp3).parent) as temporary:
        wave = Path(temporary) / "voice.wav"
        mp3 = Path(temporary) / "voice.mp3"
        result = subprocess.run([
            str(CLI), "--provider=cpu", "--num-threads=2", "--print-args=false",
            f"--kokoro-model={MODEL / 'model.onnx'}", f"--kokoro-voices={MODEL / 'voices.bin'}",
            f"--kokoro-tokens={MODEL / 'tokens.txt'}", f"--kokoro-data-dir={MODEL / 'espeak-ng-data'}",
            "--kokoro-lang=es", f"--sid={direction['voice']}", f"--speed={direction['speed']}",
            f"--output-filename={wave}", "--", argument,
        ], capture_output=True, timeout=180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode or not wave.is_file() or wave.stat().st_size < 1024:
            raise RuntimeError(f"Kokoro no produjo voz válida (salida {result.returncode}).")
        words = align_words(str(wave), text)
        run_ffmpeg(["-y", "-i", str(wave), "-af", f"apad=pad_dur={direction['pause']}",
                    "-c:a", "libmp3lame", "-b:a", "128k", str(mp3)])
        mp3.replace(out_mp3)
    return words, {"provider": "Kokoro local", "license": "Apache-2.0", "evidence_url": LICENSE_URL,
                   "model_sha256": model_hash, "direction": direction}
