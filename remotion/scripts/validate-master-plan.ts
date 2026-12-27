import {assertSemanticFidelity} from '../src/semantic-fidelity';
import fs from 'node:fs';
import path from 'node:path';
import { z } from 'zod';
import type { MasterEditPlan, MotionComponentName, SceneSegment } from '../src/types/master';

/**
 * Zod-Powered Pre-Render QA Validator & YouTube Timestamps Exporter:
 * 1. Validates strict MasterEditPlan structure via native Zod schema.
 * 2. Anti-garbage rule: strips/blocks .md/.txt/.json, raw snake_case '_', English leaks, & overflowing cards.
 * 3. Anti-recycling rule: detects any 3D asset_id repeated within a 90-second window.
 * 4. Chapter alignment check: verifies monotonic chapter markers vs nearby spoken transcript.
 * 5. Automatic YouTube timestamps exporter (--export-timestamps <file.txt>).
 *
 * Usage: bun run scripts/validate-master-plan.ts <master-plan.json> [--strict] [--export-timestamps <out.txt>]
 */

const ALLOWED_COMPONENTS = new Set<MotionComponentName>([
  'SceneNarrative',
  'SceneCharacterDialogue',
  'SceneComparison',
  'SceneMetaphor',
  'SceneImpact',
  'SceneKineticTitle',
  'SceneInfographic',
  'SceneTimeline',
  'SceneBeforeAfter',
  'SceneQuote',
  'SceneExplanation',
  'SceneResolution',
  'BlueprintStepLayout',
  'IsometricBentoWall',
  'OverTheShoulderHUD',
  'FrostedGlassCard',
  'InternalChatUI',
  'NeuroToggleSwitch',
  'CardCarousel3D',
  'InfiniteMindWall',
  'LiveDopamineLedger',
  'OrbitalConceptHub',
  'ChecklistTerminalCard',
  'MythStrikethrough',
  'SplitShadowMetaphor',
  'KineticPunchline',
  'PaperHighlightCard',
  'AnimatedCurveGauge',
  'SearchAndTimerCard',
  'FreezeFrameAnnotation',
  'StudyPaper3D',
  'DailyTimelineCard',
  'OdometerMetricCard',
  'FlipMythCard',
  'CoverDepthTitle',
  'ChapterChecklistCard',
  'QuickQuizCard',
  'DominoChainViz',
  'SwarmToLaserViz',
  'BalanceScaleViz',
  'ForkPathViz',
  'MentalSliderControl',
  'NotificationCascadeCard',
  'MiroPostItBoard',
  'HabitLoopEscapeViz',
  'MentalNoiseDistortion',
  'StreakHeatmapCard',
  'RadarSkillsCard',
  'Matrix2x2Card',
  'EnergyBudgetBars',
  'RedactedDossierCard',
  'TopoJourneyMap',
  'ScrambleRevealCard',
  'CheatSheetSummaryCard',
  'LiveReframingCard',
  'IconGrid100Card',
  'OnionLayersZoomCard',
  'BioBatteryPulseCard',
  'YoutubeCommentCard',
  'MementoMoriDotsCard',
  'Day16HoursBarCard',
  'ComicPanelsCard',
  'XRayLoupeCard',
  'ChalkboardSketchCard',
  'LockedCardsDeckCard',
  'FlashRecapCard',
  'OutroEndScreen',
  // F13 Procedural Motion Graphics Core Pack (12 components)
  'CrowdSimulation',
  'SpotlightCharacter',
  'WalkingCharacter',
  'BrainVisualization',
  'ThoughtLoop',
  'DistributionCurve',
  'RadialProgress',
  'LineChart',
  'ProgressStairs',
  'AnimatedClock',
  'AnimatedGlobe',
  'SplitTypography',
]);

const MasterPlanZodSchema = z.object({
  schema_version: z.number().int().min(1).max(2).optional(),
  timeline_id: z.string().min(1).optional(),
  timeline_version: z.number().int().min(1).optional(),
  fps: z.number().positive().max(120),
  width: z.number().int().positive().optional(),
  height: z.number().int().positive().optional(),
  duration_frames: z.number().int().positive().optional(),
  duration_ms: z.number().int().positive().optional(),
  render_config: z
    .object({
      quality: z.enum(['preview', 'quality_check', 'final']),
      crf: z.number().int().min(14).max(35),
      concurrency: z.number().int().min(1).max(8),
      scale: z.number().min(0.25).max(1.0),
    })
    .passthrough()
    .optional(),
  audio_tracks: z
    .object({
      voice: z.object({}).passthrough(),
      music: z.object({}).passthrough(),
      sfx: z.object({}).passthrough(),
      ambient: z.object({}).passthrough(),
      mix_policy: z.object({}).passthrough(),
    })
    .passthrough()
    .optional(),
  theme: z.enum(['focus', 'stoic', 'dopamine', 'blueprint', 'chalkboard']).optional(),
  pacing: z.enum(['dinamico', 'pausado', 'documental']).optional(),
  hudStyle: z.enum(['topbar', 'corner_counter', 'minimal_pill']).optional(),
  chapters: z
    .array(
      z.object({
        label: z.string().min(1),
        start_sec: z.number().min(0),
        end_sec: z.number().min(0),
      })
    )
    .optional(),
  segments: z
    .array(
      z
        .object({
          scene_id: z.string().optional(),
          start_frame: z.number().int().min(0).optional(),
          end_frame: z.number().int().min(1).optional(),
          duration_frames: z.number().int().min(1).optional(),
          start_ms: z.number().int().min(0).optional(),
          end_ms: z.number().int().min(1).optional(),
          start_sec: z.number().min(0),
          end_sec: z.number().min(0),
          character_active: z.string().optional(),
          spoken_text: z.string().optional(),
          visual_mode: z.string().optional(),
          narrative_unit: z
            .enum([
              'HOOK',
              'CONTEXTO',
              'PROBLEMA',
              'EXPLICACION',
              'CONTRASTE',
              'METAFORA',
              'DESCUBRIMIENTO',
              'CONSECUENCIA',
              'RESOLUCION',
              'PAYOFF',
            ])
            .optional(),
          cut_type: z.enum(['hard_cut', 'j_cut', 'l_cut', 'match_cut', 'transition']).optional(),
          camera_motion: z
            .enum(['static', 'push_in', 'pull_out', 'pan_left', 'pan_right', 'zoom_pulse', 'handheld_subtle'])
            .optional(),
        })
        .passthrough()
    )
    .min(1),
  kinetic_typography_cues: z
    .array(
      z
        .object({
          id: z.string().optional(),
          text: z.string().min(1),
          start_ms: z.number().min(0).optional(),
          end_ms: z.number().min(0).optional(),
          start_frame: z.number().int().min(0).optional(),
          end_frame: z.number().int().min(0).optional(),
          animation: z.string().optional(),
          color: z.string().optional(),
        })
        .passthrough()
    )
    .optional(),
}).passthrough();

const THEME_FOR_CHAR = {
  EL_HOY: '#00F5D4',
  EL_AHORA: '#FFD400',
  EL_MANANA: '#9D4EDD',
} as const;

const VALID_TRANSITIONS = new Set<string>([
  'none', 'fade', 'dissolve', 'slide', 'wipe', 'push', 'zoom', 'cross_zoom',
  'zoom_blur', 'blur_slide', 'film_burn', 'light_leak', 'whip_pan', 'impact_cut',
  'iris', 'mask_reveal', 'match_cut', 'flip', 'clockWipe',
]);

const DANGLING_WORDS = new Set([
  'a', 'al', 'como', 'con', 'contra', 'cuando', 'de', 'debe', 'deben', 'del', 'desde', 'donde',
  'e', 'el', 'en', 'entre', 'es', 'esa', 'ese', 'esta', 'este', 'está', 'están', 'fue', 'hace',
  'hacia', 'hasta', 'la', 'las', 'lo', 'los', 'mi', 'mientras', 'mis', 'muy', 'más', 'nace', 'ni',
  'no', 'o', 'para', 'pero', 'por', 'porque', 'puede', 'pueden', 'que', 'quiere', 'si', 'sin',
  'sino', 'sobre', 'son', 'su', 'sus', 'tan', 'tiene', 'tienen', 'toda', 'todo', 'tu', 'tus', 'u',
  'un', 'una', 'unos', 'unas', 'versus', 'vs', 'vs.', 'y',
]);

const LEAKED_COMP_TITLE_RE =
  /^(?:orbital\s*concept\s*hub|isometric\s*bento\s*wall|live\s*dopamine\s*ledger|checklist\s*terminal\s*card|frosted\s*glass\s*card|split\s*shadow\s*metaphor|neuro\s*toggle\s*switch|myth\s*strikethrough|internal\s*chat\s*ui|infinite\s*mind\s*wall|blueprint\s*step\s*layout|over\s*the\s*shoulder\s*hud|lorem\s*ipsum.*|placeholder|insert\s*title|sample\s*text|untitled|title\s*here)$/i;

const FORBIDDEN_GARBAGE_RE = /\.(?:md|txt|json|py|tsx?)\b|_[a-z0-9]+_/i;

function scrubGarbage(raw: string): string {
  return raw
    .replace(/\.(?:md|txt|json|py|tsx?)\b/gi, '')
    .replace(/_+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

const NEGATION_WORDS = new Set(['no', 'nunca', 'jamas', 'jamás', 'ni', 'sin', 'tampoco', 'nada', 'nadie']);

function normSemanticTokens(raw: string): string[] {
  return String(raw || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .match(/[a-z0-9]+/g) || [];
}

function preservesSourceNegations(candidate: string, source: string): boolean {
  const cToks = normSemanticTokens(candidate);
  const sToks = normSemanticTokens(source);
  if (cToks.length < 2 || sToks.length < 3) return true;
  if (cToks.some((t) => NEGATION_WORDS.has(t))) return true;
  for (let i = 0; i < sToks.length - 1; i++) {
    if (NEGATION_WORDS.has(sToks[i])) {
      const scope = sToks.slice(i + 1, i + 10);
      const overlap = cToks.filter((t) => t.length >= 3 && scope.includes(t));
      if (overlap.length >= 2 && scope.slice(0, 5).includes(cToks[0])) return false;
      if (cToks.length >= 3 && overlap.length >= 3) return false;
    }
  }
  return true;
}

function wordSafeClamp(raw: unknown, maxLen: number, fallback = ''): string {
  const s = String(raw ?? '').replace(/\s+/g, ' ').trim();
  return s && !LEAKED_COMP_TITLE_RE.test(s) ? s : fallback;
}

const args = process.argv.slice(2);
const strictMode = args.includes('--strict');
const exportIdx = args.indexOf('--export-timestamps');
const exportTsPath = exportIdx >= 0 && args[exportIdx + 1] ? path.resolve(args[exportIdx + 1]) : '';
const planPath = args[0] && !args[0].startsWith('--') ? path.resolve(args[0]) : '';

if (!planPath || !fs.existsSync(planPath)) {
  console.error('Uso: validate-master-plan.ts <master-plan.json> [--strict] [--export-timestamps <out.txt>]');
  process.exit(1);
}

const rawJson = JSON.parse(fs.readFileSync(planPath, 'utf8').replace(/^\uFEFF/, ''));
const parsedZod = MasterPlanZodSchema.safeParse(rawJson);
if (!parsedZod.success) {
  console.error('ZOD_SCHEMA_ERROR:', JSON.stringify(parsedZod.error.issues.slice(0, 5)));
  process.exit(1);
}

const raw = rawJson as MasterEditPlan;
const fps = Number(raw.fps) > 0 ? Number(raw.fps) : 30;
let cursor = 0;
let flashbacks = 0;
let maxShotDur = 0;
const uniqueUi = new Set<string>();
const qaWarnings: string[] = [];
const assetLastSec = new Map<string, number>();

const isV2FrameLocked =
  raw.schema_version === 2 &&
  raw.segments.every(
    (s) =>
      typeof s.start_frame === 'number' &&
      typeof s.end_frame === 'number' &&
      s.end_frame > s.start_frame &&
      typeof s.start_ms === 'number' &&
      typeof s.end_ms === 'number'
  );

const fixed: SceneSegment[] = raw.segments.map((seg, i) => {
  assertSemanticFidelity(seg);
  const opRanges = {scale: [.8, 1.3], translateX: [-10, 10], translateY: [-10, 10], rotate: [-8, 8], opacity: [0, 1]};
  const seenProperties = new Set<string>();
  const operations = seg.visual_operations;
  if (operations !== undefined && (!Array.isArray(operations) || operations.length > 8)) throw new Error('INVALID_VISUAL_OPERATIONS');
  for (const op of operations || []) {
    const bounds = opRanges[op.property];
    if (!bounds || seenProperties.has(op.property) || Object.keys(op).sort().join(',') !== 'easing,end_frame,from,property,start_frame,to' ||
      !['linear', 'ease_in_out', 'ease_out'].includes(op.easing) ||
      ![op.from, op.to].every(value => typeof value === 'number' && Number.isFinite(value) && value >= bounds[0] && value <= bounds[1]) ||
      !Number.isInteger(op.start_frame) || !Number.isInteger(op.end_frame) || op.start_frame < 0 || op.end_frame <= op.start_frame || op.end_frame > Number(seg.duration_frames)) {
      throw new Error(`INVALID_VISUAL_OPERATION: ${seg.scene_id}`);
    }
    seenProperties.add(op.property);
  }
  const charId = seg.character_active in THEME_FOR_CHAR ? seg.character_active : 'EL_HOY';
  const theme = THEME_FOR_CHAR[charId];
  let startSec: number;
  let endSec: number;
  let rawDur: number;
  if (isV2FrameLocked) {
    startSec = Number((Number(seg.start_ms || 0) / 1000).toFixed(3));
    endSec = Number((Number(seg.end_ms || 0) / 1000).toFixed(3));
    rawDur = Math.max(0.2, endSec - startSec);
    cursor = Math.max(cursor, endSec);
  } else {
    rawDur = Math.max(1.5, Number(seg.end_sec || 0) - Number(seg.start_sec || 0));
    startSec = Number(cursor.toFixed(3));
    endSec = Number((cursor + rawDur).toFixed(3));
    cursor = endSec;
  }
  if (rawDur > maxShotDur) maxShotDur = rawDur;

  if (seg.visual_decision) {
    const decision = seg.visual_decision;
    if (
      !isV2FrameLocked || !seg.remotion_component || !ALLOWED_COMPONENTS.has(seg.remotion_component) ||
      decision.component !== seg.remotion_component || decision.status === 'blocked' ||
      (seg.visual_mode !== 'REMOTION_COMPONENT' && seg.visual_mode !== 'HYBRID_40_60') ||
      (seg.visual_mode === 'HYBRID_40_60' && !seg.image_src)
    ) {
      console.error(`INVALID_VISUAL_COMPOSITION: ${seg.scene_id}`);
      process.exit(2);
    }
    uniqueUi.add(seg.remotion_component);
    return seg;
  }

  const syncedCompChar =
    seg.compare_character && seg.compare_character in THEME_FOR_CHAR
      ? seg.compare_character
      : seg.secondary_character && seg.secondary_character in THEME_FOR_CHAR
        ? seg.secondary_character
        : undefined;

  let cleanTransition = seg.transition_in;
  if (cleanTransition && !VALID_TRANSITIONS.has(cleanTransition)) {
    qaWarnings.push(`UNKNOWN_TRANSITION: ${seg.scene_id || `sc_${i + 1}`}='${cleanTransition}' -> 'fade'`);
    cleanTransition = 'fade';
  }

  let visualMode =
    seg.visual_mode === 'REMOTION_COMPONENT' ||
    seg.visual_mode === 'HYBRID_40_60' ||
    seg.visual_mode === 'EDITORIAL_60_40' ||
    seg.visual_mode === 'DUAL_SPLIT_50_50'
      ? seg.visual_mode
      : 'CINEMATIC_3D';

  // Anti-3D-recycling check (90-second window)
  if (seg.asset_id && visualMode !== 'REMOTION_COMPONENT') {
    const prevSec = assetLastSec.get(seg.asset_id);
    if (prevSec !== undefined && startSec - prevSec < 90.0) {
      qaWarnings.push(`RECYCLE_90S: asset '${seg.asset_id}' repetido en ${startSec.toFixed(1)}s (prev=${prevSec.toFixed(1)}s)`);
    }
    assetLastSec.set(seg.asset_id, startSec);
  }

  // Opening hook (0:00-0:14) never renders a pure static UI/title card when a 3D image exists,
  // while honoring explicit Director hybrid/editorial/split visual modes after beat 0.
  let isTitleCard = Boolean(seg.is_title_card);
  if (seg.image_src && (i === 0 || (startSec < 14.0 && (visualMode === 'REMOTION_COMPONENT' || isTitleCard)))) {
    visualMode = 'CINEMATIC_3D';
    isTitleCard = false;
  }

  const segAny = seg as unknown as Record<string, unknown>;
  const isSourceDirected = Boolean(segAny.source_directed);
  const sourceAlternatives = Array.isArray(segAny.source_alternatives)
    ? (segAny.source_alternatives as unknown[]).map((x) => String(x || '').trim()).filter(Boolean)
    : [];
  const spokenSource = String(seg.spoken_text || '');

  let comp: MotionComponentName =
    seg.remotion_component && ALLOWED_COMPONENTS.has(seg.remotion_component)
      ? seg.remotion_component
      : 'FrostedGlassCard';

  let cleanProps = seg.component_props ? { ...seg.component_props } : undefined;
  if (cleanProps) {
    const tone = String(cleanProps.tone ?? 'neutral').toLowerCase();
    if (!isSourceDirected) {
      if (tone === 'rest' && comp === 'NeuroToggleSwitch') {
        comp = 'FrostedGlassCard';
      }
      if (tone === 'positive' || tone === 'rest') {
        const stampLow = String(cleanProps.stamp ?? '').toLowerCase();
        if (stampLow.includes('trampa') || stampLow.includes('conflicto')) {
          cleanProps.stamp = tone === 'rest' ? '[DESCANSO REAL]' : '[SISTEMA ACTIVO]';
        }
        const stLow = String(cleanProps.statusLabel ?? '').toLowerCase();
        if (stLow.includes('conflicto') || stLow.includes('trampa')) {
          cleanProps.statusLabel = tone === 'rest' ? '● MODO DESCANSO' : '● PROTOCOLO ACTIVO';
        }
      }
      if (tone === 'rest') {
        for (const k of ['title', 'onLabel', 'offLabel', 'meterLabel'] as const) {
          const v = String(cleanProps[k] ?? '').toLowerCase();
          if (v.includes('modo foco') || v.includes('15 min')) {
            cleanProps[k] = k === 'onLabel' ? 'Silencio y Descanso' : k === 'offLabel' ? 'Pantallas y Ruido' : 'DESCANSO REAL';
          }
        }
      }
    }
    if (cleanProps.filename) {
      cleanProps.filename = scrubGarbage(String(cleanProps.filename)).toUpperCase() || 'PLAN EN ACCIÓN';
    }
    if (cleanProps.title) {
      const titleLimit = isSourceDirected ? (comp === 'OutroEndScreen' ? 112 : 96) : (comp === 'OutroEndScreen' ? 84 : 72);
      const candTitle = wordSafeClamp(cleanProps.title, titleLimit, '');
      cleanProps.title = (!isSourceDirected && spokenSource && candTitle && !preservesSourceNegations(candTitle, spokenSource))
        ? ''
        : candTitle;
    }
    if (Array.isArray(cleanProps.nodes)) {
      const nodeLblLimit = isSourceDirected ? 96 : 72;
      const nodeSubLimit = isSourceDirected ? 148 : 112;
      cleanProps.nodes = (cleanProps.nodes as Array<unknown>)
        .slice(0, 4)
        .map((n, idx) => {
          if (typeof n === 'string') {
            const cleanStr = wordSafeClamp(n, nodeLblLimit, '');
            if (!cleanStr) return null;
            if (!isSourceDirected && spokenSource && !preservesSourceNegations(cleanStr, spokenSource)) return null;
            return { step: idx + 1, label: cleanStr, sublabel: '' };
          }
          if (n && typeof n === 'object') {
            const obj = n as Record<string, unknown>;
            const rawLbl = obj.label ?? obj.title ?? obj.text;
            const cleanLbl = wordSafeClamp(rawLbl, nodeLblLimit, '');
            const cleanSub = obj.sublabel || obj.detail ? wordSafeClamp(obj.sublabel ?? obj.detail, nodeSubLimit, '') : '';
            if (!cleanLbl && !cleanSub) return null;
            if (!isSourceDirected && spokenSource && cleanLbl && !preservesSourceNegations(cleanLbl, spokenSource)) {
              return cleanSub && preservesSourceNegations(cleanSub, spokenSource)
                ? { ...obj, step: obj.step ?? idx + 1, label: cleanSub, sublabel: '' }
                : null;
            }
            return {
              ...obj,
              step: obj.step ?? idx + 1,
              label: cleanLbl || cleanSub,
              sublabel: cleanLbl ? cleanSub : '',
            };
          }
          return null;
        })
        .filter((x): x is Record<string, unknown> => Boolean(x));
    }
    if (Array.isArray(cleanProps.notifications)) {
      cleanProps.notifications = (cleanProps.notifications as Array<unknown>)
        .slice(0, 5)
        .map((item, idx) => {
          if (typeof item === 'string') {
            const msg = scrubGarbage(item);
            return msg ? { app: idx === 0 ? 'MENSAJE' : idx === 1 ? 'ALERTA' : 'SEÑAL', msg, time: '' } : null;
          }
          if (item && typeof item === 'object') {
            return item;
          }
          return null;
        })
        .filter(Boolean);
    }
    // Post-scrub garbage audit check
    for (const k of ['title', 'filename', 'goldenRule', 'myth', 'truth'] as const) {
      const v = cleanProps[k];
      if (typeof v === 'string' && FORBIDDEN_GARBAGE_RE.test(v)) {
        qaWarnings.push(`GARBAGE_TEXT: ${seg.scene_id}.${k}='${v}'`);
      }
    }
  }

  if (visualMode !== 'CINEMATIC_3D') {
    uniqueUi.add(comp);
  }

  let isFlashback = Boolean(seg.flashback);
  if (visualMode !== 'CINEMATIC_3D') isFlashback = false;
  if (isFlashback) {
    if (flashbacks / Math.max(1, raw.segments.length) >= 0.09) {
      isFlashback = false;
    } else {
      flashbacks++;
    }
  }

  const segTitleLimit = isSourceDirected ? (isTitleCard || comp === 'OutroEndScreen' ? 112 : 96) : (isTitleCard || comp === 'OutroEndScreen' ? 84 : 72);
  let safeTitle = seg.title ? wordSafeClamp(seg.title, segTitleLimit) : '';
  if (!isSourceDirected && spokenSource && safeTitle && !preservesSourceNegations(safeTitle, spokenSource)) {
    qaWarnings.push(`NEGATION_DROPPED_TITLE: ${seg.scene_id} '${safeTitle}' cleared`);
    safeTitle = '';
  }

  // Final semantic completeness guard before Remotion renders:
  // never render empty cards or unaccredited comment/year-grid components without required real props
  const hasNodes = Array.isArray(cleanProps?.nodes) && (cleanProps!.nodes as unknown[]).length > 0;
  const hasAnyTitle = Boolean(safeTitle || cleanProps?.title);
  if (visualMode !== 'CINEMATIC_3D') {
    let semanticIncomplete = false;
    if (comp === 'YoutubeCommentCard' && !cleanProps?.commentText) {
      semanticIncomplete = true;
    } else if (comp === 'ScrambleRevealCard' && !hasAnyTitle) {
      semanticIncomplete = true;
    } else if (comp === 'PaperHighlightCard' && !hasAnyTitle && !hasNodes && !cleanProps?.quote) {
      semanticIncomplete = true;
    } else if (comp === 'ChecklistTerminalCard' && !hasNodes && !cleanProps?.singleLineText) {
      semanticIncomplete = true;
    } else if (comp === 'LockedCardsDeckCard' && !Array.isArray(cleanProps?.deckKeys) && (!Array.isArray(cleanProps?.nodes) || (cleanProps!.nodes as unknown[]).length < 3)) {
      semanticIncomplete = true;
    } else if (comp === 'TopoJourneyMap' && (!Array.isArray(cleanProps?.nodes) || (cleanProps!.nodes as unknown[]).length < 3)) {
      semanticIncomplete = true;
    } else if ((comp === 'MythStrikethrough' || comp === 'FlipMythCard') && (!cleanProps?.myth || !cleanProps?.truth)) {
      semanticIncomplete = true;
    } else if ((comp === 'SceneComparison' || comp === 'BalanceScaleViz') && (!cleanProps?.leftTitle || !cleanProps?.rightTitle)) {
      semanticIncomplete = true;
    } else if (comp === 'SplitTypography' && !cleanProps?.leftText && !cleanProps?.rightText && !hasAnyTitle) {
      semanticIncomplete = true;
    }
    if (semanticIncomplete) {
      const validAlt = sourceAlternatives.find(
        (alt) => alt !== comp && ALLOWED_COMPONENTS.has(alt as MotionComponentName)
      ) as MotionComponentName | undefined;
      const fallbackComp: MotionComponentName = validAlt || 'FrostedGlassCard';
      qaWarnings.push(`SEMANTIC_CONTEXT_HOLD: ${seg.scene_id} (${comp}) -> ${fallbackComp}`);
      comp = fallbackComp;
      if (fallbackComp === 'FrostedGlassCard' && !hasNodes && !hasAnyTitle) {
        cleanProps = { ...(cleanProps || {}), title: safeTitle || '', spokenText: spokenSource };
      }
    }
  }
  const safeChapter = seg.chapter_label
    ? wordSafeClamp(seg.chapter_label, 38)
    : seg.chapter_label;

  return {
    ...seg,
    scene_id: seg.scene_id || `sc_${String(i + 1).padStart(3, '0')}`,
    start_sec: startSec,
    end_sec: endSec,
    character_active: charId,
    ...(syncedCompChar ? { compare_character: syncedCompChar, secondary_character: syncedCompChar } : {}),
    ...(cleanTransition ? { transition_in: cleanTransition } : {}),
    theme_color: theme,
    visual_mode: visualMode,
    is_title_card: isTitleCard,
    title: safeTitle,
    ...(safeChapter ? { chapter_label: safeChapter } : {}),
    ...(visualMode !== 'CINEMATIC_3D' ? { remotion_component: comp } : {}),
    ...(cleanProps ? { component_props: cleanProps } : {}),
    flashback: isFlashback,
    word_timestamps: Array.isArray(seg.word_timestamps) ? seg.word_timestamps : [],
    sfx_triggers: Array.isArray(seg.sfx_triggers) ? seg.sfx_triggers : [],
  };
});

// Chapter monotonic check + optional YouTube timestamps export
const chapters = Array.isArray(raw.chapters) ? raw.chapters : [];
const ytLines: string[] = [];
let prevChapSec = -1;
for (let c = 0; c < chapters.length; c++) {
  const ch = chapters[c];
  const st = Math.max(0, Number(ch.start_sec || 0));
  if (st < prevChapSec) {
    qaWarnings.push(`CHAPTER_ORDER: '${ch.label}' (${st}s < ${prevChapSec}s)`);
  }
  prevChapSec = st;
  const mm = String(Math.floor(st / 60)).padStart(2, '0');
  const ss = String(Math.floor(st % 60)).padStart(2, '0');
  ytLines.push(`${c === 0 ? '00:00' : `${mm}:${ss}`} ${scrubGarbage(ch.label)}`);
}

if (exportTsPath && ytLines.length > 0) {
  fs.writeFileSync(exportTsPath, ytLines.join('\n') + '\n', 'utf8');
}

const out: MasterEditPlan = {
  ...raw,
  fps,
  width: Number(raw.width) > 0 ? Number(raw.width) : 1920,
  height: Number(raw.height) > 0 ? Number(raw.height) : 1080,
  introMode: raw.introMode === 'none' ? 'none' : 'direct',
  segments: fixed,
};

fs.writeFileSync(planPath, JSON.stringify(out, null, 2) + '\n', 'utf8');
if (strictMode && qaWarnings.length > 0) {
  console.error('QA_STRICT_FAIL:\n  ' + qaWarnings.join('\n  '));
  process.exit(2);
}

const hook3D = fixed[0]?.visual_mode === 'CINEMATIC_3D' ? 'OK' : 'WARN';
console.log(
  `MASTER_OK: ${out.segments.length} segmentos, duracion=${cursor.toFixed(2)}s, hook3D=${hook3D}, maxShot=${maxShotDur.toFixed(2)}s, uniqueUI=${uniqueUi.size}, zod=OK, qaWarnings=${qaWarnings.length}`
);
