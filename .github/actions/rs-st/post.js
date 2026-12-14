const mode = process.env.INPUT_MODE || 'a';
const keys = Object.keys(process.env).filter((k) => k.toUpperCase().startsWith('STATE_')).sort();
const out = {};
for (const k of keys) {
  out[k] = Buffer.from(process.env[k], 'utf8').toString('hex');
}
console.log(`DIFF::post_${mode}=${JSON.stringify(out)}`);
