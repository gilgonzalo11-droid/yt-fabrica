"""Versioned episode context over existing artifacts; no second episode database."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import threading
import time
from media_tools import atomic_write_json, dossier_io_lock

ROOT = Path(__file__).resolve().parent
LOCK = threading.RLock()
VERSION = 1
ARTIFACTS = {
    'research': 'investigacion_editorial.json', 'idea': 'ideas_editorial.json',
    'script': 'guion_estructurado.json', 'storyboard': 'storyboard_continuidad.json',
    'packaging': 'empaque_seo.json', 'quality': 'qa_report.json',
}
from f13_trio import CHARACTER_IDS as CHARACTERS


def read(path, default=None):
    # Direction and voice run concurrently. CPython's Windows file handles can
    # briefly reject opens while another thread/process replaces the dossier.
    # Share in-process writer ownership and retry transient external conflicts;
    # never interpret denied access as an empty/new project.
    with dossier_io_lock(path):
        for attempt in range(8):
            try:
                return json.loads(Path(path).read_text(encoding='utf-8'))
            except FileNotFoundError:
                return {} if default is None else default
            except PermissionError:
                if attempt == 7:
                    raise
                time.sleep(min(.02 * 2**attempt, .4))


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def writable(project_dir):
    """Fail closed for archived/locked episodes and redirected paths."""
    import artifact_integrity
    import memoria_studio
    p = Path(project_dir).absolute()
    if not p.is_dir() or not artifact_integrity.is_f13_project(str(p)):
        raise ValueError('El contexto especializado requiere un expediente F13 existente.')
    for part in [p, *p.parents]:
        if part.is_symlink() or (hasattr(part, 'is_junction') and part.is_junction()):
            raise ValueError('Ruta de expediente redirigida.')
    for name in ('expediente.json', 'proyecto.json'):
        doc = read(p / name)
        if doc.get('no_tocar') or doc.get('locked') or str(doc.get('status', '')).lower() in ('archivado', 'archived'):
            raise ValueError('Expediente protegido.')
        if 'ARCHIVADO_NO_TOCAR' in json.dumps(doc, ensure_ascii=False):
            raise ValueError('Expediente archivado protegido.')
    if memoria_studio.is_locked_project(str(p)):
        raise ValueError('Expediente bloqueado en memoria.')
    for name in ('f13_context.json', 'f13_response_recovery.json', *ARTIFACTS.values()):
        f = p / name
        if f.is_symlink() or (hasattr(f, 'is_junction') and f.is_junction()):
            raise ValueError('Artefacto redirigido.')
    return p


def snapshot(project_dir, task):
    """Only load relevant upstream artifacts. Full files stay at canonical paths."""
    p = writable(project_dir)
    dossier = read(p / 'expediente.json')
    project = read(p / 'proyecto.json')
    previous = read(p / 'f13_context.json')
    relevant = {
        'research': (), 'strategy': ('research',),
        'writing': ('research', 'idea', 'script'), 'critique': ('research', 'idea'),
        'direction': ('idea', 'script'), 'packaging': ('research', 'idea', 'script'),
        'prompts': ('script', 'storyboard'), 'sound': ('script', 'storyboard'),
        'montage': ('script', 'storyboard'), 'quality': ('script', 'storyboard', 'quality'),
        'analytics': ('idea', 'quality'),
    }.get(task, ())
    documents, provenance = {}, {}
    for key in relevant:
        path = p / ARTIFACTS[key]
        if path.exists():
            documents[key] = read(path)
            provenance[key] = {'path': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    # The existing identity/style/reference catalog is authoritative, never model writable.
    identity = {}
    for rel in ('brand_core/personaje.json', 'brand_core/identidad.json', 'assets/references/index.json'):
        f = ROOT / rel
        if f.is_file():
            identity[rel] = {'sha256': hashlib.sha256(f.read_bytes()).hexdigest(), 'data': read(f)}
    state = {'schema_version': VERSION, 'episode': p.name,
             'topic': str(dossier.get('tema') or project.get('tema') or ''),
             'audience': dossier.get('audiencia_objetivo') or project.get('audiencia_objetivo') or 'Audiencia REINICIA',
             'target_duration_min': dossier.get('target_duration_min') or 4.0,
             'characters': list(CHARACTERS), 'identity': identity,
             'style': dossier.get('visual_style_id') or dossier.get('visual_mode') or project.get('visual_style_id'),
             'constraints': {'budget_usd': 0, 'publish': False, 'arbitrary_code': False,
                             'render_concurrency': 2, 'crf': 22,
                             **({'llm_allowed_providers': dossier['llm_allowed_providers']}
                                if 'llm_allowed_providers' in dossier else {}),
                             **({'llm_max_technical_retries': dossier['llm_max_technical_retries']}
                                if 'llm_max_technical_retries' in dossier else {})},
             'upstream': provenance}
    fingerprint = digest(state)
    revision = int(previous.get('revision') or 0) + (previous.get('fingerprint') != fingerprint)
    ledger = {**state, 'fingerprint': fingerprint, 'revision': revision,
              'executions': previous.get('executions', [])[-79:],
              'cache': previous.get('cache', {})}
    atomic_write_json(str(p / 'f13_context.json'), ledger, indent=2)
    return {**state, 'revision': revision, 'fingerprint': fingerprint, 'documents': documents}


def record(project_dir, event, cache_key='', result=None):
    with LOCK:
        p = writable(project_dir)
        ledger = read(p / 'f13_context.json')
        ledger['executions'] = [*ledger.get('executions', [])[-79:], event]
        cache = ledger.setdefault('cache', {})
        if cache_key and result is not None:
            cache[cache_key] = result
        ledger['cache'] = dict(list(cache.items())[-16:])
        atomic_write_json(str(p / 'f13_context.json'), ledger, indent=2)


def verify_sources(project_dir, upstream):
    p = writable(project_dir)
    for source in upstream.values():
        f = p / source['path']
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != source['sha256']:
            raise ValueError('El contexto cambió durante el razonamiento; diferir y recalcular.')


def compact(value, max_chars=22000):
    """Bound at object boundaries, never silently truncate an input script."""
    raw = json.dumps(value, ensure_ascii=False, allow_nan=False)
    if len(raw) > max_chars:
        raise ValueError(f'Contexto supera límite ({len(raw)} > {max_chars}); dividir por acto antes de enviar.')
    return raw
