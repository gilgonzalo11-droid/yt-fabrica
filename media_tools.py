"""Local media helpers with a bundled-FFmpeg fallback for Windows installs."""

import os
import re
import shutil
import subprocess
import json
import threading
import time
import wave
from contextlib import nullcontext

_DOSSIER_LOCKS = {}
_DOSSIER_LOCKS_GUARD = threading.Lock()


def dossier_io_lock(path):
    """Share the F13 dossier's replacement lock with its context readers."""
    key = os.path.normcase(os.path.abspath(path))
    if os.path.basename(key) != 'expediente.json':
        return nullcontext()
    with _DOSSIER_LOCKS_GUARD:
        return _DOSSIER_LOCKS.setdefault(key, threading.RLock())


def atomic_write_text(path, content):
    with dossier_io_lock(path):
        return _atomic_write_text(path, content)


def _atomic_write_text(path, content):
    """Escribe a archivo temporal en el mismo directorio y reemplaza atómicamente (con reintentos en Windows)."""
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(str(content))
            f.flush()
            os.fsync(f.fileno())
        last_err = None
        for attempt in range(8):
            try:
                os.replace(tmp, path)
                last_err = None
                break
            except PermissionError as exc:
                last_err = exc
                time.sleep(0.05 * (attempt + 1))
        if last_err is not None:
            if os.path.basename(os.path.abspath(path)).lower() == 'expediente.json':
                # Never truncate live project state to work around a Windows
                # sharing violation. Keep the previous committed JSON intact.
                raise last_err
            # Windows fallback if another reader momentarily blocks RenameFile
            with open(path, "w", encoding="utf-8") as f:
                f.write(str(content))
                f.flush()
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def atomic_write_json(path, data, indent=2):
    """Serializa JSON de forma atómica sin truncar el destino si falla el disco."""
    text = json.dumps(data, ensure_ascii=False, indent=indent) if indent is not None else json.dumps(data, ensure_ascii=False)
    atomic_write_text(path, text)


def ffmpeg_executable():
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    try:
        import imageio_ffmpeg
        bundled_ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        if os.path.isfile(bundled_ffmpeg):
            return bundled_ffmpeg
    except Exception:
        pass
    raise RuntimeError(
        "No encuentro FFmpeg. Instalá las dependencias con INICIAR_SISTEMA.bat "
        "o agregá FFmpeg al PATH."
    )


def run_ffmpeg(arguments, cwd=None, timeout=None):
    command = [ffmpeg_executable(), "-hide_banner", *arguments]
    result = subprocess.run(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    if result.returncode:
        detalle = (result.stderr or result.stdout or "sin detalle")[-2400:].strip()
        raise RuntimeError(f"FFmpeg terminó con error ({result.returncode}): {detalle}")
    return result


def audio_duration_seconds(path):
    if os.path.splitext(path)[1].lower() == ".wav":
        try:
            with wave.open(path, "rb") as audio:
                return audio.getnframes() / float(audio.getframerate())
        except (wave.Error, OSError, ZeroDivisionError):
            pass

    result = subprocess.run(
        [ffmpeg_executable(), "-hide_banner", "-i", path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", result.stderr or "")
    if not match:
        raise RuntimeError(f"No pude leer la duración del audio: {path}")
    horas, minutos, segundos = match.groups()
    return int(horas) * 3600 + int(minutos) * 60 + float(segundos)
