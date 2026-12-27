import type {SceneSegment} from './types/master';

const equal = (left: unknown, right: unknown): boolean => {
  if (left === right) return true;
  if (Array.isArray(left) && Array.isArray(right)) return left.length === right.length && left.every((v, i) => equal(v, right[i]));
  if (left && right && typeof left === 'object' && typeof right === 'object') {
    const a = left as Record<string, unknown>, b = right as Record<string, unknown>;
    return Object.keys(a).length === Object.keys(b).length && Object.keys(a).every(k => equal(a[k], b[k]));
  }
  return false;
};

/** Last execution boundary: assert creative data, never edit language to repair it. */
export const assertSemanticFidelity = (segment: SceneSegment): void => {
  const d = segment.semantic_direction;
  if (!d?.preserve_semantics) return;
  if (segment.remotion_component !== d.component || segment.title !== d.screen_text ||
      segment.spoken_text !== d.narration || segment.camera_motion !== d.camera ||
      Object.entries(d.properties || {}).some(([k, v]) => !equal(segment.component_props?.[k], v))) {
    throw new Error(`SEMANTIC_FIDELITY: ${segment.scene_id}: dirección explícita alterada`);
  }
};
