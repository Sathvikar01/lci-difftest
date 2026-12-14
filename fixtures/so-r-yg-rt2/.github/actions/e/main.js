var fs = require('fs');
var os = require('os');
var t = process.env.YG_CASE;
function mark(k, v) { console.log('DIFF::' + t + '.' + k + '=' + JSON.stringify(v === undefined ? null : v)); }
function kind(p) { return p === undefined ? 'unset' : (/yg-fake/.test(p) ? 'fake' : 'runner'); }
mark('INPUT_PLAIN', process.env.INPUT_PLAIN);
mark('INPUT_OTHER', process.env.INPUT_OTHER);
mark('INPUT_EXTRA', process.env.INPUT_EXTRA);
mark('STATE_PRE', process.env.STATE_PRE);
mark('GITHUB_ACTION', process.env.GITHUB_ACTION);
mark('GITHUB_ACTION_PATH', process.env.GITHUB_ACTION_PATH === undefined ? 'unset' : (/yg-fake/.test(process.env.GITHUB_ACTION_PATH) ? 'fake' : 'runner'));
mark('GITHUB_STATE', kind(process.env.GITHUB_STATE));
mark('GITHUB_OUTPUT', kind(process.env.GITHUB_OUTPUT));
mark('GITHUB_WORKSPACE', kind(process.env.GITHUB_WORKSPACE));
mark('RUNNER_TEMP', kind(process.env.RUNNER_TEMP));
mark('CI', process.env.CI);
mark('GITHUB_ACTIONS', process.env.GITHUB_ACTIONS);
mark('NODE_OPTIONS', process.env.NODE_OPTIONS);
mark('cwd_is_ws', process.cwd().toLowerCase() === String(process.env.GITHUB_WORKSPACE).toLowerCase());
if (process.env.GITHUB_STATE && !/yg-fake/.test(process.env.GITHUB_STATE)) {
  fs.appendFileSync(process.env.GITHUB_STATE, 'tag=' + t + os.EOL);
}
