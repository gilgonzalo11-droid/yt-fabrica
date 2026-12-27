#!/usr/bin/env python3
"""
Cadena de Mastering Vocal Profesional para Fábrica 13 (REINICIA Audio Engine V2).
Procesa voz narrada con FFmpeg preservando la dinámica emocional entre segmentos:
- Eliminación de DC offset y filtro pasaaltos suave (75 Hz)
- Control de resonancias graves-medias (260 Hz)
- Realce sutil de claridad e inteligibilidad (3.3 kHz)
- De-esser suave opcional (6.8 kHz)
- Compresión dinámica suave (2.0:1) sin efecto artificial de radio
- Uniones sin clics (microfades 12 ms) y pausas naturales
- Normalización integrada de episodio completo (-16 LUFS, True Peak -1.5 dBTP, LRA 9)
- Medición real EBU R128 (LUFS, LRA, True Peak, silencios)
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from media_tools import audio_duration_seconds, ffmpeg_executable, run_ffmpeg


DEFAULT_MASTERING_PRESET = {
    "target_lufs": -16.0,
    "true_peak_dbtp": -1.5,
    "lra_lu": 9.0,
    "highpass_hz": 75,
    "mud_cut_db": -1.4,
    "clarity_boost_db": 1.2,
    "deesser_cut_db": -1.8,
    "apply_deesser": True,
    "compressor_ratio": 2.0,
}


def build_vocal_master_filter(
    *,
    target_lufs: float = -16.0,
    true_peak_dbtp: float = -1.5,
    lra_lu: float = 9.0,
    apply_deesser: bool = True,
) -> str:
    stages = [
        "highpass=f=20:poles=1",  # DC offset removal
        "highpass=f=75:poles=2",  # Suave corte subsónico sin adelgazar voz grave
        "equalizer=f=260:t=q:w=1.8:g=-1.4",  # Control de resonancia encajonada
        "equalizer=f=3300:t=q:w=1.3:g=1.2",  # Claridad conversacional natural
    ]
    if apply_deesser:
        stages.append("equalizer=f=6800:t=q:w=2.2:g=-1.8")
    stages.extend([
        "acompressor=threshold=-21dB:ratio=2.0:attack=22:release=240:makeup=1.0",
        f"loudnorm=I={target_lufs:.1f}:TP={true_peak_dbtp:.1f}:LRA={lra_lu:.1f}",
    ])
    return ",".join(stages)


def measure_audio_loudness(audio_path: str | Path, *, duration_sec=None, verify_video=False) -> dict[str, Any]:
    """Mide LUFS integrados, LRA, True Peak, Sample Peak y silencios reales vía FFmpeg."""
    path = str(audio_path)
    if not os.path.isfile(path) or os.path.getsize(path) < 128:
        return {"ok": False, "error": "Archivo de audio inexistente o vacío."}

    ff = ffmpeg_executable()
    dur = float(duration_sec if duration_sec is not None else (audio_duration_seconds(path) or 0.0))
    streams = ["-map", "0:v:0", "-map", "0:a:0"] if verify_video else ["-vn"]
    proc = subprocess.run(
        [
            ff, "-hide_banner", "-nostats", "-xerror", "-i", path, *streams,
            "-af", "ebur128=peak=true,silencedetect=n=-42dB:d=0.45",
            "-f", "null", "-",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        timeout=max(120, round(dur * 3)) if verify_video else 120,
    )
    stderr = proc.stderr or ""
    i_matches = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", stderr)
    lra_matches = re.findall(r"LRA:\s*(-?[\d.]+)\s*LU", stderr)
    tp_matches = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", stderr)

    sil_starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", stderr)]
    sil_ends_durs = re.findall(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", stderr)
    silence_spans = []
    for idx, (end_s, dur_s) in enumerate(sil_ends_durs):
        st_s = sil_starts[idx] if idx < len(sil_starts) else max(0.0, float(end_s) - float(dur_s))
        silence_spans.append({
            "start_sec": round(st_s, 3),
            "end_sec": round(float(end_s), 3),
            "duration_sec": round(float(dur_s), 3),
        })
    abnormal_silences = [s for s in silence_spans if s["duration_sec"] >= 2.2]
    total_silence = round(sum(s["duration_sec"] for s in silence_spans), 3)

    integrated_lufs = float(i_matches[-1]) if i_matches else None
    lra_lu = float(lra_matches[-1]) if lra_matches else None
    true_peak_dbtp = float(tp_matches[-1]) if tp_matches else None

    return {
        "ok": proc.returncode == 0 and integrated_lufs is not None and dur > 0,
        **({"decode_ok": proc.returncode == 0, "decode_errors": stderr[-400:] if proc.returncode else ""} if verify_video else {}),
        "duration_sec": round(dur, 3),
        "integrated_lufs": integrated_lufs,
        "lra_lu": lra_lu,
        "true_peak_dbtp": true_peak_dbtp,
        "total_silence_sec": total_silence,
        "silence_ratio": round(total_silence / max(0.1, dur), 4),
        "silence_spans_count": len(silence_spans),
        "abnormal_silences": abnormal_silences,
    }


def prepare_segment_clean_edges(
    in_wav: str | Path,
    out_wav: str | Path,
    *,
    post_pause_sec: float = 0.24,
    sample_rate: int = 44100,
) -> float:
    """Limpia DC offset, aplica micro-fades de 12 ms sin normalizar volumen individualmente y añade pausa natural."""
    dur = float(audio_duration_seconds(str(in_wav)) or 0.0)
    fade_out_st = max(0.0, dur - 0.014)
    pause = max(0.0, min(1.2, float(post_pause_sec or 0.0)))
    filters = ["highpass=f=25:poles=1"]
    if dur > 0.08:
        filters.append(f"afade=t=in:st=0:d=0.012,afade=t=out:st={fade_out_st:.3f}:d=0.012")
    if pause > 0.01:
        filters.append(f"apad=pad_dur={pause:.3f}")
    run_ffmpeg([
        "-y", "-i", str(in_wav),
        "-af", ",".join(filters),
        "-ar", str(sample_rate), "-ac", "1", "-c:a", "pcm_s16le",
        str(out_wav),
    ])
    return float(audio_duration_seconds(str(out_wav)) or (dur + pause))


def stitch_and_master_episode(
    segment_files: list[str | Path],
    pauses_sec: list[float],
    out_wav: str | Path,
    out_mp3: str | Path,
    *,
    target_lufs: float = -16.0,
    true_peak_dbtp: float = -1.5,
    lra_lu: float = 9.0,
    apply_deesser: bool = True,
) -> dict[str, Any]:
    """Une todos los segmentos sin clics preservando su dinámica relativa y masteriza el episodio completo."""
    if not segment_files:
        raise ValueError("No hay segmentos de audio para unir y masterizar.")

    out_wav_p = Path(out_wav)
    out_mp3_p = Path(out_mp3)
    out_wav_p.parent.mkdir(parents=True, exist_ok=True)

    segment_durations: list[float] = []
    with tempfile.TemporaryDirectory(dir=str(out_wav_p.parent)) as tmp_dir:
        tmp = Path(tmp_dir)
        prepared_paths: list[Path] = []
        for idx, seg in enumerate(segment_files):
            pause = pauses_sec[idx] if idx < len(pauses_sec) else 0.22
            # Último segmento lleva cola suave de cierre
            if idx == len(segment_files) - 1:
                pause = max(pause, 0.25)
            prep_wav = tmp / f"seg_{idx:04d}.wav"
            seg_dur = prepare_segment_clean_edges(seg, prep_wav, post_pause_sec=pause)
            segment_durations.append(round(seg_dur, 3))
            prepared_paths.append(prep_wav)

        concat_txt = tmp / "concat.txt"
        concat_txt.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in prepared_paths) + "\n",
            encoding="utf-8",
        )
        raw_joined = tmp / "joined_raw.wav"
        run_ffmpeg([
            "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le",
            str(raw_joined),
        ])

        master_af = build_vocal_master_filter(
            target_lufs=target_lufs,
            true_peak_dbtp=true_peak_dbtp,
            lra_lu=lra_lu,
            apply_deesser=apply_deesser,
        )
        run_ffmpeg([
            "-y", "-i", str(raw_joined),
            "-af", master_af,
            "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le",
            str(out_wav_p),
        ])
        run_ffmpeg([
            "-y", "-i", str(out_wav_p),
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(out_mp3_p),
        ])

    metrics = measure_audio_loudness(out_wav_p)
    return {
        "ok": out_wav_p.is_file() and out_mp3_p.is_file(),
        "out_wav": str(out_wav_p),
        "out_mp3": str(out_mp3_p),
        "segment_durations_sec": segment_durations,
        "mastering_preset": {
            "target_lufs": target_lufs,
            "true_peak_dbtp": true_peak_dbtp,
            "lra_lu": lra_lu,
            "apply_deesser": apply_deesser,
        },
        "loudness_metrics": metrics,
    }


def master_single_file(
    in_audio: str | Path,
    out_wav: str | Path,
    out_mp3: str | Path,
    *,
    target_lufs: float = -16.0,
    true_peak_dbtp: float = -1.5,
    apply_mastering: bool = True,
) -> dict[str, Any]:
    """Masteriza (o convierte respetando original si apply_mastering=False) un único archivo de audio."""
    out_wav_p = Path(out_wav)
    out_mp3_p = Path(out_mp3)
    out_wav_p.parent.mkdir(parents=True, exist_ok=True)
    if apply_mastering:
        af = build_vocal_master_filter(target_lufs=target_lufs, true_peak_dbtp=true_peak_dbtp)
        run_ffmpeg(["-y", "-i", str(in_audio), "-af", af, "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav_p)])
    else:
        run_ffmpeg(["-y", "-i", str(in_audio), "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav_p)])
    run_ffmpeg(["-y", "-i", str(out_wav_p), "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3_p)])
    return {
        "ok": out_wav_p.is_file() and out_mp3_p.is_file(),
        "mastering_applied": apply_mastering,
        "loudness_metrics": measure_audio_loudness(out_wav_p),
    }
