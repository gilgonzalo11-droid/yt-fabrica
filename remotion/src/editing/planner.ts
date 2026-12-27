import type { CameraMove, EditPlan, FrameStyle, SceneSpec, Tech, TransitionStyle } from './types';

const POOL: Tech[] = ['camera', 'parallax', 'zoomPunch', 'kinetic', 'frame', 'transition', 'speedRamp'];
const CAMS: readonly CameraMove[] = ['pushIn', 'panL', 'pullOut', 'panR', 'handheld'];
const TRANS: readonly TransitionStyle[] = ['whipPan', 'circleMask'];
const FRAMES: readonly FrameStyle[] = ['polaroid', 'window', 'screen'];
const MAXD = 4.5;

/**
 * Normaliza y valida un EditPlan:
 * - Parte escenas > 4.5 s para garantizar cambio visual máximo cada 4.5 s
 * - Garantiza 2-3 técnicas por escena sin repetir la combinación anterior
 * - Limita speedRamp a <= 2 por video (y nunca en imágenes/citas), frame a <= 1 cada 3 escenas
 * - Evita repetir el mismo movimiento de cámara dos escenas seguidas
 */
export function fixPlan(plan: EditPlan): EditPlan {
  const fps = Number(plan.fps) > 0 ? Number(plan.fps) : 30;

  // 1) Regla "cambio visual cada <=4.5s": parte escenas largas (distinta cámara/técnicas en cada trozo)
  const parts: SceneSpec[] = [];
  for (const s of plan.scenes) {
    const n = Math.max(1, Math.ceil(s.dur / MAXD));
    const d = s.dur / n;
    for (let k = 0; k < n; k++) {
      parts.push({
        ...s,
        id: k ? `${s.id}.${k}` : s.id,
        start: +(s.start + k * d).toFixed(3),
        dur: +d.toFixed(3),
        offset: +((s.offset ?? 0) + k * d).toFixed(3),
        techniques: [...(s.techniques ?? [])],
        keyword: k ? undefined : s.keyword,
        punchAt: k ? undefined : s.punchAt,
        silenceBefore: k ? undefined : s.silenceBefore,
        sfx: k ? ['whoosh'] : s.sfx,
        camera: k ? undefined : s.camera,
        frameStyle: k ? undefined : s.frameStyle,
      });
    }
  }

  let ramps = 0;
  let lastFrame = -9;
  let prevKey = '';
  let prevCam = '';
  // Mantener <24 elementos <Audio> totales para evitar remotion-large-audio-mixing (multi-GB WAV en disco)
  const maxSfxBeats = 12;
  const sfxStride = Math.max(1, Math.ceil(parts.length / maxSfxBeats));
  let whooshCount = 0;
  let punchSfxCount = 0;

  const ok = (c: Tech, s: SceneSpec, i: number) =>
    !(c === 'speedRamp' && (s.kind !== 'video' || ramps >= 2)) &&
    !(c === 'frame' && (s.kind === 'quote' || i - lastFrame < 3)) &&
    !(c === 'parallax' && s.kind === 'quote') &&
    !(c === 'kinetic' && (!s.keyword || s.kind === 'quote'));

  parts.forEach((s, i) => {
    const t = new Set<Tech>(s.techniques.filter((c) => POOL.includes(c) && ok(c, s, i)));
    for (let g = 1; t.size < 2 && g < 30; g++) {
      const c = POOL[(i * 3 + g) % POOL.length];
      if (ok(c, s, i)) t.add(c);
    }
    while (t.size > 3) {
      const last = [...t].pop();
      if (last) t.delete(last);
    }

    let key = [...t].sort().join();
    if (key === prevKey) {
      // Nunca la misma combinación dos veces seguidas
      const swapIn = POOL.find((c) => !t.has(c) && ok(c, s, i));
      if (swapIn) {
        const last = [...t].pop();
        if (last) t.delete(last);
        t.add(swapIn);
        key = [...t].sort().join();
      }
    }
    prevKey = key;
    s.techniques = [...t];

    if (t.has('speedRamp')) {
      ramps++;
      s.ramp = s.ramp ?? { rate: 1.5 };
    }
    if (t.has('frame')) {
      lastFrame = i;
      s.frameStyle = s.frameStyle ?? FRAMES[i % FRAMES.length];
    }
    if (t.has('camera')) {
      let c = s.camera && CAMS.includes(s.camera) ? s.camera : CAMS[i % CAMS.length];
      if (c === prevCam) {
        c = CAMS[(CAMS.indexOf(c) + 1) % CAMS.length];
      }
      s.camera = c;
      prevCam = c;
    }
    if (t.has('transition')) {
      s.transitionOut = s.transitionOut ?? TRANS[i % TRANS.length];
    }
    if (t.has('zoomPunch') && !s.punchAt?.length) {
      s.punchAt = [+(s.dur * 0.45).toFixed(2)];
    }
    if (s.keyword) {
      s.keyword = s.keyword.trim().split(/\s+/).slice(0, 5).join(' ');
    }
    if (!s.sfx) {
      const addWhoosh = i === 0 || (i % sfxStride === 0 && whooshCount < maxSfxBeats);
      const addPunch = Boolean(s.punchAt?.length && i % Math.max(3, sfxStride) === 0 && punchSfxCount < 4);
      if (addWhoosh) whooshCount++;
      if (addPunch) punchSfxCount++;
      s.sfx = [
        ...(addWhoosh ? (['whoosh'] as const) : []),
        ...(addPunch ? (['riser', 'hit'] as const) : []),
      ];
    }
  });

  return { ...plan, fps, scenes: parts };
}
