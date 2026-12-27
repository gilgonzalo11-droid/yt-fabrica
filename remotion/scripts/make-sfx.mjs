import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const sfxDir = path.resolve(__dirname, '..', 'public', 'sfx');

const SR = 44100;
const rnd = () => Math.random() * 2 - 1;

function save(name, sec, fn) {
  const n = Math.floor(SR * sec);
  const b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0);
  b.writeUInt32LE(36 + n * 2, 4);
  b.write('WAVEfmt ', 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22);
  b.writeUInt32LE(SR, 24);
  b.writeUInt32LE(SR * 2, 28);
  b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34);
  b.write('data', 36);
  b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) {
    b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, fn(i / SR, sec))) * 26000), 44 + i * 2);
  }
  fs.mkdirSync(sfxDir, { recursive: true });
  fs.writeFileSync(path.join(sfxDir, `${name}.wav`), b);
}

let lp = 0;
save('whoosh', 0.6, (t, d) => {
  const e = Math.sin((Math.PI * t) / d) ** 2;
  lp += (rnd() - lp) * (0.02 + 0.5 * e);
  return lp * e * 2.2;
});

lp = 0;
save('riser', 1.5, (t, d) => {
  const p = t / d;
  lp += (rnd() - lp) * (0.05 + 0.6 * p);
  return (lp * 2 + Math.sin(2 * Math.PI * (200 + 1800 * p * p) * t) * 0.15) * p * p;
});

save('hit', 0.5, (t) => Math.sin(2 * Math.PI * 55 * t) * Math.exp(-6 * t) + rnd() * Math.exp(-30 * t) * 0.5);

console.log(`SFX listos en ${sfxDir}`);
