"""Local bounded execution helpers used by the existing multimotor dispatcher."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from f13_render_contract import ROOT, PUBLIC, file_hash, inspect_media, local_asset, render_cache_key


def run_tracked(command, *, project, cwd, env=None, timeout=600, label='F13 render'):
    """Bounded local execution with safe process-tree cleanup on timeout (optional legacy registry)."""
    try:
        import project_state
    except ImportError:
        project_state = None
    if project_state is not None:
        paused, reason = project_state.is_project_paused_or_cancelled(str(project))
        if paused:
            raise RuntimeError('Render pausado/cancelado: ' + reason)
    log_path = Path(project) / ('render_process_' + str(time.time_ns()) + '.log')
    log_stream = log_path.open('w', encoding='utf-8')
    proc = subprocess.Popen(command, cwd=cwd, env=env, stdout=log_stream,
                            stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    original_kill = proc.kill
    def stop_tree():
        if proc.poll() is None:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True, timeout=15,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                original_kill()
    # Never select processes by global name or user browser; stop only this child tree.
    proc.terminate = stop_tree
    key = project_state.register_active_process(str(project), 'montaje', proc, label=label) if project_state is not None else None
    try:
        try:
            proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            stop_tree()
            proc.communicate(timeout=15)
            raise RuntimeError('Timeout de render; árbol del proceso propio cancelado. Evidencia: ' + str(log_path))
        if project_state is not None:
            paused, reason = project_state.is_project_paused_or_cancelled(str(project))
            if paused:
                raise RuntimeError('Render pausado/cancelado: ' + reason)
        log_stream.flush()
        return subprocess.CompletedProcess(command, proc.returncode, log_path.read_text(encoding='utf-8', errors='replace'), '')
    finally:
        log_stream.close()
        if project_state is not None and key is not None:
            project_state.unregister_active_process(str(project), key)


def runner():
    bun = shutil.which('bun') or str(Path.home() / '.bun/bin/bun.exe')
    if not Path(bun).is_file():
        bun = shutil.which('node')
    cli = ROOT / 'node_modules/@remotion/cli/remotion-cli.js'
    if not bun or not cli.is_file():
        raise RuntimeError('Runtime Remotion local no disponible; no se instala automáticamente.')
    return [bun, str(cli)]


def stage_plan(project, timeline, directory, *, muted=False):
    plan = copy.deepcopy(timeline)
    public = Path(directory); public.mkdir(parents=True, exist_ok=True)
    staged = {}
    def stage(ref):
        if not ref:
            return ''
        path = local_asset(project, ref)
        if path not in staged:
            name = f'{len(staged):03d}_{path.name}'
            shutil.copy2(path, public / name)
            staged[path] = name
        return staged[path]
    for segment in plan['segments']:
        for key in ('image_src', 'broll_src', 'pip_image_src', 'compare_image_src', 'cutout_image_src'):
            if segment.get(key):
                segment[key] = stage(segment[key])
        callback = segment.get('callback_flashback') or {}
        if callback.get('imageSrc'):
            callback['imageSrc'] = stage(callback['imageSrc'])
    # Keep sound_execution for the subtitle rail even on muted video chunks.
    # The renderer's muted flag excludes the audio stream without changing cues.
    tracks = plan.get('audio_tracks') or {}
    for key in ('voiceSrc', 'musicSrc', 'sfxMixSrc', 'bgLoopSrc'):
        if plan.get(key):
            plan[key] = stage(plan[key])
    for bus in ('voice', 'music', 'ambient'):
        track = tracks.get(bus) or {}
        if track.get('src'):
            track['src'] = stage(track['src'])
    for acts in (plan.get('musicActs'), (tracks.get('music') or {}).get('acts')):
        if acts:
            for key in ('act1', 'act2', 'act3'):
                if acts.get(key):
                    acts[key] = stage(acts[key])
    for event in (plan.get('sound_execution') or {}).get('events', []):
        if event.get('asset'):
            event['asset'] = stage(event['asset'])
    for event in (tracks.get('sfx') or {}).get('events', []):
        if event.get('sound'):
            event['sound'] = stage(event['sound'] if '/' in event['sound'] else 'sfx/' + event['sound'])
    for segment in plan['segments']:
        for event in segment.get('sfx_triggers') or []:
            if event.get('sound'):
                event['sound'] = stage(event['sound'] if '/' in event['sound'] else 'sfx/' + event['sound'])
    return plan


def render_muted_segment(project, timeline, start_frame, end_frame, output, *, quality='final', timeout=600):
    """Inclusive render window, checked against half-open timeline bounds by caller."""
    scratch = Path(tempfile.mkdtemp(prefix='f13_segment_', dir=project))
    try:
        public = scratch / 'public'
        plan = stage_plan(project, timeline, public, muted=True)
        width, height = plan['width'], plan['height']
        scale = 1.0
        if abs(width / height - 16/9) < .01 and width < 1920:
            plan.update(width=1920, height=1080); scale = width / 1920
        elif abs(height / width - 16/9) < .01 and height < 1920:
            plan.update(width=1080, height=1920); scale = height / 1920
        # All paths now refer to the dedicated public dir, never the active public job.
        props = scratch / 'props.json'; props.write_text(json.dumps({'plan': plan}), encoding='utf-8')
        chrome = os.environ.get('F13_CHROME_PATH') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
        cmd = [runner()[0], str(ROOT / 'scripts/f13_render_segment.mjs'), str(props), str(public),
               str(Path(output).absolute()), chrome, str(start_frame), str(end_frame), str(scale)]
        completed = run_tracked(cmd, project=project, cwd=ROOT, timeout=timeout)
        (scratch / 'render.log').write_text(completed.stdout + completed.stderr, encoding='utf-8')
        if completed.returncode:
            raise RuntimeError('Remotion segment failed: ' + (completed.stderr or completed.stdout)[-600:])
        info = inspect_media(output)
        if info['frames'] != end_frame - start_frame + 1 or info['has_audio']:
            raise ValueError('Remotion produjo un rango o audio inesperado.')
        shutil.rmtree(scratch)
        return {'ok': True, 'output_mp4': str(output), 'streams': info}
    except Exception as exc:
        return {'ok': False, 'error': str(exc), 'evidence_dir': str(scratch)}


def render_master_audio(project, timeline, output):
    from f13_audio_execution import render_check
    errors = render_check(project, timeline, prune_optional=True) if timeline.get('sound_execution') else []
    if errors:
        raise ValueError('; '.join(errors))
    scratch = Path(tempfile.mkdtemp(prefix='f13_audio_', dir=project))
    try:
        public = scratch / 'public'
        plan = stage_plan(project, timeline, public)
        signatures = {p.name: file_hash(p) for p in public.iterdir() if p.is_file()}
        key = render_cache_key(timeline, signatures, engine='remotion_audio', quality='pcm')
        cache = Path(project) / 'render_checkpoints/phase5_audio' / key
        cached_audio = cache / 'master.wav'; manifest = cache / 'verified.json'
        if manifest.is_file() and cached_audio.is_file():
            old = json.loads(manifest.read_text(encoding='utf-8'))
            info = inspect_media(cached_audio)
            if old.get('sha256') == file_hash(cached_audio) and info['has_audio'] and abs(info['duration_sec'] - timeline['duration_frames']/timeline['fps']) < .03:
                shutil.copy2(cached_audio, output)
                shutil.rmtree(scratch)
                return {'ok': True, 'path': str(output), 'consumer':'ReiniciaMaster Phase4',
                        'streams':info, 'mastered':False, 'mix_count':1, 'cache_hit':True, 'cache_key':key}
        props = scratch / 'props.json'; props.write_text(json.dumps({'plan': plan}), encoding='utf-8')
        chrome = os.environ.get('F13_CHROME_PATH') or r'C:\Program Files\Google\Chrome\Application\chrome.exe'
        completed = run_tracked([runner()[0], str(ROOT / 'scripts/f13_render_audio.mjs'), str(props),
                                    str(public), str(output), chrome], project=project, cwd=ROOT, label='F13 mezcla PCM')
        (scratch / 'render.log').write_text(completed.stdout + completed.stderr, encoding='utf-8')
        if completed.returncode:
            raise RuntimeError('Mezcla Remotion PCM falló: ' + (completed.stderr or completed.stdout)[-700:])
        info = inspect_media(output)
        if not info['has_audio'] or abs(info['duration_sec'] - timeline['duration_frames'] / timeline['fps']) > .03:
            raise ValueError('La mezcla PCM no coincide con la autoridad temporal.')
        cache.mkdir(parents=True, exist_ok=True)
        shutil.copy2(output, cached_audio)
        manifest.write_text(json.dumps({'sha256':file_hash(cached_audio), 'streams':info}), encoding='utf-8')
        shutil.rmtree(scratch)
        return {'ok': True, 'path': str(output), 'consumer': 'ReiniciaMaster Phase4', 'streams': info,
                'mastered': False, 'mix_count': 1}
    except Exception as exc:
        return {'ok': False, 'error': str(exc), 'evidence_dir': str(scratch)}


def cached_segment(project, timeline, assets, engine, quality, bounds, output, render):
    key = render_cache_key(timeline, assets, engine=engine, quality=quality, frame_range=bounds)
    directory = Path(project) / 'render_checkpoints/phase5' / key
    directory.mkdir(parents=True, exist_ok=True)
    media = directory / 'segment.mp4'; manifest = directory / 'verified.json'
    if manifest.is_file() and media.is_file():
        try:
            previous = json.loads(manifest.read_text(encoding='utf-8'))
            if previous.get('sha256') == file_hash(media):
                info = inspect_media(media)
                if (info['frames'] == bounds[1] - bounds[0] and not info['has_audio']
                        and (info['width'],info['height']) == (timeline['width'],timeline['height'])
                        and abs(info['fps']-timeline['fps']) < .001):
                    shutil.copy2(media, output)
                    return {'ok': True, 'cache_hit': True, 'cache_key': key, 'streams': info}
        except (ValueError, OSError):
            pass
        # Preserve damaged generated artifacts for diagnosis, then rebuild. Never
        # sweep another revision's checkpoints or an incomplete production job.
        os.replace(media, directory / ('invalid_' + str(time.time_ns()) + '.mp4'))
    partial = directory / ('partial_' + str(time.time_ns()) + '.mp4')
    result = render(str(partial))
    if not result.get('ok'):
        return {**result, 'cache_key': key, 'evidence_dir': str(directory)}
    info = inspect_media(partial)
    if (info['frames'] != bounds[1] - bounds[0] or info['has_audio']
            or (info['width'],info['height']) != (timeline['width'],timeline['height'])
            or abs(info['fps']-timeline['fps']) > .001):
        raise ValueError('Segmento de caché incompatible.')
    os.replace(partial, media)
    manifest.write_text(json.dumps({'sha256': file_hash(media), 'engine_executed': engine,
                                    'bounds': bounds, 'streams': info}, indent=2), encoding='utf-8')
    shutil.copy2(media, output)
    return {**result, 'cache_hit': False, 'cache_key': key, 'streams': info}
