import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {bundle} from '@remotion/bundler';
import {openBrowser, renderStill, selectComposition} from '@remotion/renderer';

const [path, browserExecutable] = process.argv.slice(2);
const directory = resolve(path);
const original = JSON.parse(await readFile(resolve(directory, 'props.json'), 'utf8'));
const serveUrl = await bundle({
  entryPoint: resolve('remotion/src/index.ts'),
  publicDir: resolve(directory, 'public'),
});
const puppeteerInstance = await openBrowser('chrome', {browserExecutable});
try {
  for (const vertical of [false, true]) {
    const inputProps = structuredClone(original);
    if (vertical) Object.assign(inputProps.plan, {width: 1080, height: 1920});
    const caption = inputProps.plan.sound_execution.captions[0];
    // Isolate visual karaoke behavior with deliberately synthetic word times.
    caption.words = [
      {text: 'Sentis', start_sec: .15, end_sec: .6},
      {text: 'que', start_sec: .6, end_sec: .8},
      {text: 'estas', start_sec: .8, end_sec: 1.4},
      {text: 'estancado', start_sec: 1.4, end_sec: 2.1},
    ];
    const composition = await selectComposition({id: 'ReiniciaMaster', serveUrl, inputProps, puppeteerInstance});
    await renderStill({
      composition, serveUrl, inputProps, puppeteerInstance, frame: 30, scale: 0.4,
      imageFormat: 'png', output: resolve(directory, vertical ? 'palabra-vertical.png' : 'palabra-horizontal.png'),
    });
  }
} finally {
  await puppeteerInstance.close({silent: false});
}
