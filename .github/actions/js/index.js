const e = (s) => (s === undefined ? '<undef>' : s.replace(/\r/g, '\\r').replace(/\n/g, '\\n'));
const k = process.env.INPUT_K;
for (const p of ['V', 'M']) console.log(`DIFF::${k}_${p}=${e(process.env['INPUT_' + p])}`);
