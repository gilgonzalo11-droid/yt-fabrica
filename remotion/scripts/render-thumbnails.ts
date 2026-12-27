import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import type { MasterEditPlan } from '../src/types/master';

/**
 * Automatic 3-Variant Thumbnail Generator via `remotion still` (1280x720 PNGs):
 * Usage: bun run scripts/render-thumbnails.ts [master-plan.json] [out-dir] [headline]
 */
const remotionRoot = path.resolve(import.meta.dir, '..');
const planPath = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.join(remotionRoot, 'public', 'master-plan.json');
const outDir = process.argv[3]
  ? path.resolve(process.argv[3])
  : path.join(remotionRoot, 'out', 'miniaturas');
const customHeadline = process.argv[4] || '';

if (!fs.existsSync(planPath)) {
  console.error(`No existe el plan maestro: ${planPath}`);
  process.exit(1);
}

const plan = JSON.parse(fs.readFileSync(planPath, 'utf8').replace(/^\uFEFF/, '')) as MasterEditPlan;
const firstSeg = plan.segments.find((s) => s.image_src) ?? plan.segments[0];
const titleSeg = plan.segments.find((s) => s.is_title_card && s.title);
const headline = customHeadline || titleSeg?.title || firstSeg?.title || 'ROMPÉ EL BUCLE HOY';
const subtag = plan.theme === 'stoic' ? 'DISCIPLINA REAL' : plan.theme === 'dopamine' ? 'SISTEMA ANTI-DOPAMINA' : 'MÉTODO REINICIA';
const imageSrc = firstSeg?.image_src || '';
const accent = firstSeg?.theme_color || '#00F5D4';

fs.mkdirSync(outDir, { recursive: true });
const bunxExe = process.platform === 'win32' ? 'bunx.exe' : 'bunx';
const variants = [
  { id: 0 as const, slug: '01_contraste_trio.png' },
  { id: 1 as const, slug: '02_expediente_shock.png' },
  { id: 2 as const, slug: '03_editorial_minimal.png' },
];

for (const v of variants) {
  const tmpProps = path.join(outDir, `_thumb_props_${v.id}.json`);
  const outPng = path.join(outDir, v.slug);
  fs.writeFileSync(
    tmpProps,
    JSON.stringify({ headline, subtag, imageSrc, accent, variant: v.id }),
    'utf8'
  );
  try {
    execFileSync(
      bunxExe,
      ['--bun', 'remotion', 'still', 'src/index.ts', 'ReiniciaThumbnail', outPng, `--props=${tmpProps}`],
      { cwd: remotionRoot, stdio: 'pipe' }
    );
    console.log(`  [THUMB] ${v.slug}`);
  } finally {
    if (fs.existsSync(tmpProps)) fs.unlinkSync(tmpProps);
  }
}

console.log(`THUMBS_OK: 3 variantes exportadas en ${outDir}`);
