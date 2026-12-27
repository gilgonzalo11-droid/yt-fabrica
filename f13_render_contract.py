"""Executable capability/temporal boundary shared by the existing render engines.

No creative code, provider calls or production-memory writes live here. Frame ranges
are half-open; the central timeline remains the only temporal authority.
"""
from fractions import Fraction
import hashlib
import importlib.util
import json
from math import isfinite
from pathlib import Path
import re
import subprocess
import sys
from types import CodeType

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / 'remotion/public'
OP_RANGES = {'scale': (.8, 1.3), 'translateX': (-10, 10), 'translateY': (-10, 10),
             'rotate': (-8, 8), 'opacity': (0, 1)}
EASES = ('linear', 'ease_in_out', 'ease_out')


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    allow_nan=False, separators=(',', ':')).encode()).hexdigest()


def file_hash(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _code_value(value):
    """Stable semantic fingerprint, independent of marshal reference-count flags."""
    if isinstance(value, CodeType):
        return {'bytecode':value.co_code.hex(), 'constants':[_code_value(x) for x in value.co_consts],
                'names':value.co_names, 'locals':value.co_varnames, 'freevars':value.co_freevars,
                'cells':value.co_cellvars, 'flags':value.co_flags,
                'args':(value.co_argcount,value.co_posonlyargcount,value.co_kwonlyargcount)}
    if isinstance(value, bytes):
        return {'bytes':value.hex()}
    if isinstance(value, (tuple,list)):
        return [_code_value(x) for x in value]
    if isinstance(value, frozenset):
        return {'frozenset':sorted((_code_value(x) for x in value),key=repr)}
    if value is None or type(value) in (str,int,float,bool):
        return value
    return {'literal':repr(value)}


def local_asset(project, ref):
    """Only episode/public files, no traversal, remote URLs, junctions or symlinks."""
    if not isinstance(ref, str) or not ref or '\x00' in ref or re.search(r'^[a-z]+://|^data:', ref, re.I):
        raise ValueError('Recurso local inválido.')
    p = Path(ref)
    if '..' in p.parts or ref.startswith(('\\\\', '//')):
        raise ValueError('Ruta de recurso no autorizada.')
    project = Path(project).absolute()
    candidates = [p] if p.is_absolute() else [project / p, PUBLIC / p]
    existing = []
    for candidate in candidates:
        for part in (candidate, *candidate.parents):
            if part.is_symlink() or (hasattr(part, 'is_junction') and part.is_junction()):
                raise ValueError('Recurso redirigido.')
        resolved = candidate.resolve()
        if not any(resolved.is_relative_to(root.resolve()) for root in (project, PUBLIC)):
            raise ValueError('Recurso fuera del expediente o biblioteca pública.')
        if candidate.is_file() and candidate.stat().st_size:
            existing.append(resolved)
    if existing:
        if len({file_hash(path) for path in existing}) > 1:
            raise ValueError('Referencia ambigua entre expediente y biblioteca: ' + ref)
        return existing[0]
    raise ValueError('Recurso obligatorio ausente: ' + ref)


def validate_operations(operations, duration_frames):
    if not isinstance(operations, list) or len(operations) > 8:
        raise ValueError('Operaciones declarativas inválidas o excesivas.')
    seen = set()
    for op in operations:
        if not isinstance(op, dict) or set(op) != {'property', 'from', 'to', 'start_frame', 'end_frame', 'easing'}:
            raise ValueError('Esquema de operación declarativa inválido.')
        prop = op['property']
        if prop not in OP_RANGES or prop in seen or op['easing'] not in EASES:
            raise ValueError('Propiedad/curva inexistente o propiedad duplicada.')
        seen.add(prop)
        lo, hi = OP_RANGES[prop]
        if not all(type(op[k]) in (float, int) and isfinite(op[k]) and lo <= op[k] <= hi for k in ('from', 'to')):
            raise ValueError('Transformación fuera de rango.')
        if prop == 'opacity' and op['from'] == op['to'] == 0:
            raise ValueError('Una operación no puede ocultar toda la escena.')
        if not (type(op['start_frame']) is int and type(op['end_frame']) is int
                and 0 <= op['start_frame'] < op['end_frame'] <= duration_frames):
            raise ValueError('Operación fuera de la duración aprobada.')
    return operations


def attach_declarative_direction(timeline):
    """Shared by all director entry points before the existing render preflight."""
    for segment in timeline['segments']:
        decision = segment.get('semantic_direction') or {}
        if 'visual_operations' in decision:
            segment['visual_operations'] = validate_operations(decision['visual_operations'], segment['duration_frames'])
        if 'generative_spec' in decision:
            if importlib.util.find_spec('generative_composition_sandbox') is None:
                raise ValueError('Validador generativo histórico no disponible. Usá composición nativa.')
            from generative_composition_sandbox import validate_declarative_spec
            checked = validate_declarative_spec(decision['generative_spec'])
            if not checked['ok']:
                raise ValueError('; '.join(checked['errors']))
            spec = checked['normalized']
            if abs(spec['duration_sec'] - segment['duration_frames']/timeline['fps']) > 1/timeline['fps']:
                raise ValueError('Duración generativa incompatible con el beat aprobado.')
            segment['generative_composition_ref'] = {'kind':'html', 'scene_id':segment['scene_id'],
                'declarative_spec':spec, 'fallback_authorized':decision.get('fallback_authorized', False)}
    return timeline


def hf_scene_capability(segment):
    """Only an explicit declarative composition has equivalence in HyperFrames.

    A React scene is never silently replaced by the backend's historical generic
    HTML card. Callback/clip/character media and typography remain Remotion-only.
    """
    ref = segment.get('generative_composition_ref')
    if not ref and segment.get('visual_mode') == 'CINEMATIC_3D':
        still = str(segment.get('image_src') or '')
        camera = segment.get('camera_motion') or 'push_in'
        if (Path(still).suffix.lower() in ('.png','.jpg','.jpeg','.webp')
                and camera in ('static','push_in','pull_out','pan_left','pan_right','zoom_pulse')
                and not segment.get('visual_operations')
                and not any(segment.get(key) for key in ('visual_decision','callback_flashback','compare_image_src','broll_src','pip_image_src','cutout_image_src'))):
            return True, 'Capacidad histórica HTML: imagen local con cámara 2D y subtítulos.'
        return False, 'La imagen/cámara histórica requiere capacidades React o un clip no representable en HTML.'
    if not isinstance(ref, dict) or ref.get('kind') != 'html' or not isinstance(ref.get('declarative_spec'), dict):
        return False, 'Composición React sin equivalencia HTML declarada.'
    if importlib.util.find_spec('generative_composition_sandbox') is None:
        return False, 'Validador generativo histórico no disponible.'
    from generative_composition_sandbox import validate_declarative_spec
    check = validate_declarative_spec(ref['declarative_spec'])
    if not check['ok']:
        return False, '; '.join(check['errors'])
    if segment.get('callback_flashback') or segment.get('compare_image_src'):
        return False, 'Callback/comparación de medios sin equivalencia HTML.'
    if segment.get('visual_mode') != 'REMOTION_COMPONENT':
        return False, 'La composición declarativa requiere lienzo completo sin reemplazar medios.'
    requested = (segment.get('semantic_direction') or {}).get('resources') or []
    if requested or any(segment.get(key) for key in ('image_src','broll_src','pip_image_src','cutout_image_src')):
        return False, 'La escena requiere recursos que el arquetipo HTML no consume.'
    return True, 'Arquetipo HTML validado y sin dependencias React exclusivas.'


def validate_timeline(timeline, *, project=None, probe_assets=True):
    missing = [name for name in ('film_director_engine', 'generative_composition_sandbox')
               if importlib.util.find_spec(name) is None]
    if missing:
        return {'ok': False, 'errors': ['Validador de timeline histórico no disponible: ' + ', '.join(missing)],
                'warnings': [], 'assets': {}, 'temporal_authority': 'timeline_central_frames', 'additional_cost_usd': 0}
    from film_director_engine import get_registered_remotion_components
    from generative_composition_sandbox import validate_declarative_spec
    from f13_trio import DISPLAY_COLORS
    errors, assets, warnings = [], {}, []
    try:
        fps = timeline['fps']; frames = timeline['duration_frames']
        width, height = timeline['width'], timeline['height']
        if type(fps) not in (int, float) or not isfinite(fps) or not 1 <= fps <= 60:
            raise ValueError('FPS inválido.')
        if type(frames) is not int or frames <= 0:
            raise ValueError('Duración de timeline inválida.')
        if timeline.get('duration_ms') is not None and abs(float(timeline['duration_ms']) - frames / fps * 1000) > 1000 / fps:
            raise ValueError('Duración de timeline en milisegundos incompatible con los frames.')
        if any(type(x) is not int or x % 2 or not 240 <= x <= 3840 for x in (width, height)):
            raise ValueError('Resolución de timeline inválida.')
        segments = timeline['segments']
        if not isinstance(segments, list) or not segments or len(segments) > 240:
            raise ValueError('Lista de escenas inválida (hasta 240 beats / 24 escenas de producción).')
        registry = get_registered_remotion_components()
        previous, ids = 0, set()
        refs = []
        for segment in segments:
            sid = segment['scene_id']
            if not isinstance(sid, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', sid) or sid in ids:
                raise ValueError('Identificador de escena inválido/duplicado.')
            ids.add(sid)
            sf, ef = segment['start_frame'], segment['end_frame']
            if not (type(sf) is int and type(ef) is int and sf == previous and ef > sf and ef <= frames):
                raise ValueError(sid + ': hueco, solapamiento o duración inválida.')
            if segment.get('duration_frames') != ef - sf:
                raise ValueError(sid + ': duración incoherente en frames.')
            for name, value in (('start_sec', sf / fps), ('end_sec', ef / fps)):
                if abs(float(segment[name]) - value) > .002:
                    raise ValueError(sid + ': segundos no corresponden a frames centrales.')
            previous = ef
            component = segment.get('remotion_component') or segment.get('component')
            if component not in registry:
                raise ValueError(sid + ': composición no registrada.')
            if (segment.get('semantic_direction') or {}).get('preserve_semantics'):
                from f13_semantic_direction import fidelity_errors
                issues = fidelity_errors(segment)
                if issues:
                    raise ValueError(sid + ': ' + '; '.join(issues))
            active = segment.get('character_active')
            if active not in DISPLAY_COLORS or segment.get('theme_color') != DISPLAY_COLORS[active]:
                raise ValueError(sid + ': identidad del Trío inválida.')
            validate_operations(segment.get('visual_operations', []), ef - sf)
            ref = segment.get('generative_composition_ref')
            if ref:
                if not isinstance(ref, dict) or ref.get('kind') != 'html':
                    raise ValueError(sid + ': código creativo no autorizado.')
                checked = validate_declarative_spec(ref.get('declarative_spec'))
                if not checked['ok']:
                    raise ValueError(sid + ': ' + '; '.join(checked['errors']))
                if abs(checked['normalized']['duration_sec'] - (ef - sf) / fps) > 1 / fps:
                    raise ValueError(sid + ': duración declarativa incompatible con voz/timeline.')
            for field in ('image_src', 'broll_src', 'pip_image_src', 'compare_image_src', 'cutout_image_src'):
                if segment.get(field):
                    refs.append((segment[field], 'visual', segment))
            if segment.get('visual_mode') == 'CINEMATIC_3D' and not (segment.get('image_src') or segment.get('broll_src')):
                raise ValueError(sid + ': medio visual obligatorio ausente.')
        if previous != frames:
            raise ValueError('La cobertura visual no alcanza la duración de la timeline.')
        voice = (timeline.get('audio_tracks') or {}).get('voice') or {}
        voice_src = voice.get('src') or timeline.get('voiceSrc')
        if voice_src:
            refs.append((voice_src, 'voice', None))
        execution = timeline.get('sound_execution')
        if execution:
            if not execution.get('ok'):
                raise ValueError('Contrato de dirección sonora bloqueado.')
            for event in execution['events']:
                if not 0 <= event['start_frame'] < event['end_frame'] <= frames:
                    raise ValueError('Evento sonoro fuera de timeline.')
                if event.get('asset') and event.get('required'):
                    refs.append((event['asset'], 'audio', None))
            for caption in execution['captions']:
                if not 0 <= caption['start'] < caption['end'] <= frames / fps + .001:
                    raise ValueError('Subtítulo fuera de timeline.')
        if project:
            for ref, kind, segment in refs:
                path = local_asset(project, ref)
                info = inspect_media(path) if probe_assets else {}
                if probe_assets and ref not in assets:
                    import media_tools
                    decoded = subprocess.run([media_tools.ffmpeg_executable(), '-v', 'error', '-xerror',
                        '-i', str(path), '-f', 'null', '-'], capture_output=True, timeout=90)
                    if decoded.returncode:
                        raise ValueError('Recurso corrupto al decodificar: ' + ref)
                if kind == 'voice' and info and info.get('duration_sec', 0) > frames / fps + 1 / fps:
                    raise ValueError('La voz excede la timeline; no se recorta ni acelera.')
                if kind == 'visual' and info and not info.get('has_video'):
                    raise ValueError('Recurso visual corrupto o sin imagen.')
                if kind in ('voice', 'audio') and info and not info.get('has_audio'):
                    raise ValueError('Recurso sonoro corrupto o sin audio.')
                assets[ref] = {'sha256': file_hash(path), **info}
    except (KeyError, TypeError, ValueError, OSError, OverflowError) as exc:
        errors.append(str(exc))
    return {'ok': not errors, 'errors': errors, 'warnings': warnings, 'assets': assets,
            'temporal_authority': 'timeline_central_frames', 'additional_cost_usd': 0}


def _probe_media(path, *options):
    # Use full ffprobe with its sibling DLLs; never execute a downloaded tool.
    exe = ROOT / 'node_modules/@remotion/compositor-win32-x64-msvc/ffprobe.exe'
    import shutil
    command = str(exe) if exe.is_file() else shutil.which('ffprobe')
    if not command:
        raise ValueError('FFprobe local no disponible.')
    result = subprocess.run([command, '-v', 'error', *options, '-of', 'json', str(path)],
                            capture_output=True, text=True, timeout=120)
    if result.returncode:
        raise ValueError('Medio corrupto/no decodificable: ' + Path(path).name)
    return json.loads(result.stdout)


def inspect_media(path):
    data = _probe_media(path, '-show_streams', '-show_format')
    videos = [s for s in data.get('streams', []) if s['codec_type'] == 'video']
    video = videos[0] if videos else {}
    audio = [s for s in data.get('streams', []) if s['codec_type'] == 'audio']
    return {'width': video.get('width'), 'height': video.get('height'),
            'video_codec':video.get('codec_name'), 'audio_codecs':[s.get('codec_name') for s in audio],
            'video_duration_sec':float(video.get('duration') or 0),
            'audio_duration_sec':max((float(s.get('duration') or 0) for s in audio),default=0),
            'pixel_format': video.get('pix_fmt'), 'color_range': video.get('color_range'),
            'color_space': video.get('color_space'), 'time_base': video.get('time_base'),
            'fps': float(Fraction(video.get('r_frame_rate') or '0/1')),
            'frames': int(video['nb_frames']) if video.get('nb_frames', '').isdigit() else None,
            'duration_sec': float(data.get('format', {}).get('duration') or video.get('duration') or 0),
            'has_video': bool(video) and (video.get('width') or 0) > 0 and (video.get('height') or 0) > 0,
            'video_streams': len(videos),
            'has_audio': bool(audio), 'audio_streams': len(audio),
            'audio_sample_rate': int(audio[0].get('sample_rate') or 0) if audio else 0}


def copyable_video_signature(path, canvas, expected_frames):
    """Return exact H.264 stream parameters only after verifying the packet clock."""
    data = _probe_media(
        path, '-select_streams', 'v:0', '-show_streams', '-show_packets',
        '-show_data_hash', 'sha256',
        '-show_entries', 'stream:packet=pts,dts,duration,flags:packet_side_data=side_data_type',
    )
    video = next(iter(data.get('streams', [])), {})
    if (video.get('codec_name') != 'h264' or video.get('codec_tag_string') != 'avc1'
            or (video.get('width'), video.get('height')) != (canvas['width'], canvas['height'])
            or video.get('pix_fmt') != 'yuv420p' or video.get('color_space') != 'bt709'
            or video.get('color_range') != 'tv'
            or video.get('sample_aspect_ratio') not in ('1:1', None, 'N/A')
            or video.get('field_order') != 'progressive' or not video.get('extradata_hash')
            or video.get('side_data_list')):
        return None

    packets = data.get('packets', [])
    try:
        fps = Fraction(str(canvas['fps']))
        step = 1 / (Fraction(video['time_base']) * fps)
        if (step.denominator != 1 or Fraction(video['avg_frame_rate']) != fps
                or Fraction(video['r_frame_rate']) != fps or not packets
                or len(packets) != expected_frames or int(video['nb_frames']) != expected_frames
                or int(video['start_pts']) != 0 or int(video['duration_ts']) != expected_frames * step
                or not packets[0]['flags'].startswith('K')):
            return None
        pts = sorted(int(packet['pts']) for packet in packets)
        first_dts = int(packets[0]['dts'])
        for i, packet in enumerate(packets):
            if (pts[i] != i * step or int(packet['dts']) != first_dts + i * step
                    or int(packet['duration']) != step or packet.get('side_data_list')
                    or set(packet['flags']) - {'K', '_'}):
                return None
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None

    keys = ('codec_name', 'codec_tag_string', 'profile', 'level', 'width', 'height',
            'coded_width', 'coded_height', 'pix_fmt', 'color_space', 'color_range',
            'color_primaries', 'color_transfer', 'field_order', 'chroma_location',
            'time_base', 'extradata_hash')
    return (*[video.get(key) for key in keys], first_dts)


def validate_segments(paths, canvas, expected_frames=None):
    fps = float(canvas['fps']); width, height = canvas['width'], canvas['height']
    reports = []
    for index, path in enumerate(paths):
        report = inspect_media(path)
        if (report['width'], report['height']) != (width, height) or abs(report['fps'] - fps) > .001:
            raise ValueError('FPS/resolución incompatible en segmento ' + str(index))
        if report['has_audio']:
            raise ValueError('Segmento híbrido debe estar mudo; mezcla maestra única.')
        if expected_frames and report['frames'] != expected_frames[index]:
            raise ValueError('Número de frames incompatible en segmento ' + str(index))
        reports.append(report)
    return reports


def render_cache_key(timeline, assets, *, engine, quality, frame_range=None):
    # Source AND dependencies including templates, fonts, package/config and both
    # compiler/backends: a source-only key would retain stale imported components.
    paths = [p for folder in ('remotion/src', 'brand_core', 'node_modules/@fontsource', 'node_modules/@fontsource-variable')
             for p in (ROOT / folder).rglob('*') if p.is_file() and p.suffix in ('.tsx', '.ts', '.json', '.css', '.woff2')]
    paths += [ROOT / p for p in ('package.json', 'remotion/remotion.config.ts', 'hyperframes_backend.py',
                                 'generative_composition_sandbox.py', 'f13_render_contract.py', 'motion_engine.py',
                                 'f13_render_runtime.py', 'scripts/f13_render_audio.mjs', 'scripts/f13_render_segment.mjs',
                                 'audiovisual_contract.py', 'timeline_engine.py', 'f13_visual_contract.py', 'f13_audio_execution.py',
                                 'node_modules/hyperframes/package.json', 'node_modules/@remotion/renderer/package.json',
                                 'node_modules/hyperframes/dist/vendor/npm/gsap@3.15.0/dist/gsap.min.js')]
    active_python = {}
    for module_name in ('f13_render_contract','f13_render_runtime','hyperframes_backend','generative_composition_sandbox','motion_engine','audiovisual_contract','timeline_engine'):
        module = sys.modules.get(module_name)
        if module:
            active_python[module_name] = {name:digest(_code_value(fn.__code__))
                for name, fn in sorted(vars(module).items()) if callable(fn) and getattr(fn,'__module__',None)==module_name and hasattr(fn,'__code__')}
    return digest({'timeline': timeline, 'assets': assets, 'engine': engine, 'quality': quality,
                   'active_python':active_python,
                   'range': frame_range, 'dependencies': {str(p.relative_to(ROOT)): file_hash(p) for p in paths}})


def montage_diagnostics(timeline, history=()):
    """Observe repetition without rewriting an approved beat or synthetic memory."""
    issues, previous = [], None
    for scene in timeline.get('segments', []):
        key = tuple(scene.get(k) for k in ('remotion_component', 'camera_motion', 'transition_in', 'image_src'))
        reason = (scene.get('semantic_direction') or {}).get('reason', '')
        quiet = scene.get('camera_motion') == 'static' and bool(reason)
        if key == previous and not quiet:
            issues.append({'scene_id': scene['scene_id'], 'reason': 'Composición/encuadre/recurso consecutivos; revisar intención.'})
        previous = key
    counts = {}
    for scene in timeline.get('segments', []):
        key = scene.get('remotion_component'); counts[key] = counts.get(key, 0) + 1
    historical = {}
    for entry in history:
        for pattern in entry.get('visual_patterns', []):
            key = tuple(pattern.get(k) for k in ('component', 'camera', 'transition'))
            historical[key] = historical.get(key, 0) + 1
    for scene in timeline.get('segments', []):
        key = (scene.get('remotion_component'), scene.get('camera_motion'), scene.get('transition_in'))
        if historical.get(key, 0) >= 3:
            issues.append({'scene_id':scene['scene_id'], 'reason':'Patrón frecuente en videos anteriores; conservar sólo con propósito narrativo.',
                           'historical_occurrences':historical[key]})
    return {'issues': issues, 'component_counts': counts, 'historical_entries_consulted': len(history),
            'automatic_rewrite': False, 'quiet_requires_narrative_reason': True}
