const phase = process.argv[2] || require('path').basename(process.argv[1], '.js');
const e = process.env;
const v = (x) => (x === undefined ? '<unset>' : x === '' ? '<empty>' : x);
for (const [k, n] of [['ga', 'GITHUB_ACTION'], ['in_act', 'INPUT_ACT'], ['in_w', 'INPUT_W'], ['env_e', 'E']]) {
  console.log(`DIFF::${v(e.INPUT_TAG)}_${phase}_${k}=${v(e[n])}`);
}
