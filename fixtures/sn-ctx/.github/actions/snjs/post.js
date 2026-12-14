const cp = require('child_process'); const path = require('path');
const py = process.platform === 'win32' ? 'python' : 'python3';
function rep(label) {
  const r = cp.spawnSync(py, [path.join(__dirname, '..', '..', '..', 'rep.py'), label], {stdio: 'inherit'});
  if (r.error) console.log('DIFF::' + label + '.spawn=' + r.error.code);
}
rep('jspost');
