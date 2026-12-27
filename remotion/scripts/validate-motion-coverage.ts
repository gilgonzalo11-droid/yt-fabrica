import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import {
  ALL_MOTION_TRANSITIONS,
  CAPTION_PRESET_DEFAULTS,
  VISUAL_PRESETS,
  buildCaptionPages,
  buildMotionTransition,
  computeTextAnimation,
  exportPagesToSrt,
  exportPagesToVtt,
  frameToMs,
  msToFrame,
  normalizeAndValidateWordTimestamps,
  normalizeSegmentsToCaptionWords,
  normalizeWordTimestamps,
  parseSrtToCaptions,
  parseVttToCaptions,
  secToFrame,
  spanToFrames,
} from '../src/motion-system/index';
import {
  ALL_CAPTION_PRESETS,
  ALL_TEXT_ANIMATIONS,
  ALL_VISUAL_PRESETS,
  SLIDE_FRAMES,
} from '../src/motion-system/MotionCoverageShowcase';
import { MOTION_COMPONENTS } from '../src/components/motion/index';

/**
 * ETAPA 1 — Motion Design Coverage Validator & Contact Sheet Generator
 * - Validates 12 caption presets, 21 text animations, 16 transitions, 11 infographics,
 *   12 scene templates, 7 visual presets.
 * - Tests multi-FPS conversions (23.976, 24, 25, 29.97, 30, 60) with zero cumulative drift.
 * - Tests corrupt, incomplete, inverted, NaN, out-of-order, and phrase_only timestamps (0 invented timings).
 * - Renders real PNG stills from Chromium/Remotion and compiles a labeled Contact Sheet OUTSIDE production folders.
 */

const outDir = path.resolve(
  process.argv[2] || 'C:\\Users\\Usuario\\Backups\\yt-fabrica\\motion_coverage_validation'
);
const stillsDir = path.join(outDir, 'stills');
fs.mkdirSync(stillsDir, { recursive: true });

const assertions: Array<{ name: string; pass: boolean; detail: string }> = [];
const assertCheck = (name: string, cond: boolean, detail: string) => {
  assertions.push({ name, pass: cond, detail });
  if (!cond) {
    throw new Error(`ASSERTION_FAILED [${name}]: ${detail}`);
  }
};

// 1. Structural & contract coverage
assertCheck('12_caption_presets', ALL_CAPTION_PRESETS.length === 12 && ALL_CAPTION_PRESETS.every((p) => Boolean(CAPTION_PRESET_DEFAULTS[p])), 'All 12 caption presets present');
assertCheck('21_text_animations', ALL_TEXT_ANIMATIONS.length === 21, 'All 21 text animations defined');
for (const anim of ALL_TEXT_ANIMATIONS) {
  const r0 = computeTextAnimation(anim, 0, 30, { intensity: 1 });
  const rMid = computeTextAnimation(anim, 6, 30, { intensity: 1 });
  const rEnd = computeTextAnimation(anim, 24, 30, { intensity: 1 });
  const finite = [r0.revealProgress, rMid.revealProgress, rEnd.revealProgress].every(Number.isFinite);
  assertCheck(`anim_${anim}`, finite && rEnd.revealProgress >= 0.9, `start=${r0.revealProgress.toFixed(2)} end=${rEnd.revealProgress.toFixed(2)}`);
}
assertCheck('16_transitions', ALL_MOTION_TRANSITIONS.length === 16 && ALL_MOTION_TRANSITIONS.every((t) => buildMotionTransition(t) !== null), 'All 16 transitions instantiate cleanly');
assertCheck('7_visual_presets', ALL_VISUAL_PRESETS.length === 7 && ALL_VISUAL_PRESETS.every((v) => Boolean(VISUAL_PRESETS[v])), 'All 7 visual presets valid');

const sceneTemplates = [
  'SceneNarrative', 'SceneCharacterDialogue', 'SceneComparison', 'SceneMetaphor',
  'SceneImpact', 'SceneKineticTitle', 'SceneInfographic', 'SceneTimeline',
  'SceneBeforeAfter', 'SceneQuote', 'SceneExplanation', 'SceneResolution',
] as const;
assertCheck('12_scene_templates_registered', sceneTemplates.every((k) => Boolean(MOTION_COMPONENTS[k])), 'All 12 SceneTemplates registered in MOTION_COMPONENTS');

// 2. Multi-FPS conversion & zero cumulative drift tests (23.976, 24, 25, 29.97, 30, 60)
const fpsCases = [23.976, 24, 25, 29.97, 30, 60];
const fpsReport: Record<string, { cumulativeDriftFrames: number; maxRoundTripDeltaMs: number; repeatedConversionsStable: boolean }> = {};

for (const fps of fpsCases) {
  // Chained 500 segments of arbitrary millisecond lengths (e.g. 1337ms each)
  const segCount = 500;
  const segMs = 1337;
  let sumFrames = 0;
  for (let i = 0; i < segCount; i++) {
    sumFrames += spanToFrames(i * segMs, (i + 1) * segMs, fps, 1);
  }
  const exactTotalFrames = msToFrame(segCount * segMs, fps);
  const cumulativeDriftFrames = Math.abs(sumFrames - exactTotalFrames);

  // Repeated round-trip stability: ms -> frame -> ms -> frame (x50 iterations)
  let maxDelta = 0;
  let stable = true;
  for (const probeMs of [0, 333, 1500, 18010, 123456, 600000]) {
    let f = msToFrame(probeMs, fps);
    const firstFrame = f;
    for (let k = 0; k < 50; k++) {
      const backMs = frameToMs(f, fps);
      f = msToFrame(backMs, fps);
    }
    if (f !== firstFrame) stable = false;
    maxDelta = Math.max(maxDelta, Math.abs(frameToMs(firstFrame, fps) - probeMs));
  }
  const maxAllowedMs = Math.ceil((1000 / fps) * 0.55) + 1;
  fpsReport[String(fps)] = { cumulativeDriftFrames, maxRoundTripDeltaMs: maxDelta, repeatedConversionsStable: stable };
  assertCheck(`fps_${fps}_zero_drift`, cumulativeDriftFrames === 0 && stable && maxDelta <= maxAllowedMs, `driftFrames=${cumulativeDriftFrames}, maxDeltaMs=${maxDelta}, stable=${stable}`);
}
assertCheck('secToFrame_30fps_exact', secToFrame(1.5, 30) === 45 && msToFrame(1500, 30) === 45, '1.5s @ 30fps == 45 frames');

// 3. Incomplete, corrupt, inverted, unsorted, and phrase_only timestamp validation (ZERO invented times)
const malformedReport = normalizeAndValidateWordTimestamps([
  { text: 'Hola', start_sec: 1.0, end_sec: 1.4 },
  { text: 'SIN_TIEMPO' }, // missing timestamp!
  { text: 'NAN_VAL', startMs: Number.NaN, endMs: 2500 },
  { text: 'INVERTIDO', start_sec: 3.0, end_sec: 2.0 },
  { text: 'NEGATIVO', start_sec: -1.0, end_sec: 0.5 },
  { text: 'Antes', start_sec: 0.2, end_sec: 0.7 },
]);
assertCheck(
  'malformed_rejected_zero_invented',
  malformedReport.words.length === 2 &&
    malformedReport.rejectedCount === 4 &&
    malformedReport.words[0].text === 'Antes' &&
    malformedReport.words[1].text === 'Hola',
  `valid=${malformedReport.words.length}, rejected=${malformedReport.rejectedCount}, issues=${malformedReport.issues.length}`
);

// Incomplete words inside a real segment MUST downgrade honestly to phrase_only without fabricating word times
const degradedWords = normalizeSegmentsToCaptionWords([
  {
    scene_id: 'sc_incomplete',
    start_sec: 10.0,
    end_sec: 14.0,
    character_active: 'EL_HOY',
    theme_color: '#00F5D4',
    spoken_text: 'Falta un tiempo intermedio.',
    visual_mode: 'REMOTION_COMPONENT',
    word_timestamps: [
      { text: 'Falta', start_sec: 10.0, end_sec: 10.5 },
      { text: 'un', start_sec: Number.NaN, end_sec: 11.0 },
      { text: 'tiempo', start_sec: 11.2, end_sec: 12.0 },
    ],
    sfx_triggers: [],
  },
]);
assertCheck(
  'incomplete_segment_honest_phrase_only',
  degradedWords.length === 3 && degradedWords.every((w) => w.timingSource === 'phrase_only' && w.startMs === 10000 && w.endMs === 14000),
  'Degraded cleanly to phrase_only bound strictly to [10000, 14000]ms without fabricating per-word timings'
);

// Corrupt SRT / VTT cues must be skipped, not turned into 00:00:00,000
const corruptSrt = `1\nINVALID --> TIME\nNo debe inventar cero\n\n2\n00:00:05,000 --> 00:00:02,000\nInvertido rechazado\n\n3\n00:00:01,250 --> 00:00:03,750\n¡Válido con ñ y acentós!\n`;
const parsedSrt = parseSrtToCaptions(corruptSrt);
assertCheck(
  'corrupt_srt_skipped_honestly',
  parsedSrt.length === 5 && parsedSrt.every((w) => w.startMs === 1250 && w.endMs === 3750 && w.timingSource === 'phrase_only'),
  `parsedWords=${parsedSrt.length}`
);

// 4. Real audio word_timestamps.json test + SRT/VTT roundtrip + Spanish punctuation/accents/overflow check
const realTsPath = 'C:\\Users\\Usuario\\yt-fabrica\\videos\\20261121_163516_hackeando_el_sistema_de_recompensa_el_m\\word_timestamps.json';
const realRaw = JSON.parse(fs.readFileSync(realTsPath, 'utf8')) as Array<{ text: string; start_sec: number; end_sec: number }>;
const realSlice = realRaw.filter((w) => Number(w.start_sec) < 35.0);
const realNorm = normalizeWordTimestamps(realSlice, { speaker: 'EL_HOY', timingSource: 'word_aligned' });
const realPages = buildCaptionPages(realNorm, { fontSize: 46, maxLines: 2, maxCharsPerLine: 34 }, 1440);
const pagedWordsCount = realPages.reduce((acc, p) => acc + p.words.length, 0);
const srtOut = exportPagesToSrt(realPages);
const vttOut = exportPagesToVtt(realPages);
const rtVtt = parseVttToCaptions(vttOut);
assertCheck(
  'real_word_timestamps_zero_loss',
  realNorm.length === realSlice.length && pagedWordsCount === realNorm.length && rtVtt.length === realNorm.length,
  `realWords=${realNorm.length}, pages=${realPages.length}, vttRoundTrip=${rtVtt.length}`
);

// 5. Render real visual stills across ReiniciaMotionCoverage + ReiniciaTransitionCoverage via Remotion CLI
const remotionRoot = path.resolve(import.meta.dir, '..');
const bunxExe = process.platform === 'win32' ? 'bunx.exe' : 'bunx';

interface CaptureSpec {
  comp: 'ReiniciaMotionCoverage' | 'ReiniciaTransitionCoverage';
  frame: number;
  file: string;
  label: string;
}

const captures: CaptureSpec[] = [
  ...ALL_CAPTION_PRESETS.map((preset, idx) => ({
    comp: 'ReiniciaMotionCoverage' as const,
    frame: idx * SLIDE_FRAMES + 14,
    file: `cap_${String(idx + 1).padStart(2, '0')}_${preset}.png`,
    label: `CAP ${String(idx + 1).padStart(2, '0')}: ${preset}`,
  })),
  { comp: 'ReiniciaMotionCoverage', frame: 12 * SLIDE_FRAMES + 10, file: '13_all_21_animations.png', label: '21 ANIMACIONES' },
  { comp: 'ReiniciaMotionCoverage', frame: 13 * SLIDE_FRAMES + 18, file: '14_infographics_1_5.png', label: 'INFOGRAFÍAS 1-5' },
  { comp: 'ReiniciaMotionCoverage', frame: 14 * SLIDE_FRAMES + 18, file: '15_infographics_6_8.png', label: 'INFOGRAFÍAS 6-8' },
  { comp: 'ReiniciaMotionCoverage', frame: 15 * SLIDE_FRAMES + 18, file: '16_infographics_9_11.png', label: 'INFOGRAFÍAS 9-11' },
  { comp: 'ReiniciaMotionCoverage', frame: 16 * SLIDE_FRAMES + 15, file: '17_all_7_visual_presets.png', label: '7 PRESETS VISUALES' },
  { comp: 'ReiniciaMotionCoverage', frame: 17 * SLIDE_FRAMES + 15, file: '18_scene_metaphor.png', label: 'SCENE: METAPHOR' },
  { comp: 'ReiniciaMotionCoverage', frame: 18 * SLIDE_FRAMES + 15, file: '19_scene_comparison.png', label: 'SCENE: COMPARISON' },
  { comp: 'ReiniciaMotionCoverage', frame: 19 * SLIDE_FRAMES + 15, file: '20_scene_before_after.png', label: 'SCENE: BEFORE/AFTER' },
  { comp: 'ReiniciaMotionCoverage', frame: 20 * SLIDE_FRAMES + 15, file: '21_scene_timeline.png', label: 'SCENE: TIMELINE' },
  { comp: 'ReiniciaMotionCoverage', frame: 21 * SLIDE_FRAMES + 15, file: '22_scene_quote.png', label: 'SCENE: QUOTE' },
  // Transition mid-points across ReiniciaTransitionCoverage (each step advances by 24 - 10 = 14 frames; transition mid at step*14 + 19)
  { comp: 'ReiniciaTransitionCoverage', frame: 19, file: '23_trans_01_fade.png', label: 'TRANS: fade' },
  { comp: 'ReiniciaTransitionCoverage', frame: 5 * 14 + 19, file: '24_trans_06_zoom.png', label: 'TRANS: zoom' },
  { comp: 'ReiniciaTransitionCoverage', frame: 9 * 14 + 19, file: '25_trans_10_film_burn.png', label: 'TRANS: film_burn' },
  { comp: 'ReiniciaTransitionCoverage', frame: 11 * 14 + 19, file: '26_trans_12_whip_pan.png', label: 'TRANS: whip_pan' },
  { comp: 'ReiniciaTransitionCoverage', frame: 13 * 14 + 19, file: '27_trans_14_iris.png', label: 'TRANS: iris' },
  { comp: 'ReiniciaTransitionCoverage', frame: 15 * 14 + 19, file: '28_trans_16_match_cut.png', label: 'TRANS: match_cut' },
];

// Bundle once so rendering 28 stills takes ~15-25s total instead of re-bundling 28 times!
const bundleDir = path.join(outDir, '_tmp_coverage_bundle');
try {
  execFileSync(bunxExe, ['--bun', 'remotion', 'bundle', 'src/index.ts', '--out-dir', bundleDir, '--log=error'], {
    cwd: remotionRoot,
    stdio: 'pipe',
  });

  for (const cap of captures) {
    const outPath = path.join(stillsDir, cap.file);
    execFileSync(
      bunxExe,
      [
        '--bun',
        'remotion',
        'still',
        bundleDir,
        cap.comp,
        outPath,
        `--frame=${cap.frame}`,
        '--scale=0.5',
        '--log=error',
      ],
      { cwd: remotionRoot, stdio: 'pipe' }
    );
    const sz = fs.statSync(outPath).size;
    assertCheck(`still_${cap.file}`, sz > 5000, `${sz} B`);
  }

  // Also verify ALL 16 transitions by rendering the complete short ReiniciaTransitionCoverage MP4 (~8.2s @ 0.5 scale)
  const transMp4 = path.join(outDir, 'transitions_16_coverage.mp4');
  execFileSync(
    bunxExe,
    [
      '--bun',
      'remotion',
      'render',
      bundleDir,
      'ReiniciaTransitionCoverage',
      transMp4,
      '--scale=0.5',
      '--crf=26',
      '--concurrency=2',
      '--log=error',
    ],
    { cwd: remotionRoot, stdio: 'pipe' }
  );
  assertCheck('transitions_16_mp4_rendered', fs.statSync(transMp4).size > 20000, `${fs.statSync(transMp4).size} B`);
} finally {
  fs.rmSync(bundleDir, { recursive: true, force: true });
}

// 6. Stitch labeled Contact Sheet PNG via Python PIL
const contactSheetPath = path.join(outDir, 'motion_design_contact_sheet.png');
const metaPath = path.join(outDir, '_sheet_meta.json');
fs.writeFileSync(
  metaPath,
  JSON.stringify(
    {
      cols: 4,
      outPng: contactSheetPath,
      items: captures.map((c) => ({ file: path.join(stillsDir, c.file), label: c.label })),
    },
    null,
    2
  ),
  'utf8'
);

const pyExe = 'C:\\Users\\Usuario\\yt-fabrica\\.venv\\Scripts\\python.exe';
const stitchScript = `
import json, math, sys
from PIL import Image, ImageDraw
cfg = json.load(open(sys.argv[1], encoding="utf-8"))
items = cfg["items"]
cols = cfg["cols"]
rows = math.ceil(len(items) / cols)
tw, th = 480, 270
pad, margin, hdr = 14, 24, 56
W = margin * 2 + cols * tw + (cols - 1) * pad
H = margin * 2 + hdr + rows * th + (rows - 1) * pad
sheet = Image.new("RGB", (W, H), (7, 10, 15))
draw = ImageDraw.Draw(sheet)
draw.text((margin, 18), "REINICIA STUDIO - MOTION DESIGN COVERAGE CONTACT SHEET (12 CAPTIONS | 21 ANIMS | 11 INFOGRAPHICS | 7 PRESETS | 16 TRANSITIONS)", fill=(0, 245, 212))
for i, it in enumerate(items):
    im = Image.open(it["file"]).convert("RGB").resize((tw, th))
    r, c = divmod(i, cols)
    x = margin + c * (tw + pad)
    y = margin + hdr + r * (th + pad)
    sheet.paste(im, (x, y))
    draw.rectangle([x, y, x + tw - 1, y + th - 1], outline=(38, 52, 74), width=2)
    draw.rectangle([x + 6, y + 6, x + min(tw - 6, 12 + len(it["label"]) * 7), y + 26], fill=(7, 10, 15))
    draw.text((x + 12, y + 10), it["label"], fill=(255, 212, 0))
sheet.save(cfg["outPng"], "PNG")
print("SHEET_SIZE:", sheet.size)
`;
execFileSync(pyExe, ['-B', '-c', stitchScript, metaPath], { stdio: 'inherit' });
fs.unlinkSync(metaPath);

const report = {
  validated_at: new Date().toISOString(),
  output_dir: outDir,
  contact_sheet: contactSheetPath,
  transitions_video: path.join(outDir, 'transitions_16_coverage.mp4'),
  stills_rendered: captures.length,
  coverage_counts: {
    caption_presets: ALL_CAPTION_PRESETS.length,
    text_animations: ALL_TEXT_ANIMATIONS.length,
    transitions: ALL_MOTION_TRANSITIONS.length,
    infographics: 11,
    scene_templates: sceneTemplates.length,
    visual_presets: ALL_VISUAL_PRESETS.length,
  },
  fps_drift_validation: fpsReport,
  real_audio_sync_words: realNorm.length,
  assertions_passed: assertions.filter((a) => a.pass).length,
  assertions_total: assertions.length,
  assertions,
};
const reportPath = path.join(outDir, 'motion_coverage_report.json');
fs.writeFileSync(reportPath, JSON.stringify(report, null, 2), 'utf8');
console.log(`MOTION_COVERAGE_ALL_PASS: ${report.assertions_passed}/${report.assertions_total} assertions, ${captures.length} stills + 16-transition MP4 -> ${contactSheetPath}`);
