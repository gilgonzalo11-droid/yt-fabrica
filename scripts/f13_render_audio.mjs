// The same Remotion composition evaluates the Phase 4 mix once for every engine.
// PCM output has no video encoding/CRF; the video render profile remains CRF 22.
import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {bundle} from '@remotion/bundler';
import {openBrowser, renderMedia, selectComposition} from '@remotion/renderer';

const [propsPath, publicDir, output, browserExecutable] = process.argv.slice(2);
const inputProps = JSON.parse(await readFile(propsPath, 'utf8'));
const serveUrl = await bundle({entryPoint: resolve('remotion/src/index.ts'), publicDir: resolve(publicDir),
  outDir: resolve(publicDir, '../bundle'), webpackOverride: config => ({...config, cache: false})});
const puppeteerInstance = await openBrowser('chrome', {browserExecutable});
try {
  const composition = await selectComposition({id: 'ReiniciaMaster', serveUrl, inputProps, puppeteerInstance});
  await renderMedia({composition, serveUrl, inputProps, puppeteerInstance, codec: 'wav',
    outputLocation: output, concurrency: 2, enforceAudioTrack: true});
} finally {
  await puppeteerInstance.close({silent: false});
}
