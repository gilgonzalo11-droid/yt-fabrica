import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import type { MasterEditPlan } from '../src/types/master';

/**
 * Fast QA Snapshot Renderer ("Modo QA de Placas"):
 * Renders 1 PNG frame per graphic/title/kinetic/outro card into qa_placas/
 * so the creator can inspect all overlays in ~25 seconds BEFORE running a full 12-min 1080p render.
 *
 * Usage: bun run scripts/qa-stills.ts [master-plan.json] [out-dir] [max-cards]
 */
const remotionRoot = path.resolve(import.meta.dir, '..');
const planPath = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.join(remotionRoot, 'public', 'master-plan.json');
const outDir = process.argv[3]
  ? path.resolve(process.argv[3])
  : path.join(remotionRoot, 'out', 'qa_placas');
const maxCards = Math.max(1, Number(process.argv[4] || 24));

if (!fs.existsSync(planPath)) {
  console.error(`No existe el plan maestro: ${planPath}`);
  process.exit(1);
}

const plan = JSON.parse(fs.readFileSync(planPath, 'utf8').replace(/^\uFEFF/, '')) as MasterEditPlan;
const fps = Number(plan.fps) > 0 ? Number(plan.fps) : 30;
const segments = Array.isArray(plan.segments) ? plan.segments : [];

const targets = segments
  .filter((s) => s.visual_mode !== 'CINEMATIC_3D' || s.is_title_card)
  .slice(0, maxCards);

fs.mkdirSync(outDir, { recursive: true });
const tmpProps = path.join(outDir, '_qa_props.json');
fs.writeFileSync(tmpProps, JSON.stringify({ plan }), 'utf8');

const bunxExe = process.platform === 'win32' ? 'bunx.exe' : 'bunx';
const generated: Array<{ file: string; scene_id: string; component: string; sec: number; title: string }> = [];

try {
  for (let i = 0; i < targets.length; i++) {
    const seg = targets[i];
    const dur = Math.max(1.0, seg.end_sec - seg.start_sec);
    // Capture at ~68% into the card so springs, typing, stamps and kinetic words are settled & readable
    const snapSec = seg.start_sec + dur * 0.68;
    const frame = Math.max(0, Math.round(snapSec * fps));
    const compTag = (seg.is_title_card ? 'TitleCard' : seg.remotion_component || 'Card').replace(/[^A-Za-z0-9_-]/g, '');
    const outPng = path.join(outDir, `${String(i + 1).padStart(2, '0')}_${seg.scene_id}_${compTag}.png`);

    execFileSync(
      bunxExe,
      [
        '--bun',
        'remotion',
        'still',
        'src/index.ts',
        'ReiniciaMaster',
        outPng,
        `--frame=${frame}`,
        `--props=${tmpProps}`,
      ],
      { cwd: remotionRoot, stdio: 'pipe' }
    );
    generated.push({
      file: path.basename(outPng),
      scene_id: seg.scene_id,
      component: compTag,
      sec: Number(snapSec.toFixed(1)),
      title: String(seg.title || ''),
    });
    console.log(`  [QA ${i + 1}/${targets.length}] ${path.basename(outPng)} @ ${snapSec.toFixed(1)}s`);
  }
} finally {
  if (fs.existsSync(tmpProps)) {
    try {
      fs.unlinkSync(tmpProps);
    } catch {
      // ignore
    }
  }
}

fs.writeFileSync(path.join(outDir, 'qa_manifest.json'), JSON.stringify({ count: generated.length, cards: generated }, null, 2), 'utf8');
console.log(`QA_STILLS_OK: ${generated.length} capturas listas en ${outDir}`);
