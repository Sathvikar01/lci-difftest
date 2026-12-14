// Exit paths of an ES module node action.
const mode = process.env.INPUT_MODE;
const p = (k, v) => console.log(`DIFF::exm.${mode}.${k}=${v}`);
p('start', 'yes');
p('meta_file', import.meta.url.endsWith('/ex.mjs') ? 'yes' : 'no');
if (mode === 'tla-unsettled') {
  process.on('exit', (c) => console.log(`DIFF::exm.${mode}.code=${c}`));
  await new Promise(() => {});
} else if (mode === 'import-fail') {
  await import('./nope.mjs');
} else if (mode === 'reject') {
  await Promise.reject(new Error('boom'));
} else if (mode === 'exitcode2') {
  process.exitCode = 2;
} else if (mode === 'ok') {
  const { createRequire } = await import('node:module');
  const require = createRequire(import.meta.url);
  p('require', typeof require('node:path').join);
}
