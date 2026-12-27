import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {bundle} from '@remotion/bundler';
import {openBrowser, renderMedia, selectComposition} from '@remotion/renderer';

const [propsPath, publicDir, output, browserExecutable, start, end, scale] = process.argv.slice(2);
const inputProps = JSON.parse(await readFile(propsPath, 'utf8'));
const serveUrl = await bundle({entryPoint: resolve('remotion/src/index.ts'), publicDir: resolve(publicDir),
  outDir: resolve(publicDir, '../bundle'), enableCaching: false});
const puppeteerInstance = await openBrowser('chrome', {browserExecutable});
try {
  const composition = await selectComposition({id: 'ReiniciaMaster', serveUrl, inputProps, puppeteerInstance});
  await renderMedia({composition, serveUrl, inputProps, puppeteerInstance, codec: 'h264',
    outputLocation: output, concurrency: 2, crf: 22, x264Preset: 'veryfast', muted: true,
    frameRange: [Number(start), Number(end)], scale: Number(scale)});
} finally {
  await puppeteerInstance.close({silent: false});
}
