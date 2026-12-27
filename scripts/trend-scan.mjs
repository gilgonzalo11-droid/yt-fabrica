import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const CFG_PATH = path.join(ROOT, 'config', 'trends.json');
const ENV_PATH = path.join(ROOT, '.env');
const OUT_DIR = path.join(ROOT, 'out', 'trends');

const cfg = JSON.parse(fs.readFileSync(CFG_PATH, 'utf8').replace(/^\uFEFF/, ''));
const WEEKLY = process.argv.includes('--weekly');
const env = fs.existsSync(ENV_PATH)
  ? Object.fromEntries(
      fs
        .readFileSync(ENV_PATH, 'utf8')
        .replace(/^\uFEFF/, '')
        .split(/\r?\n/)
        .filter((l) => l.includes('=') && !l.trim().startsWith('#'))
        .map((l) => {
          const i = l.indexOf('=');
          return [
            l.slice(0, i).trim(),
            l.slice(i + 1).trim().replace(/^["']|["']$/g, ''),
          ];
        })
    )
  : {};

const KEY =
  process.env.YT_API_KEY ||
  process.env.YOUTUBE_API_KEY ||
  process.env.YT_KEY ||
  env.YT_API_KEY ||
  env.YOUTUBE_API_KEY ||
  env.YT_KEY;

if (!KEY || KEY.startsWith('PEGA')) {
  console.error('Falta YT_API_KEY / YOUTUBE_API_KEY en .env (clave gratis de YouTube Data API v3)');
  process.exit(1);
}

let units = 0;
const api = async (endpoint, params, cost) => {
  if (units + cost > cfg.quotaLimit) throw new Error('quota-guard');
  units += cost;
  const u = new URL('https://www.googleapis.com/youtube/v3/' + endpoint);
  Object.entries({ ...params, key: KEY }).forEach(([k, v]) => u.searchParams.set(k, String(v)));
  const r = await fetch(u);
  if (!r.ok) throw new Error(`${endpoint} ${r.status} ${(await r.text()).slice(0, 160)}`);
  return r.json();
};

const secs = (d) => {
  const m = /PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?/.exec(d || '') || [];
  return (+m[1] || 0) * 3600 + (+m[2] || 0) * 60 + (+m[3] || 0);
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const avg = (a) => a.reduce((x, y) => x + y, 0) / (a.length || 1);

const suggest = async (q) => {
  try {
    const res = await fetch(
      'https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=es&q=' +
        encodeURIComponent(q)
    );
    const json = await res.json();
    return Array.isArray(json?.[1]) ? json[1] : [];
  } catch {
    return [];
  }
};

let gt = null;
try {
  gt = (await import('google-trends-api')).default;
} catch {
  gt = null;
}

async function growth(kw) {
  // Señal A: crecimiento relativo (últimos 28 días vs 28 previos), Google Trends
  if (!gt) return null;
  try {
    const r = JSON.parse(
      await gt.interestOverTime({
        keyword: kw,
        geo: cfg.regions[0],
        startTime: new Date(Date.now() - 90 * 864e5),
      })
    );
    const v = (r?.default?.timelineData ?? []).map((x) => x.value[0]);
    if (v.length < 56) return null;
    const a = avg(v.slice(-28));
    const b = avg(v.slice(-56, -28));
    return b ? a / b - 1 : null;
  } catch {
    return null;
  }
}

const seen = new Map(); // videoId -> registro
async function scan(q, region) {
  const pub = new Date(Date.now() - cfg.windowDays * 864e5).toISOString();
  const s = await api(
    'search',
    {
      part: 'snippet',
      q,
      type: 'video',
      regionCode: region,
      relevanceLanguage: cfg.language,
      videoDuration: 'medium',
      publishedAfter: pub,
      order: 'viewCount',
      maxResults: 50,
    },
    100
  );
  const ids = (s.items ?? []).map((i) => i.id?.videoId).filter(Boolean);
  if (!ids.length) return;

  const v = await api('videos', { part: 'snippet,statistics,contentDetails', id: ids.join(',') }, 1);
  const vItems = v.items ?? [];
  const chIds = [...new Set(vItems.map((i) => i.snippet?.channelId).filter(Boolean))];
  if (!chIds.length) return;

  const ch = {};
  for (let i = 0; i < chIds.length; i += 50) {
    const chunk = chIds.slice(i, i + 50);
    const c = await api('channels', { part: 'statistics', id: chunk.join(',') }, 1);
    for (const item of c.items ?? []) {
      ch[item.id] = item.statistics;
    }
  }

  for (const it of vItems) {
    const st = ch[it.snippet?.channelId];
    if (!st || st.hiddenSubscriberCount || seen.has(it.id)) continue;
    const views = +it.statistics?.viewCount || 0;
    const hrs = Math.max(1, (Date.now() - Date.parse(it.snippet?.publishedAt)) / 36e5);
    seen.set(it.id, {
      q,
      region,
      id: it.id,
      title: it.snippet?.title ?? '',
      channel: it.snippet?.channelTitle ?? '',
      channelId: it.snippet?.channelId ?? '',
      subs: +st.subscriberCount || 0,
      views,
      vph: Math.round(views / hrs),
      days: +(hrs / 24).toFixed(1),
      dur: secs(it.contentDetails?.duration),
      lang: (it.snippet?.defaultAudioLanguage || it.snippet?.defaultLanguage || '').toLowerCase(),
      breakout: +(views / Math.max(1, (+st.viewCount || 0) / Math.max(1, +st.videoCount || 1))).toFixed(1),
    });
  }
}

// Consultas: diario = semillas x países; semanal = además 3 sugerencias de autocompletado por semilla (AR)
const jobs = cfg.seeds.flatMap((q) => cfg.regions.map((r) => [q, r]));
if (WEEKLY) {
  for (const q of cfg.seeds) {
    const sugs = (await suggest(q)).filter((x) => x !== q).slice(0, 3);
    for (const sug of sugs) jobs.push([sug, cfg.regions[0]]);
  }
}

for (const [q, r] of jobs) {
  try {
    await scan(q, r);
  } catch (e) {
    if (e.message === 'quota-guard') {
      console.warn('Cuota diaria casi agotada, corto acá.');
      break;
    }
    console.warn('skip', q, r, e.message);
  }
}

// Filtros no negociables: idioma, tamaño de canal, formato largo 8-20 min
const all = [...seen.values()];
const passes = (r) =>
  r.dur >= cfg.minDur &&
  r.dur <= cfg.maxDur &&
  r.subs >= cfg.minSubs &&
  r.subs <= cfg.maxSubs &&
  (!r.lang || r.lang.startsWith(cfg.language));

const date = new Date().toISOString().slice(0, 10);
const fmt = (n) => n.toLocaleString('es-AR');

fs.mkdirSync(OUT_DIR, { recursive: true });

// Señal B (diario): velocidad en videos < 14 días
const vph = all
  .filter((r) => passes(r) && r.days <= cfg.vphDays)
  .sort((a, b) => b.vph - a.vph)
  .slice(0, 10);
fs.writeFileSync(path.join(OUT_DIR, `${date}-vph.json`), JSON.stringify(vph, null, 2) + '\n');

// Consolidación por tema (3 señales + regla anti-ruido de 3 canales distintos)
const byQ = {};
all.forEach((r) => (byQ[r.q] ??= []).push(r));
const cands = [];
for (const [q, rows] of Object.entries(byQ)) {
  const ok = rows.filter(passes);
  const br = ok.filter((r) => r.breakout >= cfg.minBreakout);
  const channels = new Set(br.map((r) => r.channelId)).size;
  const best = [...(br.length ? br : ok)].sort((a, b) => b.vph - a.vph)[0];
  if (!best) continue;
  const big = rows.filter((r) => r.subs > 100000).length / rows.length;
  cands.push({
    q,
    channels,
    best,
    growth: null,
    competition: big > 0.6 ? 'alta' : big > 0.3 ? 'media' : 'baja',
  });
}

cands.sort((a, b) => b.channels - a.channels || b.best.vph - a.best.vph);
for (const c of cands.slice(0, 10)) {
  if (c.channels >= 2) {
    c.growth = await growth(c.q);
    await sleep(1500);
  }
}

for (const c of cands) {
  c.verdict =
    c.channels >= cfg.minChannels && c.growth > 0
      ? 'HACER'
      : c.channels >= 2
        ? 'VIGILAR'
        : 'DESCARTAR';
}

const rank = { HACER: 0, VIGILAR: 1, DESCARTAR: 2 };
cands.sort(
  (a, b) => rank[a.verdict] - rank[b.verdict] || b.channels - a.channels || b.best.vph - a.best.vph
);
const top = cands.filter((c) => c.verdict !== 'DESCARTAR').slice(0, 3); // 3 candidatos, no 30

const md = [`# Candidatos ${date} (${WEEKLY ? 'semanal' : 'diario'})`, ''];
if (!top.length) {
  md.push('Sin candidatos que pasen los filtros esta vez. Es un resultado válido: no inventes uno.');
}
top.forEach((c, i) =>
  md.push(
    `## ${i + 1}. ${c.q}`,
    `- **Prueba A (búsqueda):** ${
      c.growth == null
        ? 'sin dato de crecimiento, demanda SIN verificar'
        : `${(c.growth * 100).toFixed(0)}% de crecimiento (Trends ${cfg.regions[0]}, 28d vs 28d previos)`
    }`,
    `- **Prueba B (mejor video):** "${c.best.title}" → ${c.best.channel}, ${fmt(c.best.subs)} subs, ${fmt(c.best.views)} vistas, ${fmt(c.best.vph)} VPH, ${c.best.days} días, https://youtu.be/${c.best.id}`,
    `- **Prueba C (ruptura):** ${c.channels} canales distintos con vistas >= ${cfg.minBreakout}x su promedio en ${cfg.windowDays} días`,
    `- **Competencia:** ${c.competition}`,
    `- **Ángulo Reinicia:** PENDIENTE (lo completa el agente, ver agents/radar-tendencias.md)`,
    `- **Veredicto:** ${c.verdict}`,
    ''
  )
);

fs.writeFileSync(path.join(OUT_DIR, `${date}-candidatos.md`), md.join('\n') + '\n');
fs.writeFileSync(path.join(OUT_DIR, `${date}-candidatos.json`), JSON.stringify(top, null, 2) + '\n');
console.log(md.join('\n'));
console.log('\nTop VPH hoy:');
vph.slice(0, 5).forEach((r) => console.log(`- ${fmt(r.vph)} VPH | ${r.channel} (${fmt(r.subs)} subs) | ${r.title}`));
console.log(`\nCuota usada: ${units}/10000`);
