import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import type { MasterEditPlan } from '../src/types/master';

/**
 * Automatic Contact Sheet Generator ("Hoja de contacto automática"):
 * Extracts 1 fast preview frame every N seconds (default 30s -> ~26 frames for a 13-min video)
 * via `remotion still --scale=0.35`, then stitches them into ONE single PNG overview grid
 * (`hoja_contacto.png`) using FFmpeg `tile` so you inspect the whole video in 10 seconds before exporting.
 *
 * Usage: bun run scripts/contact-sheet.ts [master-plan.json] [out-png] [interval-sec]
 */
const remotionRoot = path.resolve(import.meta.dir, '..');
const planPath = process.argv[2]
  ? path.resolve(process.argv[2])
  : path.join(remotionRoot, 'public', 'master-plan.json');
const outPng = process.argv[3]
  ? path.resolve(process.argv[3])
  : path.join(remotionRoot, 'out', 'hoja_contacto.png');
const intervalSec = Math.max(10, Number(process.argv[4] || 30));

if (!fs.existsSync(planPath)) {
  console.error(`No existe el plan maestro: ${planPath}`);
  process.exit(1);
}

const plan = JSON.parse(fs.readFileSync(planPath, 'utf8').replace(/^\uFEFF/, '')) as MasterEditPlan;
const fps = Number(plan.fps) > 0 ? Number(plan.fps) : 30;
const maxEndSec = plan.segments.reduce((a, s) => Math.max(a, Number(s.end_sec || 0)), 0);
const stamps: number[] = [];
for (let t = 2; t < maxEndSec; t += intervalSec) {
  stamps.push(t);
  if (stamps.length >= 30) break;
}
if (stamps.length === 0) stamps.push(0);

const workDir = path.join(path.dirname(outPng), `_cs_tmp_${Date.now()}`);
fs.mkdirSync(workDir, { recursive: true });
const tmpProps = path.join(workDir, '_cs_props.json');
fs.writeFileSync(tmpProps, JSON.stringify({ plan }), 'utf8');

const bunxExe = process.platform === 'win32' ? 'bunx.exe' : 'bunx';
try {
  for (let i = 0; i < stamps.length; i++) {
    const t = stamps[i];
    const f = Math.max(0, Math.round(t * fps));
    const framePath = path.join(workDir, `f_${String(i + 1).padStart(3, '0')}.png`);
    execFileSync(
      bunxExe,
      [
        '--bun',
        'remotion',
        'still',
        'src/index.ts',
        'ReiniciaMaster',
        framePath,
        `--frame=${f}`,
        '--scale=0.35',
        `--props=${tmpProps}`,
      ],
      { cwd: remotionRoot, stdio: 'pipe' }
    );
  }

  const cols = Math.min(5, Math.max(1, stamps.length));
  const rows = Math.max(1, Math.ceil(stamps.length / cols));
  fs.mkdirSync(path.dirname(outPng), { recursive: true });

  // Stitch PNG tiles cleanly with PIL + stamp exact MM:SS timecodes on every frame (zero FFmpeg filter dependency!)
  const metaPath = path.join(workDir, '_tiles.json');
  fs.writeFileSync(
    metaPath,
    JSON.stringify({
      cols,
      rows,
      outPng,
      items: stamps.map((t, idx) => ({
        file: path.join(workDir, `f_${String(idx + 1).padStart(3, '0')}.png`),
        label: `${String(Math.floor(t / 60)).padStart(2, '0')}:${String(Math.floor(t % 60)).padStart(2, '0')}`,
      })),
    }),
    'utf8'
  );

  const pyStitch = [
    'import json, sys',
    'from PIL import Image, ImageDraw',
    'cfg = json.load(open(sys.argv[1], encoding="utf-8"))',
    'items = cfg["items"]',
    'cols, rows = cfg["cols"], cfg["rows"]',
    'pad, margin = 10, 14',
    'first = Image.open(items[0]["file"]).convert("RGB")',
    'tw, th = first.size',
    'W = margin * 2 + cols * tw + (cols - 1) * pad',
    'H = margin * 2 + rows * th + (rows - 1) * pad',
    'sheet = Image.new("RGB", (W, H), (7, 10, 15))',
    'draw = ImageDraw.Draw(sheet)',
    'for i, it in enumerate(items):',
    '    im = Image.open(it["file"]).convert("RGB").resize((tw, th))',
    '    r, c = divmod(i, cols)',
    '    x = margin + c * (tw + pad)',
    '    y = margin + r * (th + pad)',
    '    sheet.paste(im, (x, y))',
    '    draw.rectangle([x + 8, y + 8, x + 78, y + 32], fill=(7, 10, 15))',
    '    draw.text((x + 16, y + 14), it["label"], fill=(0, 245, 212))',
    'sheet.save(cfg["outPng"], "PNG")',
  ].join('\n');

  execFileSync('python', ['-c', pyStitch, metaPath], { stdio: 'pipe' });
  console.log(`CONTACT_SHEET_OK: ${stamps.length} cuadros (${cols}x${rows}) -> ${outPng}`);
} finally {
  fs.rmSync(workDir, { recursive: true, force: true });
}
