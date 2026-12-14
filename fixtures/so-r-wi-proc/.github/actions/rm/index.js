'use strict';
// Writes to a file-command file, then removes it (or replaces it).
const fs = require('fs');
const os = require('os');
const mode = process.env.INPUT_MODE;
const vars = { out: 'GITHUB_OUTPUT', env: 'GITHUB_ENV', path: 'GITHUB_PATH', state: 'GITHUB_STATE', sum: 'GITHUB_STEP_SUMMARY' };
const [what, how] = mode.split('_');
const p = process.env[vars[what]];
const line = { out: 'rmo=1', env: 'WI_RM=1', path: process.env.RUNNER_TEMP, state: 'rms=1', sum: 'rm summary' }[what];
fs.appendFileSync(p, line + os.EOL);
if (how === 'unlink') fs.unlinkSync(p);
if (how === 'empty') fs.writeFileSync(p, '');
if (how === 'crlfonly') fs.writeFileSync(p, '\r\n\r\n');
console.log('DIFF::rm.' + mode + '.done=1');
