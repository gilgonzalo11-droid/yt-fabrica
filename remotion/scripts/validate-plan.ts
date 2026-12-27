import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { fixPlan } from '../src/editing/planner';
import type { EditPlan } from '../src/editing/types';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const defaultPlanPath = path.resolve(__dirname, '..', 'public', 'edit-plan.json');
const planPath = process.argv[2] ? path.resolve(process.argv[2]) : defaultPlanPath;

if (!fs.existsSync(planPath)) {
  console.error(`No existe el plan de edición en: ${planPath}`);
  process.exit(1);
}

const raw = JSON.parse(fs.readFileSync(planPath, 'utf8').replace(/^\uFEFF/, '')) as EditPlan;
const out = fixPlan(raw);
fs.writeFileSync(planPath, JSON.stringify(out, null, 2) + '\n', 'utf8');

const counts: Record<string, number> = {};
out.scenes.forEach((s) => s.techniques.forEach((t) => (counts[t] = (counts[t] ?? 0) + 1)));
console.log(`OK: ${out.scenes.length} escenas (${planPath})`, counts);
