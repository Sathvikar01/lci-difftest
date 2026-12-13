// @actions/core-style helpers, no dependencies.
const fs = require('fs');
const os = require('os');
const crypto = require('crypto');

function esc(s) { return String(s).replace(/%/g, '%25').replace(/\r/g, '%0D').replace(/\n/g, '%0A'); }
function escP(s) { return esc(s).replace(/:/g, '%3A').replace(/,/g, '%2C'); }
function cmd(name, props, msg) {
  const p = Object.entries(props || {}).map(([k, v]) => `${k}=${escP(v)}`).join(',');
  process.stdout.write(`::${name}${p ? ' ' + p : ''}::${esc(msg)}${os.EOL}`);
}
function fc(kind, name, value) {
  const d = 'ghadelimiter_' + crypto.randomUUID();
  fs.appendFileSync(process.env['GITHUB_' + kind], `${name}<<${d}${os.EOL}${value}${os.EOL}${d}${os.EOL}`, { encoding: 'utf8' });
}
function addPath(p) { fs.appendFileSync(process.env.GITHUB_PATH, p + os.EOL, { encoding: 'utf8' }); }
function mark(k, v) { console.log(`DIFF::${k}=${v}`); }
function hex(s) { return s === undefined ? 'unset' : Buffer.from(s, 'utf8').toString('hex'); }
function keys(prefix) {
  return Object.keys(process.env).filter((k) => k.toUpperCase().startsWith(prefix)).map((k) => k.toUpperCase()).sort().join(',');
}
function onPath(frag) {
  const parts = (process.env.PATH || process.env.Path || '').split(path_delim());
  return parts.some((p) => p.endsWith(frag)) ? 'yes' : 'no';
}
function path_delim() { return process.platform === 'win32' ? ';' : ':'; }
const ALL = ['A_pre', 'B_pre', 'A_main', 'B_main', 'A_post', 'B_post'].map((s) => 'sbmask_' + s).join(' ');

module.exports = (phase) => {
  const n = process.env.INPUT_NAME || 'X';
  const p = `${n}_${phase}`;
  mark(`${p}_statekeys`, keys('STATE_'));
  for (const k of ['pst', 'pst2', 'mst', 'mst2']) mark(`${p}_state_${k}`, hex(process.env['STATE_' + k]));
  mark(`${p}_sbkeys`, keys('SB_'));
  mark(`${p}_onpath`, ['sbpre_A', 'sbpre_B', 'sbpost_A', 'sbpost_B'].map(onPath).join(''));
  mark(`${p}_masks`, ALL);
  if (phase === 'pre') {
    cmd('add-mask', {}, `sbmask_${n}_pre`);
    mark(`${p}_maskself`, `sbmask_${n}_pre`);
    fc('ENV', `SB_${n}_PRE`, `pre-${n}`);
    addPath(require('path').join(process.env.RUNNER_TEMP, `sbpre_${n}`));
    fc('STATE', 'pst', `pre-${n}`);
    cmd('save-state', { name: 'pst2' }, `legacy-pre-${n}`);
    fc('OUTPUT', 'pout', `pre-${n}`);
    cmd('set-output', { name: 'pout2' }, `legacy-pre-${n}`);
    cmd('warning', { title: `PreT ${n}` }, `pre warn ${n}`);
    // stop-commands without a resume: does it carry into main?
    cmd('stop-commands', {}, `sbtokpre${n}`);
    cmd('add-mask', {}, `sbmask_${n}_prestopped`);
  } else if (phase === 'main') {
    mark(`${p}_prestopped`, `sbmask_${n}_prestopped`);
    fc('STATE', 'mst', `l1-${n}\nl2`);
    cmd('save-state', { name: 'mst2' }, `legacy%main-${n}`);
    fc('OUTPUT', 'mout', `m-${n}-ü`);
    cmd('add-mask', {}, `sbmask_${n}_main`);
    mark(`${p}_maskself`, `sbmask_${n}_main`);
    fc('ENV', `SB_${n}_MAIN`, `main-${n}`);
    cmd('notice', { title: `MainT ${n}`, file: 'README.md', line: '2' }, `main note ${n}`);
  } else {
    mark(`${p}_last`, process.env.SB_LAST || 'unset');
    cmd('add-mask', {}, `sbmask_${n}_post`);
    mark(`${p}_maskself`, `sbmask_${n}_post`);
    fc('ENV', `SB_${n}_POST`, `post-${n}`);
    addPath(require('path').join(process.env.RUNNER_TEMP, `sbpost_${n}`));
    fc('OUTPUT', 'post_out', `post-${n}`);
    fc('STATE', 'post_state', `post-${n}`);
    cmd('error', { title: `PostT ${n}` }, `post error annotation ${n}`);
  }
};
