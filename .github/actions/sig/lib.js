// rl difftest: shared code of main.js and post.js
const fs = require('fs');
const path = require('path');

const f = path.join(process.env.RUNNER_TEMP, 'rl_sigs');

function log(tag, s) {
  fs.appendFileSync(f, tag + ':' + s + ',');
}

function events(tag) {
  let raw = '';
  try { raw = fs.readFileSync(f, 'utf8'); } catch (e) { /* none */ }
  return raw.split(',').filter((e) => e.startsWith(tag + ':')).map((e) => e.slice(tag.length + 1))
    .filter((v) => !/^(t0|first)=/.test(v) && !/^p\d+$/.test(v)).join('|');
}

// sleep records every signal for 100 s and never exits on a signal.
function sleep(tag) {
  let first = 0;
  log(tag, 't0=' + (Date.now() / 1000).toFixed(3));
  log(tag, 'start');
  for (const s of ['SIGINT', 'SIGTERM', 'SIGBREAK', 'SIGHUP']) {
    try {
      process.on(s, () => {
        const now = Date.now();
        if (!first) { first = now; log(tag, 'first=' + (now / 1000).toFixed(3)); }
        log(tag, s.slice(3).toLowerCase() + '@' + String(Math.round((now - first) / 2500) * 2.5));
        console.log('DIFF::' + tag + '_got_' + s.slice(3).toLowerCase() + '=1');
      });
    } catch (e) { /* signal not on this OS */ }
  }
  setTimeout(() => { log(tag, 'end'); process.exit(0); }, 100000);
}

module.exports = { log, events, sleep };
