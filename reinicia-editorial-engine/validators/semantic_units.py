"""Portable, offline validation for the additive audiovisual units v1 contract.

Narration is a literal ordered partition of each covered block. Timings belong to
the factory, never to this creative contract. No NLP/LLM/network dependencies.
"""
from __future__ import annotations

import math
import re

REQUIRED = {'unit_id', 'block_id', 'narration', 'narrative_unit', 'purpose',
            'visual_concept', 'emotion', 'component', 'properties', 'screen_text',
            'action', 'evolution', 'camera', 'transition', 'continuity', 'emphasis',
            'sfx', 'alternatives'}
OPTIONAL = {'characters', 'shot', 'composition', 'element_animation', 'engine'}


def sentences(text):
    """Keep punctuation, negation, dependent clauses and original character slices."""
    return [m.group().strip() for m in re.finditer(r'.+?(?:[.!?…](?=\s|$)|$)', text, re.S)
            if m.group().strip()]


def json_data(value):
    if value is None or type(value) in (str, bool, int):
        return True
    if type(value) is float:
        return math.isfinite(value)
    if isinstance(value, list):
        return all(json_data(v) for v in value)
    if isinstance(value, dict):
        return all(isinstance(k, str) and not k.startswith('__') and json_data(v) for k, v in value.items())
    return False


def validate_props(component, props, catalog):
    if not isinstance(props, dict) or not json_data(props):
        raise ValueError('Propiedades deben ser datos JSON finitos.')
    contracts = catalog.get('component_contracts', {})
    contract = contracts.get(component)
    if contract is None:
        raise ValueError('Componente sin contrato: ' + str(component))
    unknown = set(props) - set(contract['accepted_properties'])
    if unknown:
        raise ValueError(f'{component}: propiedades no admitidas: {sorted(unknown)}')
    for key, value in props.items():
        shape = catalog.get('property_shapes', {}).get(key, {})
        kind = shape.get('type')
        if (kind == 'string' and not isinstance(value, str)
                or kind == 'boolean' and type(value) is not bool
                or kind == 'number' and type(value) not in (int, float)
                or kind == 'array' and not isinstance(value, list)
                or kind == 'object' and not isinstance(value, dict)):
            raise ValueError(f'{component}.{key}: tipo inválido')
        if 'enum' in shape and value not in shape['enum']:
            raise ValueError(f'{component}.{key}: valor fuera de catálogo')
        if type(value) in (int, float) and not shape.get('minimum', -math.inf) <= value <= shape.get('maximum', math.inf):
            raise ValueError(f'{component}.{key}: valor fuera de rango')
        if isinstance(value, list):
            if not shape.get('minItems', 0) <= len(value) <= shape.get('maxItems', math.inf):
                raise ValueError(f'{component}.{key}: capacidad de layout excedida')
            if key == 'nodes' and any(not isinstance(n, dict) or not isinstance(n.get('label'), str)
                    or not n['label'].strip() or set(n) - {'label', 'sublabel', 'step'}
                    or not isinstance(n.get('sublabel', ''), str) for n in value):
                raise ValueError(f'{component}.nodes: nodo inválido')
    for group in contract.get('required_property_groups', []):
        if 'image_src' not in group and not any(props.get(k) for k in group):
            raise ValueError(f'{component}: falta propiedad de {group}')


def validate_units(units, blocks, catalog):
    if not isinstance(units, list) or not 1 <= len(units) <= 600:
        raise ValueError('units debe contener entre 1 y 600 unidades.')
    source = {b['block_id']: b for b in blocks}
    order = {bid: i for i, bid in enumerate(source)}
    cursors, seen, previous_order = {}, set(), -1
    for unit in units:
        if not isinstance(unit, dict) or not REQUIRED <= unit.keys() or unit.keys() - REQUIRED - OPTIONAL:
            raise ValueError('Unidad incompleta o con campos ajenos al contrato (sin timestamps).')
        uid, bid = unit['unit_id'], unit['block_id']
        if not isinstance(uid, str) or not uid.strip() or uid in seen or bid not in source:
            raise ValueError('ID de unidad duplicado o bloque inexistente.')
        if order[bid] < previous_order:
            raise ValueError('Unidades fuera del orden narrativo.')
        previous_order = order[bid]
        for key in REQUIRED - {'properties', 'continuity', 'emphasis', 'sfx', 'alternatives'}:
            if not isinstance(unit[key], str) or (key != 'screen_text' and not unit[key].strip()):
                raise ValueError(f'{uid}.{key}: texto ausente')
        text = source[bid]['narracion_exacta']
        cursor = cursors.get(bid, 0)
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        fragment = unit['narration']
        if text[cursor:cursor + len(fragment)] != fragment:
            raise ValueError(f'{uid}: narración no coincide literalmente y en orden con {bid}.')
        cursors[bid] = cursor + len(fragment)
        for key, catkey in [('component', 'components'), ('camera', 'valid_camera_motions'),
                            ('transition', 'valid_transitions'), ('narrative_unit', 'narrative_units')]:
            if unit[key] not in catalog[catkey]:
                raise ValueError(f'{uid}.{key}: identificador inexistente')
        validate_props(unit['component'], unit['properties'], catalog)
        continuity = unit['continuity']
        if (not isinstance(continuity, dict) or set(continuity) != {'from_unit', 'relationship'}
                or not isinstance(continuity['relationship'], str)
                or continuity['from_unit'] and continuity['from_unit'] not in seen):
            raise ValueError(f'{uid}: continuidad debe referir a una unidad anterior.')
        emphasis = unit['emphasis']
        if not isinstance(emphasis, list) or any(not isinstance(e, dict) or set(e) != {'anchor', 'text'}
                or not isinstance(e['anchor'], str) or not e['anchor'] or e['anchor'] not in fragment
                or not isinstance(e['text'], str) for e in emphasis):
            raise ValueError(f'{uid}: énfasis sin ancla literal')
        if not isinstance(unit['sfx'], list) or any(not isinstance(e, dict)
                or set(e) != {'asset', 'anchor', 'purpose'} or e['asset'] not in catalog['sfx_catalog']
                or not isinstance(e['anchor'], str) or not e['anchor'] or e['anchor'] not in fragment
                or not isinstance(e['purpose'], str) for e in unit['sfx']):
            raise ValueError(f'{uid}: SFX o ancla inexistente')
        if not isinstance(unit['alternatives'], list):
            raise ValueError(f'{uid}: alternativas debe ser lista')
        for alternative in unit['alternatives']:
            if (not isinstance(alternative, dict) or set(alternative) != {'component', 'properties', 'reason'}
                    or alternative['component'] not in catalog['components']
                    or not isinstance(alternative['reason'], str) or not alternative['reason'].strip()):
                raise ValueError(f'{uid}: alternativa sin justificación semántica')
            validate_props(alternative['component'], alternative['properties'], catalog)
        if 'characters' in unit and (not isinstance(unit['characters'], list) or not unit['characters']
                or any(c not in ('EL_AHORA', 'EL_MANANA', 'EL_HOY') for c in unit['characters'])):
            raise ValueError(f'{uid}: personaje inválido')
        seen.add(uid)
    for bid, cursor in cursors.items():
        if source[bid]['narracion_exacta'][cursor:].strip():
            raise ValueError(f'{bid}: cobertura narrativa incompleta.')
    # Partial coverage is intentional: uncovered blocks use their legacy scenes.
    return units
