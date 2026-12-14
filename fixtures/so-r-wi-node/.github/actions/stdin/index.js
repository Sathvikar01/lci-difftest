'use strict';
const fs = require('fs');
function mark(k, v) { console.log('DIFF::stdin.' + k + '=' + JSON.stringify(v)); }
let kind = 'unknown';
try {
  const st = fs.fstatSync(0);
  kind = st.isFIFO() ? 'fifo' : st.isCharacterDevice() ? 'chardev' : st.isFile() ? 'file' : st.isSocket() ? 'socket' : 'other';
  mark('size', st.size);
} catch (e) {
  kind = 'err:' + e.code;
}
mark('kind', kind);
let n = 0;
let done = false;
function finish(r) {
  if (done) return;
  done = true;
  mark('read', r);
  mark('bytes', n);
  process.exit(0);
}
const t = setTimeout(() => finish('timeout'), 4000);
try {
  process.stdin.on('data', (d) => { n += d.length; });
  process.stdin.on('end', () => { clearTimeout(t); finish('eof'); });
  process.stdin.on('error', (e) => { clearTimeout(t); finish('error:' + e.code); });
  process.stdin.resume();
} catch (e) {
  clearTimeout(t);
  finish('throw:' + e.code);
}
