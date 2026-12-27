import {readFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {bundle} from '@remotion/bundler';
import {openBrowser, renderStill, selectComposition} from '@remotion/renderer';

const [target, browserExecutable] = process.argv.slice(2);
const directory = resolve(target);
const readProps = async (name) => JSON.parse(await readFile(resolve(directory, name), 'utf8'));
const inputProps = await readProps('validator.json').then((plan) => ({plan}));
const serveUrl = await bundle({
  entryPoint: resolve('remotion/src/index.ts'),
  publicDir: resolve(directory, 'public'),
});
console.log('Bundle listo');
const puppeteerInstance = await openBrowser('chrome', {browserExecutable});
try {
  const composition = await selectComposition({id: 'ReiniciaMaster', serveUrl, inputProps, puppeteerInstance});
  for (const [name, frame] of [['pasos-completo', 48], ['comparacion-callback', 90], ['documental', 153], ['motion-oscuro', 213]]) {
    await renderStill({
      composition, serveUrl, inputProps, puppeteerInstance, frame, scale: 0.5,
      imageFormat: 'png', output: resolve(directory, name + '.png'),
    });
    console.log(name + ' ' + frame);
  }
  for (const name of ['enrutamiento-antes', 'enrutamiento-despues']) {
    const variant = await readProps(name + '.json');
    const variantComposition = await selectComposition({id: 'ReiniciaMaster', serveUrl, inputProps: variant, puppeteerInstance});
    await renderStill({
      composition: variantComposition, serveUrl, inputProps: variant, puppeteerInstance,
      frame: 48, scale: 0.5, imageFormat: 'png', output: resolve(directory, name + '.png'),
    });
    console.log(name + ' 48');
  }
} finally {
  await puppeteerInstance.close({silent: false});
}
