import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DATA_PATH = path.join(__dirname, "data.json");
const PUBLIC_DIR = path.join(__dirname, "public");
const FPS = 30;

function resolveFfprobe() {
  const compositorBase = path.join(__dirname, "..", "node_modules", "@remotion");
  if (fs.existsSync(compositorBase)) {
    for (const entry of fs.readdirSync(compositorBase)) {
      if (entry.startsWith("compositor-")) {
        const candidate = path.join(compositorBase, entry, process.platform === "win32" ? "ffprobe.exe" : "ffprobe");
        if (fs.existsSync(candidate)) {
          return { bin: candidate, prefix: [] };
        }
      }
    }
  }
  const bunExe = process.platform === "win32"
    ? path.join(process.env.USERPROFILE || "", ".bun", "bin", "bun.exe")
    : "bun";
  if (bunExe && fs.existsSync(bunExe)) {
    return { bin: bunExe, prefix: ["x", "--bun", "remotion", "ffprobe"] };
  }
  return { bin: process.platform === "win32" ? "npx.cmd" : "npx", prefix: ["remotion", "ffprobe"] };
}

const FFPROBE = resolveFfprobe();

function probeDurationSeconds(relPublicPath) {
  const cleanRel = String(relPublicPath || "").replace(/^[/\\]+/, "");
  const fullPath = path.join(PUBLIC_DIR, cleanRel);
  if (!cleanRel || !fs.existsSync(fullPath)) {
    throw new Error(`Archivo no encontrado: ${fullPath}`);
  }
  const args = [
    ...FFPROBE.prefix,
    "-v",
    "error",
    "-show_entries",
    "format=duration",
    "-of",
    "csv=p=0",
    fullPath,
  ];
  const raw = execFileSync(FFPROBE.bin, args, {
    cwd: __dirname,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  }).trim();
  const duration = Number.parseFloat(raw);
  if (!Number.isFinite(duration) || duration <= 0) {
    throw new Error(`Duración inválida (${raw}) para ${cleanRel}`);
  }
  return duration;
}

function main() {
  if (!fs.existsSync(DATA_PATH)) {
    throw new Error(`No existe ${DATA_PATH}`);
  }
  const data = JSON.parse(fs.readFileSync(DATA_PATH, "utf8"));
  const escenas = Array.isArray(data.escenas) ? data.escenas : [];

  let totalSceneFrames = 0;
  for (let i = 0; i < escenas.length; i++) {
    const s = escenas[i];
    if (s.audio) {
      const audioPath = path.join(PUBLIC_DIR, String(s.audio).replace(/^[/\\]+/, ""));
      if (fs.existsSync(audioPath)) {
        const dur = probeDurationSeconds(s.audio);
        s.frames = Math.ceil(dur * FPS) + 10;
      } else {
        console.warn(`⚠️ Escena ${i + 1}: audio no encontrado aún (${s.audio}), manteniendo ${s.frames || 150} frames.`);
        if (!s.frames) s.frames = 150;
      }
    } else if (!s.frames) {
      s.frames = 150;
    }

    if (s.tipo === "clip" && s.src) {
      const clipPath = path.join(PUBLIC_DIR, String(s.src).replace(/^[/\\]+/, ""));
      if (fs.existsSync(clipPath)) {
        const clipDur = probeDurationSeconds(s.src);
        s.clipFrames = Math.max(1, Math.floor(clipDur * FPS));
      } else if (!s.clipFrames) {
        s.clipFrames = s.frames;
      }
    }

    totalSceneFrames += Number(s.frames) || 150;
  }

  fs.writeFileSync(DATA_PATH, JSON.stringify(data, null, 2) + "\n", "utf8");
  const introFrames = data.titulo ? 120 : 0;
  const totalFrames = introFrames + totalSceneFrames;
  const totalSeconds = (totalFrames / FPS).toFixed(2);
  console.log(
    `[frames.js OK] ${escenas.length} escena(s) | Intro: ${introFrames}f | Escenas: ${totalSceneFrames}f | Total: ${totalFrames} frames (${totalSeconds} s @ ${FPS}fps)`
  );
}

main();
