// Shared body of the wn-st action. phase: pre, main or post.
const fs = require('fs');

// File content per case, written as UTF-8 bytes.
const CASES = {
  ok: 'a=1\nh<<EOF\nl1\nl2\nEOF\n',
  read: '',
  emptyname: 'before=1\n=x\nafter=2\n',
  eqonly: 'before=1\n=\nafter=2\n',
  noeq: 'before=1\ngarbage\nafter=2\n',
  unclosed: 'before=1\nh<<EOF\nv\n',
  emptydelim: 'before=1\nh<<\nv\n\nafter=2\n',
  emptynamehd: 'before=1\n<<EOF\nv\nEOF\nafter=2\n',
  crlf: 'a=1\r\nh<<EOF\r\nv\r\nEOF\r\nb=2\r\n',
  bom: '﻿a=1\nb=2\n',
  nonl: 'a=1\nb=2',
  hdnonl: 'h<<EOF\nv\nEOF',
  big: 'big=' + 'x'.repeat(100000) + '\nafter=2\n',
  spacey: ' sp = v \n',
  lonecr: 'a=1\rb=2\n',
  hdeqname: 'a=b<<EOF\nh<<c=d\nv\nc=d\n',
  nul: 'a=x\0y\nafter=2\n',
};
const PFX = 'WN_';

function show(v) {
  if (v === undefined) return 'unset';
  if (v.length > 200) return 'len' + v.length;
  return JSON.stringify(v);
}

module.exports = function (phase) {
  const e = process.env;
  const tag = e.INPUT_TAG || e.INPUT_CASE || 'none';
  const where = e.INPUT_WHERE || 'main';
  const file = e.INPUT_FILE || 'state';
  const out = (k, v) => console.log(`DIFF::${tag}_${phase}_${k}=${v}`);
  out('ran', 'yes');
  // STATE_* seen by this phase (sorted, values shortened).
  const st = Object.keys(e).filter((k) => k.startsWith('STATE_')).sort();
  out('state', st.map((k) => JSON.stringify(k) + ':' + show(e[k])).join('|') || 'none');
  // WN_* env names written by an env case.
  const en = Object.keys(e).filter((k) => k.startsWith(PFX)).sort();
  out('env', en.map((k) => JSON.stringify(k) + ':' + show(e[k])).join('|') || 'none');
  if (where !== phase || e.INPUT_CASE === 'read') return;
  let text = CASES[e.INPUT_CASE];
  if (file === 'env') {
    // Prefix every name so the readers can find them.
    text = text.replace(/(^|\n)(?=[a-z])/g, (m, p1) => p1 + PFX);
  }
  const target = { state: e.GITHUB_STATE, env: e.GITHUB_ENV, output: e.GITHUB_OUTPUT }[file];
  fs.appendFileSync(target, Buffer.from(text, 'utf8'));
  out('wrote', file);
};
