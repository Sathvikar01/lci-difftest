'use strict';
var fs = require('fs');
var os = require('os');
var path = require('path');
var n = 0;
function mark(k, v) { process.stdout.write('DIFF::' + k + '=' + JSON.stringify(v === undefined ? null : v) + '\n'); }
function delim() { n++; return 'ghadelimiter_' + process.pid + '_' + n; }
function fileCmd(env, name, value) {
  var p = process.env[env];
  if (!p) { mark('nofile.' + env, true); return; }
  var d = delim();
  fs.appendFileSync(p, name + '<<' + d + os.EOL + value + os.EOL + d + os.EOL);
}
function raw(env, text) { fs.appendFileSync(process.env[env], text); }
function safe(s) { return s.replace(/[^A-Za-z0-9_.\-]/g, function (c) { return '_x' + Buffer.from(c, 'utf8').toString('hex'); }); }
function keys(prefix) { return Object.keys(process.env).filter(function (k) { return k.toUpperCase().indexOf(prefix) === 0; }).sort(); }
function rel(p) {
  var w = process.env.GITHUB_WORKSPACE || '';
  var r = path.relative(w, p).split(path.sep).join('/');
  return r;
}
module.exports = { mark: mark, fileCmd: fileCmd, raw: raw, safe: safe, keys: keys, rel: rel,
  setOutput: function (k, v) { fileCmd('GITHUB_OUTPUT', k, v); },
  saveState: function (k, v) { fileCmd('GITHUB_STATE', k, v); },
  exportVar: function (k, v) { fileCmd('GITHUB_ENV', k, v); } };
