// Runtime probe for a local node action. Prints DIFF:: markers only.
const fs = require('fs');
const os = require('os');
const path = require('path');
const tag = process.env.INPUT_TAG || 'x';
const p = (k, v) => console.log(`DIFF::${tag}.${k}=${v}`);
const win = process.platform === 'win32';
const norm = (s) => (win ? s.toLowerCase() : s);

const kind = (fd) => {
  try {
    const s = fs.fstatSync(fd);
    return s.isFIFO() ? 'fifo' : s.isFile() ? 'file' : s.isSocket() ? 'socket' : s.isCharacterDevice() ? 'char' : 'other';
  } catch (e) {
    return 'err:' + e.code;
  }
};
p('stdout.kind', kind(1));
p('stderr.kind', kind(2));
p('stdout.type', process.stdout._type);
p('stderr.type', process.stderr._type);
p('stdout.tty', String(!!process.stdout.isTTY));
p('stderr.tty', String(!!process.stderr.isTTY));
p('stdout.cols', String(process.stdout.columns));

p('node.major', process.versions.node.split('.')[0]);
p('release', process.release.name);
p('exec.base', path.basename(process.execPath).toLowerCase());
const dirs = (process.env.PATH || '').split(path.delimiter).map(norm);
p('execdir_on_path', String(dirs.includes(norm(path.dirname(process.execPath)))));
p('argv.len', process.argv.length);
p('argv0.is_exec', String(norm(process.argv[0]) === norm(process.execPath)));
p('argv1.is_file', String(process.argv[1] === __filename));
p('execArgv.len', process.execArgv.length);
p('main_is_module', String(require.main === module));

const ws = process.env.GITHUB_WORKSPACE || '';
p('cwd_eq_ws', String(process.cwd() === ws));
p('cwd_eq_ws_ci', String(norm(process.cwd()) === norm(ws)));
p('dirname_rel', path.relative(ws, __dirname).split(path.sep).join('/'));
p('tmpdir_is_runner_temp', String(norm(os.tmpdir()) === norm(process.env.RUNNER_TEMP || '')));
if (!win) p('umask', process.umask().toString(8));

for (const k of ['GITHUB_ACTION', 'RUNNER_OS', 'RUNNER_ARCH', 'RUNNER_ENVIRONMENT', 'GITHUB_ACTIONS', 'CI']) {
  p('env.' + k, process.env[k] === undefined ? 'unset' : process.env[k]);
}
for (const k of ['GITHUB_ACTION_PATH', 'RUNNER_DEBUG', 'NODE_OPTIONS', 'RUNNER_TEMP', 'RUNNER_TOOL_CACHE',
  'GITHUB_STATE', 'GITHUB_OUTPUT', 'GITHUB_ENV', 'GITHUB_PATH', 'GITHUB_STEP_SUMMARY', 'GITHUB_EVENT_PATH']) {
  p('has.' + k, process.env[k] === undefined ? 'unset' : process.env[k] === '' ? 'empty' : 'set');
}

// Key spelling in process.env (Windows keeps the case of the env block).
const keys = Object.keys(process.env);
const names = ['PATH', 'PATHEXT', 'COMSPEC', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'USERPROFILE', 'APPDATA',
  'LOCALAPPDATA', 'PROGRAMFILES', 'PROGRAMDATA', 'OS', 'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS', 'HOME',
  'GITHUB_WORKSPACE', 'RUNNER_TEMP', 'CI', 'INPUT_TAG'];
for (const n of names) {
  const hit = keys.filter((k) => k.toUpperCase() === n);
  p('key.' + n, hit.length ? hit.join('|') : 'absent');
}
const seen = new Map();
let dup = 0;
for (const k of keys) {
  const u = k.toUpperCase();
  if (seen.has(u)) dup++;
  seen.set(u, 1);
}
p('key.case_dups', dup);
// A child that gets {...process.env}: does it see PATH?
const r = require('child_process').spawnSync(process.execPath, ['-e', 'process.stdout.write(String(!!process.env.PATH))'],
  { env: { ...process.env }, encoding: 'utf8' });
p('child.path', r.stdout);
