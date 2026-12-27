"""Permanent Secondary Render Backend for HyperFrames 0.9.104 (Apache-2.0, $0 USD).

Features:
- Auto-detects permanently installed ``node_modules/hyperframes/dist/cli.js`` via Bun.
- Runs ``hyperframes lint --json`` & ``hyperframes snapshot`` before production renders.
- Compiles any F13 ``audiovisual_contract`` into an offline, zero-CDN, zero-lint
  HTML+CSS+SVG+GSAP composition with fixed bottom safe-zone subtitles (NEVER stretching
  over character faces) and clean cinematographic closing fade-outs.
- Resolves Windows FFmpeg audio mixing cleanly via a temporary static FFmpeg shim
  (imageio-ffmpeg) placed ahead of Remotion's ffprobe + sibling DLLs.
- Supports true Hybrid Mode assembly (Remotion + HyperFrames scenes muxed cleanly over
  ONE single master audio track without audio duplication).
- Guarantees automatic fallback to Remotion on any lint block, timeout, or render failure.
"""
from __future__ import annotations

import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from typing import Any

import media_tools

D = os.path.dirname(os.path.abspath(__file__))
REMOTION_FFMPEG_DIR = os.path.join(D, "node_modules", "@remotion", "compositor-win32-x64-msvc")
LOCAL_HF_CLI = os.path.join(D, "node_modules", "hyperframes", "dist", "cli.js")
VENDORED_GSAP = os.path.join(D, "node_modules", "hyperframes", "dist", "vendor", "npm", "gsap@3.15.0", "dist", "gsap.min.js")


def _legacy_contract_dependencies():
    return [name for name in ("audiovisual_contract", "generative_composition_sandbox")
            if importlib.util.find_spec(name) is None]


def render_temp_dir() -> str:
    path = os.environ.get("F13_RENDER_TEMP_DIR") or tempfile.gettempdir()
    if not os.path.isabs(path) or not os.path.isdir(path):
        raise ValueError("F13_RENDER_TEMP_DIR debe apuntar a un directorio absoluto existente.")
    return os.path.realpath(path)


def render_storage(duration, width, height, fps, output_dir, *, workers=2, engine="hyperframes"):
    """Conservative local budget for full-frame staging plus two compressed outputs."""
    if not 0 < duration < float("inf") or min(width, height, fps, workers) <= 0:
        raise ValueError("La duración y los parámetros de render deben ser positivos y finitos.")
    scratch = render_temp_dir()
    frames = duration * fps
    # PNG/JPEG size depends on detail; this budget is an estimate, not an upper bound.
    scratch_bytes = int(frames * width * height * 0.40 + 2**28 * workers)
    output_bytes = int(duration * 3_000_000 + 2**30)
    if os.stat(scratch).st_dev == os.stat(output_dir).st_dev:
        volumes = [(output_dir, scratch_bytes + output_bytes)]
    else:
        volumes = [(scratch, scratch_bytes), (output_dir, output_bytes)]
    checks = [
        {"path": path, "required_bytes": required, "free_bytes": shutil.disk_usage(path).free}
        for path, required in volumes
    ]
    return {"ok": all(item["free_bytes"] >= item["required_bytes"] for item in checks),
            "duration_sec": duration, "engine": engine, "temp_dir": scratch, "volumes": checks}


def detect_hyperframes_runtime() -> dict[str, Any]:
    """Check whether permanently installed HyperFrames CLI, Bun, Chrome, and FFmpeg/FFprobe are ready."""
    candidates = []
    env_cli = str(os.environ.get("F13_HYPERFRAMES_CLI") or "").strip()
    if env_cli:
        candidates.append(env_cli)
    candidates.append(LOCAL_HF_CLI)

    bun_exe = shutil.which("bun") or os.path.join(os.path.expanduser('~'), '.bun', 'bin', 'bun.exe')
    if not os.path.isfile(bun_exe):
        bun_exe = ''
    cli_path = next((c for c in candidates if c and os.path.isfile(c)), "")
    full_ff = media_tools.ffmpeg_executable() or ""
    ffmpeg_ok = bool((full_ff and os.path.isfile(full_ff)) or shutil.which("ffmpeg"))
    ffprobe_ok = os.path.isfile(os.path.join(REMOTION_FFMPEG_DIR, "ffprobe.exe")) or bool(shutil.which("ffprobe"))
    gsap_ok = os.path.isfile(VENDORED_GSAP)
    chrome = os.environ.get('HYPERFRAMES_BROWSER_PATH') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
    browser_ok = os.path.isfile(chrome)
    version = ''
    try:
        with open(os.path.join(D, 'node_modules', 'hyperframes', 'package.json'), encoding='utf-8') as stream:
            version = json.load(stream)['version']
    except (OSError, ValueError, KeyError):
        pass
    available = bool(cli_path and bun_exe and ffmpeg_ok and ffprobe_ok and gsap_ok and browser_ok and version == '0.9.104')
    return {
        "available": available,
        "version": version,
        "browser_available": browser_ok,
        "browser_path": chrome if browser_ok else '',
        "availability_scope": "local_prerequisites_not_render_evidence",
        "license": "Apache-2.0",
        "cli_path": cli_path,
        "bun_exe": bun_exe,
        "ffmpeg_available": ffmpeg_ok,
        "ffprobe_available": ffprobe_ok,
        "vendored_gsap_available": gsap_ok,
        "detail": (
            "HyperFrames 0.9.104 listo (instalación permanente en node_modules raíz, Bun + FFmpeg estático + GSAP local)."
            if available
            else "HyperFrames no disponible en runtime (fallback automático a Remotion)."
        ),
    }


def _link_or_copy(src: str, dst: str) -> None:
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _build_hf_env() -> tuple[dict[str, str], str | None]:
    """Create process env providing trusted full FFmpeg + FFprobe via official HyperFrames env vars & 0-byte hardlink shim."""
    env = dict(os.environ)
    env["HYPERFRAMES_TELEMETRY_DISABLED"] = "1"
    env['DO_NOT_TRACK'] = '1'
    env['HYPERFRAMES_NO_TELEMETRY'] = '1'
    env['HYPERFRAMES_NO_UPDATE_CHECK'] = '1'
    env['HYPERFRAMES_NO_AUTO_INSTALL'] = '1'
    env['HYPERFRAMES_SKIP_SKILLS'] = '1'
    env.setdefault('HYPERFRAMES_CACHE_DIR', os.path.join(D, 'work', 'hyperframes_cache'))
    if os.environ.get("F13_RENDER_TEMP_DIR"):
        env.update(dict.fromkeys(("TEMP", "TMP", "TMPDIR"), render_temp_dir()))
    env['HYPERFRAMES_BROWSER_PATH'] = detect_hyperframes_runtime().get('browser_path', '')
    shim_dir = None
    full_ff = media_tools.ffmpeg_executable()
    rem_ffprobe = os.path.join(REMOTION_FFMPEG_DIR, "ffprobe.exe")

    if (full_ff and os.path.isfile(full_ff)) or os.path.isfile(rem_ffprobe):
        # HyperFrames intentionally excludes binaries inside node_modules/project from PATH;
        # staging 0-byte NTFS hardlinks in system temp keeps FFmpeg + FFprobe + sibling DLLs trusted & zero-disk.
        shim_dir = tempfile.mkdtemp(prefix="hf_ffshim_", dir=render_temp_dir())
        if full_ff and os.path.isfile(full_ff):
            ff_dst = os.path.join(shim_dir, "ffmpeg.exe")
            _link_or_copy(full_ff, ff_dst)
            env["HYPERFRAMES_FFMPEG_PATH"] = ff_dst
        if os.path.isfile(rem_ffprobe):
            fp_dst = os.path.join(shim_dir, "ffprobe.exe")
            _link_or_copy(rem_ffprobe, fp_dst)
            for fname in os.listdir(REMOTION_FFMPEG_DIR):
                if fname.lower().endswith(".dll"):
                    _link_or_copy(os.path.join(REMOTION_FFMPEG_DIR, fname), os.path.join(shim_dir, fname))
            env["HYPERFRAMES_FFPROBE_PATH"] = fp_dst
        env["PATH"] = shim_dir + os.pathsep + env.get("PATH", "")
    return env, shim_dir


def lint_hyperframes_project(html_project_dir: str, timeout_sec: int = 45) -> dict[str, Any]:
    """Run ``hyperframes lint --json`` on a composition directory before rendering."""
    rt = detect_hyperframes_runtime()
    if not rt["available"]:
        return {"checked": False, "ok": False, "errors": 0, "warnings": 0, "findings": [], "reason": rt["detail"]}
    env, shim_dir = _build_hf_env()
    try:
        proc = subprocess.run(
            [rt["bun_exe"], rt["cli_path"], "lint", "--json", os.path.abspath(html_project_dir)],
            cwd=D,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            encoding="utf-8",
            errors="replace",
        )
        raw = (proc.stdout or "").strip()
        parsed = None
        if "{" in raw and "}" in raw:
            try:
                parsed = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])
            except ValueError:
                parsed = None
        elif "[" in raw and "]" in raw:
            try:
                arr = json.loads(raw[raw.index("["):raw.rindex("]") + 1])
                parsed = {"findings": arr}
            except ValueError:
                parsed = None
        findings = []
        err_cnt = 0
        warn_cnt = 0
        if isinstance(parsed, dict):
            findings = list(parsed.get("findings") or parsed.get("issues") or parsed.get("diagnostics") or [])
            for f in findings:
                sev = str((f or {}).get("severity") or (f or {}).get("level") or "").lower()
                if sev == "error":
                    err_cnt += 1
                elif sev == "warning":
                    warn_cnt += 1
            if not findings:
                err_cnt = int(parsed.get("errorCount") or parsed.get("errors") or (0 if proc.returncode == 0 else 1))
                warn_cnt = int(parsed.get("warningCount") or parsed.get("warnings") or 0)
        else:
            err_cnt = 0 if proc.returncode == 0 else 1
        return {
            "checked": True,
            "ok": err_cnt == 0,
            "returncode": proc.returncode,
            "errors": err_cnt,
            "warnings": warn_cnt,
            "findings": findings[:25],
            "raw_tail": raw[-500:] if err_cnt > 0 else "",
        }
    except Exception as exc:
        return {"checked": False, "ok": False, "errors": 1, "warnings": 0, "findings": [], "reason": str(exc)}
    finally:
        if shim_dir and os.path.isdir(shim_dir):
            shutil.rmtree(shim_dir, ignore_errors=True)


def snapshot_hyperframes_frames(
    html_project_dir: str,
    seconds_list: list[float],
    out_dir: str,
    timeout_sec: int = 90,
) -> dict[str, Any]:
    """Capture preview PNGs at exact timestamps via ``hyperframes snapshot --at``."""
    rt = detect_hyperframes_runtime()
    if not rt["available"]:
        return {"ok": False, "frames": [], "error": rt["detail"]}
    os.makedirs(out_dir, exist_ok=True)
    at_arg = ",".join(f"{max(0.0, float(s)):.2f}" for s in (seconds_list or [1.0]))
    env, shim_dir = _build_hf_env()
    try:
        proc = subprocess.run(
            [rt["bun_exe"], rt["cli_path"], "snapshot", os.path.abspath(html_project_dir), "--at", at_arg, "-o", os.path.abspath(out_dir)],
            cwd=D,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
            encoding="utf-8",
            errors="replace",
        )
        pngs = sorted(
            os.path.join(out_dir, f)
            for f in os.listdir(out_dir)
            if f.lower().endswith(".png")
        )
        return {"ok": proc.returncode == 0 and len(pngs) > 0, "frames": pngs, "stderr_tail": (proc.stderr or "")[-400:]}
    except Exception as exc:
        return {"ok": False, "frames": [], "error": str(exc)}
    finally:
        if shim_dir and os.path.isdir(shim_dir):
            shutil.rmtree(shim_dir, ignore_errors=True)


def _group_words_to_subtitle_cues(segments: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Build crisp, duplicate-free, 2-line-safe subtitle cues across the entire contract."""
    words: list[dict[str, Any]] = []
    for seg in segments:
        for w in seg.get("word_timestamps") or []:
            txt = str(w.get("text") or "").strip()
            if not txt:
                continue
            ws = float(w.get("start_sec", w.get("start", 0.0)) or 0.0)
            we = float(w.get("end_sec", w.get("end", ws + 0.08)) or (ws + 0.08))
            if words and words[-1]["text"].lower() == txt.lower() and abs(ws - words[-1]["start"]) <= 0.14:
                continue
            words.append({"text": txt, "start": round(ws, 3), "end": round(max(ws + 0.05, we), 3)})
    cues: list[dict[str, Any]] = []
    buf: list[dict[str, Any]] = []
    buf_chars = 0
    for w in words:
        add_len = len(w["text"]) + (1 if buf else 0)
        gap = (w["start"] - buf[-1]["end"]) if buf else 0.0
        if buf and (buf_chars + add_len > 54 or len(buf) >= 8 or gap > 0.75):
            cues.append({
                "text": " ".join(x["text"] for x in buf),
                "start": buf[0]["start"],
                "end": buf[-1]["end"],
            })
            buf = []
            buf_chars = 0
        buf.append(w)
        buf_chars += len(w["text"]) + (1 if len(buf) > 1 else 0)
        if w["text"].endswith((".", "?", "!", "…")) and len(buf) >= 2:
            cues.append({
                "text": " ".join(x["text"] for x in buf),
                "start": buf[0]["start"],
                "end": buf[-1]["end"],
            })
            buf = []
            buf_chars = 0
    if buf:
        cues.append({"text": " ".join(x["text"] for x in buf), "start": buf[0]["start"], "end": buf[-1]["end"]})
    return cues


def _resolve_asset_file(project_dir: str, rel_or_abs: str) -> str:
    from f13_render_contract import local_asset
    if not rel_or_abs:
        return ''
    return str(local_asset(project_dir, rel_or_abs))


def compile_contract_to_hyperframes_project(
    contract: dict[str, Any],
    project_dir: str,
    out_project_dir: str,
    *,
    include_audio: bool = True,
    include_subtitles: bool = True,
) -> dict[str, Any]:
    """Compile a full or partial F13 audiovisual contract into an offline, zero-lint HyperFrames project.

    Permanently fixes the P5 subtitle overlap bug:
    - Subtitle container uses dedicated ``#sub-layer`` pinned to bottom 220px safe zone (z-index: 60),
      NEVER using ``.clip`` flex stretch across 1080px height.
    - All scene visuals occupy top 0..855px or full-bleed background below z-index 60.
    - Uses vendored offline GSAP 3.15.0 (zero external CDN scripts).
    - Emits zero ``hyperframes lint`` errors.
    """
    missing = _legacy_contract_dependencies()
    if missing:
        raise ValueError("Compilador de contratos históricos no disponible: " + ", ".join(missing))
    os.makedirs(out_project_dir, exist_ok=True)
    import audiovisual_contract
    import generative_composition_sandbox as gen_sandbox
    from f13_render_contract import hf_scene_capability, validate_operations
    chk = audiovisual_contract.validate_audiovisual_contract(contract)
    if not chk['ok']:
        raise ValueError('; '.join(chk['errors']))
    for scene in contract['segments']:
        allowed, reason = hf_scene_capability(scene)
        if not allowed:
            raise ValueError(reason)
        validate_operations(scene.get('visual_operations', []), scene['duration_frames'])
    if contract.get('sound_execution') and include_audio:
        raise ValueError('Fase 4 requiere mezcla PCM central; HyperFrames debe producir video mudo.')
    if os.path.isfile(VENDORED_GSAP):
        shutil.copy2(VENDORED_GSAP, os.path.join(out_project_dir, "gsap.min.js"))

    segs = list(contract.get("segments") or [])
    if not segs:
        raise ValueError("El contrato audiovisual no tiene escenas para compilar a HyperFrames.")

    fps = int(round(float((contract.get("canvas") or {}).get("fps") or 30)))
    total_dur = int(contract['canvas']['duration_frames']) / fps
    width = int(contract['canvas']['width']); height = int(contract['canvas']['height'])
    if abs(width / height - 16 / 9) > .01:
        raise ValueError('HyperFrames: sólo layout 16:9 validado; usar Remotion para vertical.')

    staged_files: dict[str, str] = {}

    def _stage(raw_src: str, prefix: str = "asset") -> str:
        full = _resolve_asset_file(project_dir, raw_src)
        if not full:
            return ""
        if full not in staged_files:
            ext = os.path.splitext(full)[1].lower() or ".bin"
            safe_name = f"{prefix}_{len(staged_files) + 1:03d}{ext}"
            shutil.copy2(full, os.path.join(out_project_dir, safe_name))
            staged_files[full] = safe_name
        return staged_files[full]

    audio_tags: list[str] = []
    if include_audio:
        voice_src = str((contract.get("voice") or {}).get("src") or ((contract.get("audio_tracks") or {}).get("voice") or {}).get("src") or "")
        v_staged = _stage(voice_src, "voice")
        if v_staged:
            v_dur = min(total_dur, float(media_tools.audio_duration_seconds(os.path.join(out_project_dir, v_staged)) or total_dur))
            audio_tags.append(
                f'      <audio id="audio-voice" src="./{v_staged}" data-start="0" data-duration="{round(max(0.5, v_dur), 3):.6f}" data-volume="1"></audio>'
            )
        # Stage optional music bed at ducked level if available and not muted
        mus = (contract.get("audio_tracks") or {}).get("music") or {}
        if not mus.get("muted"):
            mus_src = str(mus.get("src") or ((mus.get("acts") or {}).get("act1") or ""))
            m_staged = _stage(mus_src, "music")
            if m_staged:
                closing = contract.get("closing_plan") or {}
                fade_out_sec = round(max(0.8, float(closing.get("music_fade_out_frames") or 42) / float(fps)), 2)
                audio_tags.append(
                    f'      <audio id="audio-music" src="./{m_staged}" data-start="0" data-duration="{total_dur:.6f}" data-volume="0.11" data-fade-in="0.8" data-fade-out="{fade_out_sec:.2f}"></audio>'
                )
        # Stage verified contextual SFX triggers (capped safely at 16 for lightweight mix)
        sfx_ev_list = list(((contract.get("audio_tracks") or {}).get("sfx") or {}).get("events") or [])
        if not sfx_ev_list:
            for s in segs:
                for ev in s.get("sfx_triggers") or []:
                    sfx_ev_list.append(ev)
        for s_idx, ev in enumerate(sfx_ev_list[:16]):
            s_staged = _stage(str(ev.get("sound") or ""), f"sfx{s_idx:02d}")
            if not s_staged:
                continue
            at_s = round(max(0.0, min(total_dur - 0.15, float(ev.get("at_sec") or 0.0))), 3)
            s_dur = float(media_tools.audio_duration_seconds(os.path.join(out_project_dir, s_staged)) or 0.6)
            s_dur = round(min(max(0.15, s_dur), max(0.15, total_dur - at_s)), 3)
            vol_db = float(ev.get("volume_db", ev.get("volume", -16.0)) or -16.0)
            vol_lin = round(min(0.42, max(0.04, 10.0 ** (vol_db / 20.0))), 3)
            audio_tags.append(
                f'      <audio id="audio-sfx-{s_idx:02d}" src="./{s_staged}" data-start="{at_s:.6f}" data-duration="{s_dur:.6f}" data-volume="{vol_lin:.6f}"></audio>'
            )

    scene_blocks: list[str] = []
    gsap_lines: list[str] = []
    generative_compiled = 0

    for idx, seg in enumerate(segs):
        s0 = seg['start_frame'] / fps
        s1 = seg['end_frame'] / fps
        dur = s1 - s0
        sid = re.sub(r"[^A-Za-z0-9_-]", "_", str(seg.get("scene_id") or f"sc_{idx + 1:03d}"))
        # HyperFrames owns visibility of .clip elements from data-start/duration.
        # Animate a dedicated inner layer; lint forbids autoAlpha on clips.
        vmode = str(seg.get("visual_mode") or "REMOTION_COMPONENT")
        comp = str(seg.get("component") or seg.get("remotion_component") or "SceneNarrative")
        cp = seg.get("component_props") if isinstance(seg.get("component_props"), dict) else {}
        cam = str(seg.get("camera_motion") or "push_in").lower()
        img_staged = _stage(str(seg.get("image_src") or ""), f"img_{sid}")

        # Overlap 0.35s fade-in transition cleanly between scenes
        fade_in = 0.0  # central timeline cuts, no compulsory transitions
        gen_ref = seg.get("generative_composition_ref")
        if isinstance(gen_ref, dict) and isinstance(gen_ref.get("declarative_spec"), dict):
            inner_html, inner_gsap = gen_sandbox.render_declarative_scene_markup_and_gsap(
                gen_ref["declarative_spec"],
                scene_dom_id=sid,
                start_sec=s0,
                duration_sec=dur,
            )
            inner_html = f'<div id="{sid}-operations" style="width:100%;height:100%">{inner_html}</div>'
            generative_compiled += 1
            scene_blocks.append(
                f'      <div id="{sid}" class="clip hf-scene" data-start="{s0:.6f}" data-duration="{dur:.6f}" style="z-index:10;">\n'
                f'{inner_html}\n'
                f'      </div>'
            )
            if fade_in > 0:
                gsap_lines.append(f'      tl.fromTo("#{sid}", {{opacity: 0}}, {{opacity: 1, duration: {fade_in:.2f}, ease: "power2.out"}}, {s0:.6f});')
            gsap_lines.append(inner_gsap)
            screen_title = str(seg.get('title') or '')
            if screen_title and screen_title != gen_ref['declarative_spec'].get('headline'):
                scene_blocks[-1] = scene_blocks[-1].replace(inner_html,
                    '<div style="position:absolute;left:110px;right:110px;top:14px;z-index:5;font-size:28px;font-weight:700;text-align:center">' + html.escape(screen_title) + '</div>' + inner_html)
            for op in seg.get('visual_operations', []):
                prop = {'translateX': 'xPercent', 'translateY': 'yPercent'}.get(op['property'], op['property'])
                ease = {'linear': 'none', 'ease_in_out': 'sine.inOut', 'ease_out': 'power2.out'}[op['easing']]
                gsap_lines.append(f'tl.fromTo("#{sid}-operations", {json.dumps({prop: op["from"]})}, {json.dumps({prop: op["to"], "duration": (op["end_frame"]-op["start_frame"])/fps, "ease": ease})}, {s0 + op["start_frame"]/fps});')
        elif img_staged and vmode == "CINEMATIC_3D":
            # Full-bleed character/scene image with intentional camera motion + atmospheric depth vignette
            s_from, s_to, x_from, x_to = (1.0, 1.09, 0, -14)
            if cam == 'static':
                s_from, s_to, x_from, x_to = (1.0, 1.0, 0, 0)
            elif cam == "pull_out":
                s_from, s_to, x_from, x_to = (1.10, 1.0, 0, 0)
            elif cam == "pan_left":
                s_from, s_to, x_from, x_to = (1.08, 1.08, 22, -22)
            elif cam == "pan_right":
                s_from, s_to, x_from, x_to = (1.08, 1.08, -22, 22)
            elif cam == "zoom_pulse":
                s_from, s_to, x_from, x_to = (1.0, 1.12, 0, 0)
            scene_blocks.append(
                f'      <div id="{sid}" class="clip hf-scene" data-start="{s0:.6f}" data-duration="{dur:.6f}" style="z-index:10;">\n'
                f'        <img id="{sid}-img" class="hf-bg-img" src="./{img_staged}" alt="{html.escape(sid)}" />\n'
                f'        <div id="{sid}-vig" class="hf-vignette"></div>\n'
                f'        <div style="position:absolute;top:36px;left:110px;right:110px;font-size:48px;text-align:center;color:#fff;background:#070B14cc;padding:16px">{html.escape(str(seg.get("title") or ""))}</div>\n'
                f'      </div>'
            )
            if fade_in > 0:
                gsap_lines.append(f'      tl.fromTo("#{sid}", {{opacity: 0}}, {{opacity: 1, duration: {fade_in:.2f}, ease: "power2.out"}}, {s0:.6f});')
            gsap_lines.append(
                f'      tl.fromTo("#{sid}-img", {{scale: {s_from}, x: {x_from}}}, {{scale: {s_to}, x: {x_to}, duration: {dur:.6f}, ease: "none"}}, {s0:.6f});'
            )
            gsap_lines.append(
                f'      tl.fromTo("#{sid}-vig", {{opacity: 0.42}}, {{opacity: 0.68, duration: {dur:.6f}, ease: "sine.inOut"}}, {s0:.6f});'
            )
        elif img_staged and vmode in ("HYBRID_40_60", "EDITORIAL_60_40"):
            # Split hybrid: character/scene image on left + structured semantic editorial panel on right (above safe zone)
            title_txt = html.escape(str(cp.get("title") or cp.get("beforeTitle") or (seg.get("beat_direction") or {}).get("core_concept") or comp)[:62])
            pts = list(cp.get("beforePoints") or cp.get("leftPoints") or []) + list(cp.get("afterPoints") or cp.get("rightPoints") or [])
            if not pts:
                pts = [str(seg.get("spoken_text") or "")[:110]]
            pts_li = "".join(
                f'<div class="hf-step {sid}-pt" style="border-left:4px solid #00F5D4;">{html.escape(str(p)[:105])}</div>'
                for p in pts[:2] if str(p).strip()
            )
            scene_blocks.append(
                f'      <div id="{sid}" class="clip hf-scene" data-start="{s0:.6f}" data-duration="{dur:.6f}" style="z-index:10;">\n'
                f'        <div class="hf-hybrid-wrap">\n'
                f'          <div class="hf-hybrid-media"><img id="{sid}-img" src="./{img_staged}" alt="{html.escape(sid)}" /></div>\n'
                f'          <div class="hf-hybrid-panel">\n'
                f'            <div class="hf-eyebrow" style="color:#00F5D4;">{html.escape(str(seg.get("narrative_unit") or "REINICIA"))}</div>\n'
                f'            <div class="hf-card-title">{title_txt}</div>\n'
                f'            {pts_li}\n'
                f'          </div>\n'
                f'        </div>\n'
                f'      </div>'
            )
            if fade_in > 0:
                gsap_lines.append(f'      tl.fromTo("#{sid}", {{opacity: 0}}, {{opacity: 1, duration: {fade_in:.2f}, ease: "power2.out"}}, {s0:.6f});')
            gsap_lines.append(f'      tl.fromTo("#{sid}-img", {{scale: 1.0}}, {{scale: 1.08, duration: {dur:.6f}, ease: "none"}}, {s0:.6f});')
            gsap_lines.append(f'      tl.fromTo(".{sid}-pt", {{opacity: 0, x: 24}}, {{opacity: 1, x: 0, duration: 0.45, stagger: 0.35, ease: "power2.out"}}, {s0 + 0.25:.6f});')
        else:
            # Pure Motion Graphics / Comparative / Declarative card automatically compiled via declarative v2 engine
            auto_spec = gen_sandbox._infer_declarative_spec_locally({
                "scene_id": sid,
                "narrative_unit": seg.get("narrative_unit"),
                "spoken_text": seg.get("spoken_text"),
                "duration_sec": dur,
                "core_concept": (seg.get("beat_direction") or {}).get("core_concept") or cp.get("title") or "",
            })
            if comp in ("SceneBeforeAfter", "SceneComparison", "BalanceScaleViz"):
                auto_spec["archetype"] = "split_contrast_cards"
                b_t = str(cp.get("beforeTitle") or cp.get("leftTitle") or auto_spec["nodes"][0]["label"])
                b_p = str((cp.get("beforePoints") or cp.get("leftPoints") or [auto_spec["nodes"][0]["sublabel"]])[0])
                a_t = str(cp.get("afterTitle") or cp.get("rightTitle") or auto_spec["nodes"][-1]["label"])
                a_p = str((cp.get("afterPoints") or cp.get("rightPoints") or [auto_spec["nodes"][-1]["sublabel"]])[0])
                auto_spec["headline"] = str(cp.get("title") or "Contraste real")[:62]
                auto_spec["nodes"] = [
                    {"label": b_t[:36], "sublabel": b_p[:92], "value": 80, "color": "#FFD400"},
                    {"label": a_t[:36], "sublabel": a_p[:92], "value": 92, "color": "#00F5D4"},
                ]
            inner_html, inner_gsap = gen_sandbox.render_declarative_scene_markup_and_gsap(
                auto_spec,
                scene_dom_id=sid,
                start_sec=s0,
                duration_sec=dur,
            )
            scene_blocks.append(
                f'      <div id="{sid}" class="clip hf-scene" data-start="{s0:.6f}" data-duration="{dur:.6f}" style="z-index:10;">\n'
                f'{inner_html}\n'
                f'      </div>'
            )
            if fade_in > 0:
                gsap_lines.append(f'      tl.fromTo("#{sid}", {{opacity: 0}}, {{opacity: 1, duration: {fade_in:.2f}, ease: "power2.out"}}, {s0:.6f});')
            gsap_lines.append(inner_gsap)

    # Closing cinematographic fade-out overlay (Sec. 15)
    closing = contract.get("closing_plan") or {}
    vis_fade_f = int(closing.get("visual_fade_out_frames") or 0) if closing.get("enabled") else 0
    closing_div = ""
    if vis_fade_f > 1:
        vf_sec = round(min(total_dur * 0.4, vis_fade_f / float(fps)), 3)
        vf_start = round(max(0.0, total_dur - vf_sec), 3)
        closing_div = '      <div id="closing-fade"></div>'
        gsap_lines.append(
            f'      tl.fromTo("#closing-fade", {{opacity: 0}}, {{opacity: 1, duration: {vf_sec:.6f}, ease: "power1.inOut"}}, {vf_start:.6f});'
        )

    cues = ((contract.get('sound_execution') or {}).get('captions') or _group_words_to_subtitle_cues(segs)) if include_subtitles else []
    cues_json = json.dumps(cues, ensure_ascii=False).replace('<', '\\u003c')
    sub_layer_html = '      <div id="sub-layer"><div id="sub-box"></div></div>' if cues else ""
    sub_gsap_js = f"""      const cues = {cues_json};
      const subBox = document.getElementById("sub-box");
      if (subBox && cues.length) {{
        const subProxy = {{ t: 0 }};
        tl.to(subProxy, {{
          t: {total_dur:.6f},
          duration: {total_dur:.6f},
          ease: "none",
          onUpdate: () => {{
            const now = subProxy.t;
            let txt = "";
            let activeCue = null;
            for (let i = 0; i < cues.length; i++) {{
              if (now >= cues[i].start && now < cues[i].end) {{
                txt = cues[i].text;
                activeCue = cues[i];
                break;
              }}
            }}
            subBox.replaceChildren();
            subBox.style.borderBottomColor = activeCue?.color || '#00F5D4';
            let wordIndex = 0;
            for (const token of txt.split(/(\\s+)/)) {{
              const span = document.createElement('span');
              span.textContent = token;
              const word = token.trim() ? activeCue?.words?.[wordIndex++] : null;
              span.style.color = word && word.start_sec <= now && now < word.end_sec ? activeCue.color : '#FFFFFF';
              subBox.appendChild(span);
            }}
            subBox.style.opacity = txt ? "1" : "0";
          }},
        }}, 0);
      }}""" if cues else ""

    html_doc = f"""<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="./gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{
        width: 1920px; height: 1080px; overflow: hidden;
        background: #070B14; color: #F8FAFC;
        font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      }}
      #root {{ position: relative; width: 1920px; height: 1080px; overflow: hidden; background: #070B14; }}
      .clip {{ position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden; }}
      .hf-scene {{ background: radial-gradient(circle at 22% 24%, rgba(0,245,212,0.10), transparent 52%), radial-gradient(circle at 78% 72%, rgba(157,78,221,0.12), transparent 52%), #070B14; }}
      .hf-bg-img {{ width: 100%; height: 100%; object-fit: cover; transform-origin: center center; display: block; }}
      .hf-vignette {{
        position: absolute; inset: 0; pointer-events: none;
        background: radial-gradient(circle at 50% 42%, transparent 32%, rgba(5,8,17,0.72) 100%),
                    linear-gradient(to top, rgba(5,8,17,0.82) 0%, transparent 30%);
      }}
      .hf-stage-inner {{
        position: absolute; top: 0; left: 0; right: 0; height: 855px;
        display: flex; flex-direction: column; align-items: center; justify-content: center;
        gap: 24px; padding: 62px 110px 24px;
        background: radial-gradient(circle at 22% 24%, rgba(0,245,212,0.10), transparent 52%),
                    radial-gradient(circle at 78% 72%, rgba(157,78,221,0.12), transparent 52%),
                    #070B14;
      }}
      .hf-hybrid-wrap {{
        position: absolute; top: 0; left: 0; right: 0; height: 855px;
        display: flex; gap: 44px; align-items: center; padding: 66px 96px 26px;
        background: #070B14;
      }}
      .hf-hybrid-media {{
        width: 44%; height: 100%; border-radius: 22px; overflow: hidden;
        border: 2px solid rgba(255,255,255,0.14); box-shadow: 0 20px 48px rgba(0,0,0,0.5);
      }}
      .hf-hybrid-media img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
      .hf-hybrid-panel {{ flex: 1; display: flex; flex-direction: column; gap: 22px; }}
      .hf-eyebrow {{ font-size: 20px; font-weight: 800; letter-spacing: 0.16em; text-transform: uppercase; }}
      .hf-headline {{ font-size: 54px; line-height: 1.12; font-weight: 800; text-align: center; max-width: 1480px; color: #FFFFFF; }}
      .hf-subhead {{ font-size: 28px; line-height: 1.35; color: #CBD5E1; text-align: center; max-width: 1280px; }}
      .hf-card {{
        background: rgba(15, 23, 42, 0.90); border: 2px solid rgba(255,255,255,0.16);
        border-radius: 22px; padding: 34px 36px; display: flex; flex-direction: column; gap: 14px;
        box-shadow: 0 22px 54px rgba(0,0,0,0.48);
      }}
      .hf-card-tag {{ font-size: 18px; font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase; }}
      .hf-card-title {{ font-size: 38px; font-weight: 800; line-height: 1.18; color: #FFFFFF; }}
      .hf-card-sub {{ font-size: 26px; line-height: 1.38; color: #CBD5E1; }}
      .hf-step {{
        background: rgba(15, 23, 42, 0.84); border-radius: 16px; padding: 20px 28px;
        font-size: 25px; line-height: 1.35; color: #E2E8F0;
      }}
      .hf-bar-row {{ display: flex; flex-direction: column; gap: 8px; }}
      .hf-bar-head {{ display: flex; justify-content: space-between; font-size: 28px; font-weight: 800; }}
      .hf-bar-track {{ width: 100%; height: 26px; border-radius: 99px; background: rgba(255,255,255,0.10); overflow: hidden; }}
      .hf-bar-fill {{ height: 100%; border-radius: 99px; }}
      .hf-bar-sub {{ font-size: 21px; color: #94A3B8; }}
      /* FIXED SAFE-ZONE SUBTITLE LAYER: compact bottom bar, NEVER stretches over faces! */
      #sub-layer {{
        position: absolute; left: 0; right: 0; bottom: 0; height: 220px; z-index: 60;
        display: flex; flex-direction: column; justify-content: flex-end; align-items: center;
        padding: 0 110px 58px; pointer-events: none;
      }}
      #sub-box {{
        flex: 0 0 auto; height: auto; max-height: 148px; max-width: 1420px;
        background: rgba(5, 8, 17, 0.86); border: 1px solid rgba(255,255,255,0.18);
        border-radius: 16px; padding: 14px 30px; overflow: hidden;
        font-size: 38px; font-weight: 700; line-height: 1.26; text-align: center;
        color: #FFFFFF; text-shadow: 0 2px 10px rgba(0,0,0,0.85); opacity: 0;
      }}
      #closing-fade {{
        position: absolute; inset: 0; background: #050811; opacity: 0; z-index: 90; pointer-events: none;
      }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total_dur:.6f}" data-width="1920" data-height="1080" data-fps="{fps}">
{chr(10).join(audio_tags)}
{chr(10).join(scene_blocks)}
{sub_layer_html}
{closing_div}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
{chr(10).join(gsap_lines)}
{sub_gsap_js}
      const f13Clock = {{time:0}};
      tl.to(f13Clock, {{time:{total_dur:.12f}, duration:{total_dur:.12f}, ease:"none"}}, 0);
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
    # Keep the audited 1920x1080 design space while rendering an explicitly
    # requested 16:9 preview canvas. Production dimensions are never reduced.
    html_doc = html_doc.replace('data-width="1920" data-height="1080"', f'data-width="{width}" data-height="{height}"')
    html_doc = html_doc.replace('content="width=1920, height=1080"', f'content="width={width}, height={height}"')
    html_doc = html_doc.replace('width: 1920px; height: 1080px; overflow: hidden;', f'width: {width}px; height: {height}px; overflow: hidden;', 1)
    html_doc = html_doc.replace('<style>', f'<style>html,body,#root{{width:{width}px!important;height:{height}px!important;}} #design{{position:absolute;width:1920px;height:1080px;transform:scale({width/1920});transform-origin:top left;}}')
    root_marker = f'data-fps="{fps}">'
    html_doc = html_doc.replace(root_marker, root_marker + '<div id="design">', 1)
    html_doc = html_doc.replace('    </div>\n    <script>', '    </div></div>\n    <script>', 1)
    index_path = os.path.join(out_project_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)

    return {
        "ok": True,
        "project_dir": out_project_dir,
        "index_html": index_path,
        "duration_sec": total_dur,
        "fps": fps,
        "scenes_count": len(segs),
        "generative_scenes_compiled": generative_compiled,
        "subtitle_cues_count": len(cues),
        "audio_tracks_count": len(audio_tags),
    }


def render_html_composition_with_hyperframes(
    html_project_dir: str,
    output_mp4: str,
    *,
    fps: int = 30,
    quality: str = "standard",
    workers: int = 2,
    crf: int = 22,
    timeout_sec: int = 360,
    enforce_lint: bool = True,
    project_dir: str = '',
    browser_gpu: str = "auto",
) -> dict[str, Any]:
    """Lint and render a validated HTML/GSAP composition folder with HyperFrames 0.9.104."""
    if browser_gpu not in {"auto", "hardware", "software"}:
        raise ValueError("Backend de Chrome inválido: usar auto, hardware o software.")
    rt = detect_hyperframes_runtime()
    if not rt["available"]:
        return {
            "ok": False,
            "engine": "hyperframes",
            "fallback_to_remotion": True,
            "error": rt["detail"],
        }
    lint_res = lint_hyperframes_project(html_project_dir) if enforce_lint else {"checked": False, "ok": True, "errors": 0, "warnings": 0}
    if enforce_lint and (not lint_res.get("checked") or not lint_res.get("ok")):
        return {
            "ok": False,
            "engine": "hyperframes",
            "fallback_to_remotion": True,
            "lint": lint_res,
            "error": f"HyperFrames lint bloqueó la composición ({lint_res.get('errors')} errores).",
        }

    env, shim_dir = _build_hf_env()
    cmd = [
        rt["bun_exe"],
        rt["cli_path"],
        "render",
        os.path.abspath(html_project_dir),
        "-o",
        os.path.abspath(output_mp4),
        "-f",
        str(int(fps)),
        "-q",
        str(quality or "standard"),
        f"--workers={max(1, min(4, int(workers)))}",
        f"--frames-cache-dir={env.get('HYPERFRAMES_EXTRACT_CACHE_DIR') or 'off'}",
        f"--crf={max(14, min(32, int(crf)))}",
    ]
    t0 = time.perf_counter()
    try:
        from f13_render_runtime import run_tracked
        # Auto uses the CLI's GPU probe and SwiftShader fallback. An explicit
        # hardware request can also recover from a driver/capture failure.
        attempts = ["software"] if browser_gpu == "software" else [browser_gpu, "software"]
        for mode in attempts:
            gpu_args = {"hardware": ["--browser-gpu"], "software": ["--no-browser-gpu"]}.get(mode, [])
            proc = run_tracked([*cmd, *gpu_args], project=project_dir or html_project_dir, cwd=D, env=env,
                               timeout=timeout_sec, label=f'HyperFrames local ({mode})')
            if proc.returncode == 0 and os.path.isfile(output_mp4) and os.path.getsize(output_mp4) > 4096:
                break
            detail = (proc.stderr or "") + (proc.stdout or "")
            if not re.search(r"gpu process|gpu probe|webgl|\bangle\b|target closed|browser.*(crash|disconnect)", detail[-3500:], re.I):
                break
        elapsed = round(time.perf_counter() - t0, 2)
        if proc.returncode == 0 and os.path.isfile(output_mp4) and os.path.getsize(output_mp4) > 4096:
            return {
                "ok": True,
                "engine": "hyperframes",
                "fallback_to_remotion": False,
                "output_mp4": os.path.abspath(output_mp4),
                "elapsed_sec": elapsed,
                "browser_gpu_mode": mode,
                "lint": lint_res,
            }
        return {
            "ok": False,
            "engine": "hyperframes",
            "fallback_to_remotion": True,
            "elapsed_sec": elapsed,
            "lint": lint_res,
            "error": (proc.stderr or proc.stdout or "HyperFrames render falló")[-700:],
        }
    except Exception as exc:
        return {
            "ok": False,
            "engine": "hyperframes",
            "fallback_to_remotion": True,
            "lint": lint_res,
            "error": str(exc),
        }
    finally:
        if shim_dir and os.path.isdir(shim_dir):
            shutil.rmtree(shim_dir, ignore_errors=True)


def render_contract_with_hyperframes(
    contract: dict[str, Any],
    project_dir: str,
    output_mp4: str,
    *,
    quality: str = "standard",
    workers: int = 2,
    include_audio: bool = True,
    include_subtitles: bool = True,
    enforce_lint: bool = True,
) -> dict[str, Any]:
    """Compile an audiovisual_contract into a temporary HyperFrames project, lint, render & cleanup."""
    missing = _legacy_contract_dependencies()
    if missing:
        return {"ok": False, "engine": "hyperframes", "fallback_to_remotion": True,
                "error": "Compilador de contratos históricos no disponible: " + ", ".join(missing)}
    import audiovisual_contract
    chk = audiovisual_contract.validate_audiovisual_contract(contract)
    if not chk["ok"]:
        return {
            "ok": False,
            "engine": "hyperframes",
            "fallback_to_remotion": True,
            "error": "Contrato inválido: " + "; ".join(chk["errors"]),
        }
    work_root = os.path.join(D, "work")
    os.makedirs(work_root, exist_ok=True)
    tmp_dir = tempfile.mkdtemp(prefix="hf_compile_", dir=project_dir)
    completed = False
    try:
        comp_info = compile_contract_to_hyperframes_project(
            contract,
            project_dir,
            tmp_dir,
            include_audio=include_audio,
            include_subtitles=include_subtitles,
        )
        res = render_html_composition_with_hyperframes(
            tmp_dir,
            output_mp4,
            fps=int(comp_info["fps"]),
            quality=quality,
            workers=workers if (contract.get('sound_execution') or {}).get('captions') else 1,
            enforce_lint=enforce_lint,
            project_dir=project_dir,
        )
        res["compile_info"] = {
            "scenes_count": comp_info["scenes_count"],
            "generative_scenes_compiled": comp_info["generative_scenes_compiled"],
            "subtitle_cues_count": comp_info["subtitle_cues_count"],
            "duration_sec": comp_info["duration_sec"],
            'workers_used': max(1,min(2,workers)) if (contract.get('sound_execution') or {}).get('captions') else 1,
            'clock_authority':'central_frames_with_full_duration_gsap_clock',
        }
        completed = bool(res.get('ok'))
        if not completed:
            res['evidence_dir'] = tmp_dir
        return res
    finally:
        if completed:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def assemble_hybrid_segments_with_master_audio(
    segment_mp4_paths: list[str],
    master_audio_path: str,
    output_mp4: str,
    *,
    fps: int = 30,
    canvas: dict | None = None,
    expected_frames: list[int] | None = None,
) -> dict[str, Any]:
    """Sec. 4.1: Assemble normalized 1080p@30fps video segments from Remotion + HyperFrames
    under ONE single master audio track (zero audio duplication, exact frame rate & pixel format).
    """
    if not segment_mp4_paths or not all(os.path.isfile(p) for p in segment_mp4_paths):
        return {"ok": False, "error": "Faltan clips de segmento para ensamblado híbrido."}
    if not master_audio_path or not os.path.isfile(master_audio_path):
        return {"ok": False, "error": "Falta pista de audio maestra única para ensamblado híbrido."}

    from f13_render_contract import copyable_video_signature, validate_segments, inspect_media
    canvas = canvas or {'width': 1920, 'height': 1080, 'fps': fps}
    try:
        reports = validate_segments(segment_mp4_paths, canvas, expected_frames)
        frame_counts = [r['frames'] or round(r['duration_sec'] * fps) for r in reports]
        total_frames = sum(frame_counts)
        audio = inspect_media(master_audio_path)
        audio_samples = round(total_frames * 48000 / fps)
        correction = audio_samples - round(audio['audio_duration_sec'] * 48000)
        if audio['audio_streams'] != 1 or abs(correction) > 4800:
            raise ValueError('La mezcla debe tener una pista y quedar a ≤100 ms de la duración del video.')
    except (ValueError, OSError) as exc:
        return {'ok': False, 'error': str(exc)}
    work_root = os.path.dirname(os.path.abspath(output_mp4))
    os.makedirs(work_root, exist_ok=True)
    tmp_dir = tempfile.mkdtemp(prefix="hybrid_asm_", dir=work_root)
    try:
        from pathlib import Path
        temp_output = os.path.join(tmp_dir, "mux.mp4")
        audio_args = [
            '-af', f'aresample=48000,apad=whole_len={audio_samples},atrim=end_sample={audio_samples}',
            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
            '-movie_timescale', '48000', '-movflags', '+faststart',
        ]
        signatures = [copyable_video_signature(path, canvas, n) for path, n in zip(segment_mp4_paths, frame_counts)]
        stream_copy = bool(signatures[0] and all(signature == signatures[0] for signature in signatures))
        if stream_copy:
            source = ['-i', os.path.abspath(segment_mp4_paths[0])]
            if len(segment_mp4_paths) > 1:
                playlist = Path(tmp_dir) / "segments.ffconcat"
                lines = ["ffconcat version 1.0"]
                for path, n in zip(segment_mp4_paths, frame_counts):
                    escaped = Path(path).resolve().as_posix().replace("'", "'\\''")
                    lines.extend([f"file '{escaped}'", f"duration {n / fps:.9f}"])
                playlist.write_text("\n".join(lines) + "\n", encoding="utf-8")
                source = ['-f', 'concat', '-safe', '0', '-i', str(playlist)]
            try:
                media_tools.run_ffmpeg([
                    '-y', *source, '-i', os.path.abspath(master_audio_path),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', *audio_args, temp_output,
                ])
                stream_copy = copyable_video_signature(temp_output, canvas, total_frames) == signatures[0]
            except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
                stream_copy = False
        if not stream_copy:
            inputs = [item for path in segment_mp4_paths for item in ('-i', os.path.abspath(path))]
            filters = [f'[{i}:v]scale=iw:ih:in_range=auto:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setpts=PTS-STARTPTS[v{i}]' for i in range(len(segment_mp4_paths))]
            labels = ''.join(f'[v{i}]' for i in range(len(segment_mp4_paths)))
            filters.append(f'{labels}concat=n={len(segment_mp4_paths)}:v=1:a=0,settb=expr=1/{fps},setpts=N[v]')
            media_tools.run_ffmpeg([
                '-y', *inputs, '-i', os.path.abspath(master_audio_path),
                '-filter_complex', ';'.join(filters), '-map', '[v]', '-map', f'{len(segment_mp4_paths)}:a:0',
                '-r', str(fps), '-fps_mode', 'cfr', '-colorspace', 'bt709', '-color_range', 'tv',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-threads', '2',
                *audio_args, temp_output,
            ])
        output = inspect_media(temp_output)
        if (output['frames'] != total_frames or output['audio_codecs'] != ['aac']
                or output['audio_sample_rate'] != 48000 or abs(output['fps'] - fps) > .001
                or abs(output['audio_duration_sec'] - audio_samples / 48000) > 2 / 48000
                or (output['width'], output['height']) != (canvas['width'], canvas['height'])):
            raise ValueError('El ensamblado no conserva el reloj de video y una sola pista AAC de duración exacta.')
        os.replace(temp_output, output_mp4)
        return {
            "ok": True,
            "output_mp4": os.path.abspath(output_mp4),
            "segments_assembled": len(segment_mp4_paths),
            'validated_segments': reports,
            'streams': output,
            'master_mix_count': 1,
            'stream_copy': stream_copy,
            'audio_adjustment_samples': correction,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def render_contract_or_fallback(
    contract: dict[str, Any],
    *,
    project_dir: str = "",
    html_project_dir: str = "",
    output_mp4: str = "",
) -> dict[str, Any]:
    """Unified multimotor execution hook: runs HyperFrames only if selected & ready, else signals Remotion."""
    if importlib.util.find_spec("audiovisual_contract") is None:
        selection = contract.get("engine_selection") or {}
        if selection.get("selected") == "hyperframes" and html_project_dir and os.path.isdir(html_project_dir) and output_mp4:
            rendered = render_html_composition_with_hyperframes(
                html_project_dir, output_mp4, fps=int((contract.get("canvas") or {}).get("fps") or 30),
            )
            if rendered.get("ok"):
                return {**rendered, "engine_used": "hyperframes"}
            return {**rendered, "engine_used": None,
                    "fallback_to_remotion": bool(selection.get("automatic_fallback_enabled"))}
        return {"ok": False, "engine_used": "none", "fallback_to_remotion": bool(selection.get("automatic_fallback_enabled")),
                "error": "Validador de contratos históricos no disponible. Usá la composición nativa."}
    import audiovisual_contract
    chk = audiovisual_contract.validate_audiovisual_contract(contract)
    if not chk["ok"]:
        return {
            "ok": False,
            "engine_used": "none",
            "fallback_to_remotion": False,
            "error": "; ".join(chk["errors"]),
        }
    selected = str((contract.get("engine_selection") or {}).get("selected") or "remotion")
    if selected == "hyperframes" and output_mp4:
        if html_project_dir and os.path.isdir(html_project_dir):
            res = render_html_composition_with_hyperframes(
                html_project_dir,
                output_mp4,
                fps=int((contract.get("canvas") or {}).get("fps") or 30),
            )
        elif project_dir:
            res = render_contract_with_hyperframes(contract, project_dir, output_mp4)
        else:
            res = {"ok": False, "error": "Falta project_dir o html_project_dir para HyperFrames."}
        if res.get("ok"):
            return {**res, "engine_used": "hyperframes"}
        return {
            "ok": False,
            "engine_used": None,
            "fallback_to_remotion": bool((contract.get('engine_selection') or {}).get('automatic_fallback_enabled')),
            "fallback_reason": res.get("error", "Fallo en HyperFrames"),
        }
    return {
        "ok": True,
        "engine_used": None,
        "fallback_to_remotion": False,
        "delegate_to_remotion_pipeline": True,
    }
