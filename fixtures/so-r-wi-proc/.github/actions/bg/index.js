'use strict';
// Leaves a background child that counts in a file for 12 s.
const cp = require('child_process');
const path = require('path');
const mode = process.env.INPUT_MODE;
const f = path.join(process.env.RUNNER_TEMP, 'wi-bg-' + mode + '.txt');
const script = "const fs=require('fs');let n=0;const t=setInterval(()=>{n++;fs.writeFileSync(process.argv[1],String(n));if(n>=24)clearInterval(t)},500);";
const c = cp.spawn(process.execPath, ['-e', script, f], {
  stdio: 'ignore',
  detached: mode === 'detached',
});
c.unref();
console.log('DIFF::bg.' + mode + '.spawned=1');
