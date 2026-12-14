var c = require('../lib/core.js');
var fs = require('fs');
var path = require('path');
var t = process.env.YG_CASE || 'rt';
c.mark(t + '.major', process.version.split('.')[0]);
c.mark(t + '.argc', process.argv.length);
c.mark(t + '.argv0', path.basename(process.argv[0]).toLowerCase().replace(/\.exe$/, ''));
c.mark(t + '.argv1', c.rel(process.argv[1]));
c.mark(t + '.argvrest', process.argv.slice(2));
c.mark(t + '.execArgv', process.execArgv);
var cwd = process.cwd(), ws = process.env.GITHUB_WORKSPACE || '';
c.mark(t + '.cwd_is_ws', process.platform === 'win32' ? cwd.toLowerCase() === ws.toLowerCase() : cwd === ws);
['GITHUB_ACTION', 'GITHUB_ACTIONS', 'CI', 'RUNNER_OS', 'GITHUB_ACTION_REPOSITORY', 'GITHUB_ACTION_REF', 'NODE_OPTIONS', 'NODE_ENV',
 'GITHUB_ACTION_PATH', 'GITHUB_STATE', 'GITHUB_OUTPUT', 'GITHUB_ENV', 'GITHUB_PATH', 'GITHUB_STEP_SUMMARY', 'RUNNER_TEMP', 'RUNNER_TOOL_CACHE',
 'ACTIONS_RUNTIME_URL', 'ACTIONS_RUNTIME_TOKEN', 'ACTIONS_CACHE_URL', 'ACTIONS_RESULTS_URL', 'ACTIONS_ID_TOKEN_REQUEST_URL', 'YG_STEP', 'YG_JOB'].forEach(function (k) {
  var v = process.env[k];
  c.mark(t + '.has.' + k, v === undefined ? 'unset' : (v === '' ? 'empty' : 'set'));
});
c.mark(t + '.GITHUB_ACTION', process.env.GITHUB_ACTION);
c.mark(t + '.GITHUB_ACTION_PATH', process.env.GITHUB_ACTION_PATH ? c.rel(process.env.GITHUB_ACTION_PATH) : null);
c.mark(t + '.stdin_tty', !!process.stdin.isTTY);
c.mark(t + '.stdout_tty', !!process.stdout.isTTY);
// compare env keys against the run step before
try {
  var runKeys = JSON.parse(fs.readFileSync(path.join(process.env.RUNNER_TEMP, 'yg-runkeys.json'), 'utf8'));
  var mine = Object.keys(process.env).map(function (k) { return k.toUpperCase(); });
  var rs = {}; runKeys.forEach(function (k) { rs[k] = 1; });
  var ms = {}; mine.forEach(function (k) { ms[k] = 1; });
  var ignore = /^(INPUT_|STATE_|YG_|_$|SHLVL$|PWD$|OLDPWD$|PS1$|PS4$|TERM$|SHELL$|BASH|MSYS|MINGW|ORIGINAL_|EXEPATH$|PKG_CONFIG|CONFIG_SITE|MANPATH|INFOPATH|ACLOCAL_PATH|HOSTTYPE|MACHTYPE|OSTYPE|HOSTNAME|SYSTEMROOT$|COMSPEC$|TMP$|TEMP$|PATHEXT$|LANG$|PROMPT$|DISPLAY$|PLINK_PROTOCOL$|HOME$|COMMONPROGRAMFILES|PROGRAMFILES|SYSTEMDRIVE|WINDIR|LOGONSERVER|USERDOMAIN|USERNAME|USERPROFILE|ALLUSERSPROFILE|APPDATA|LOCALAPPDATA|PUBLIC|PROGRAMDATA|PROGRAMW6432|COMPUTERNAME|NUMBER_OF_PROCESSORS|PROCESSOR_|OS$|DRIVERDATA)/;
  c.mark(t + '.env_only_node', mine.filter(function (k) { return !rs[k] && !ignore.test(k); }).sort());
  c.mark(t + '.env_only_run', runKeys.filter(function (k) { return !ms[k] && !ignore.test(k); }).sort());
} catch (e) { c.mark(t + '.envcmp', 'error ' + e.message); }
