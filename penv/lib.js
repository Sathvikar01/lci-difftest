'use strict';
const fs = require('fs');
const path = require('path');
module.exports = function (phase) {
  const e = process.env;
  const tag = e.INPUT_TAG || 'x';
  const k = (n, v) => console.log(`DIFF::${tag}_${phase}_${n}=${v === undefined ? '<unset>' : v === '' ? '<empty>' : v}`);
  k('pre_names', Object.keys(e).filter((n) => n.startsWith('PRE_')).sort().join('+') || '<none>');
  k('JE', e.JE);
  k('SE', e.SE);
  const dir = path.join(e.RUNNER_TEMP, 'so-prebin-' + tag);
  k('path_has_dir', String((e.PATH || e.Path || '').split(path.delimiter).some((p) => p.toLowerCase() === dir.toLowerCase())));
  k('state', e.STATE_s);
  if (phase === 'pre') {
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, 'so-pretool-' + tag + '.cmd'), '@echo pretool\r\n');
    fs.writeFileSync(path.join(dir, 'so-pretool-' + tag), '#!/bin/sh\necho pretool\n', { mode: 0o755 });
    fs.appendFileSync(e.GITHUB_ENV, `PRE_${tag.toUpperCase()}=from-pre\nJE=pre-${tag}\nSE=pre-${tag}\n`);
    fs.appendFileSync(e.GITHUB_PATH, dir + '\n');
    fs.appendFileSync(e.GITHUB_STATE, `s=pre-${tag}\n`);
    fs.appendFileSync(e.GITHUB_OUTPUT, `o=pre-${tag}\n`);
    fs.appendFileSync(e.GITHUB_STEP_SUMMARY, `summary from pre ${tag}\n`);
    console.log(`::add-mask::so-premask-${tag}-77`);
    console.log(`::notice title=pre ${tag}::notice from pre ${tag}`);
  }
  if (phase === 'main') {
    fs.appendFileSync(e.GITHUB_STATE, `s=main-${tag}\n`);
  }
};
