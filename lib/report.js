'use strict';
// Report helper for the so-* difftest probes. Node built-ins only.
const fs = require('fs');
const path = require('path');

function rel(p, dirname) {
  if (p === undefined) return '<unset>';
  if (p === '') return '<empty>';
  const norm = (x) => path.resolve(x).replace(/\\/g, '/').replace(/\/+$/, '').toLowerCase();
  if (norm(p) === norm(dirname)) return 'dirname';
  const ws = process.env.GITHUB_WORKSPACE || '';
  if (ws && norm(p).startsWith(norm(ws) + '/')) return 'ws:' + norm(p).slice(norm(ws).length + 1);
  if (ws && norm(p) === norm(ws)) return 'ws';
  return 'other:' + norm(p).split('/').slice(-2).join('/');
}

function setness(name) {
  const v = process.env[name];
  if (v === undefined) return 'unset';
  return v === '' ? 'empty' : 'set';
}

function appendFile(file, text) {
  fs.appendFileSync(file, text, { encoding: 'utf8' });
}

module.exports = function report(phase, dirname) {
  const tag = process.env.INPUT_TAG || 'notag';
  const k = (n, v) => console.log(`DIFF::${tag}_${phase}_${n}=${v}`);
  const env = process.env;
  k('node_major', process.versions.node.split('.')[0]);
  k('ga', env.GITHUB_ACTION === undefined ? '<unset>' : env.GITHUB_ACTION);
  k('gar', env.GITHUB_ACTION_REPOSITORY === undefined ? '<unset>' : env.GITHUB_ACTION_REPOSITORY || '<empty>');
  k('gaf', env.GITHUB_ACTION_REF === undefined ? '<unset>' : env.GITHUB_ACTION_REF || '<empty>');
  k('gap', rel(env.GITHUB_ACTION_PATH, dirname));
  k('cwd_is_ws', String(process.cwd() === env.GITHUB_WORKSPACE));
  const runnerWs = env.RUNNER_WORKSPACE || '';
  const actionsRoot = runnerWs ? path.join(path.dirname(runnerWs), '_actions') : '';
  k('dir_in_ws', String(path.resolve(dirname).toLowerCase().startsWith(path.resolve(env.GITHUB_WORKSPACE || '.').toLowerCase() + path.sep)));
  k('dir_under_work_actions', String(actionsRoot !== '' && path.resolve(dirname).toLowerCase().startsWith(actionsRoot.toLowerCase() + path.sep)));
  k('dirtail', path.resolve(dirname).replace(/\\/g, '/').split('/').slice(-4).join('/'));
  for (const n of ['ACTIONS_RUNTIME_TOKEN', 'ACTIONS_RUNTIME_URL', 'ACTIONS_RESULTS_URL', 'ACTIONS_CACHE_URL',
    'ACTIONS_CACHE_SERVICE_V2', 'ACTIONS_ID_TOKEN_REQUEST_URL', 'ACTIONS_ID_TOKEN_REQUEST_TOKEN', 'GITHUB_TOKEN',
    'ACTIONS_ORCHESTRATION_ID', 'ACTIONS_CACHE_MODE', 'NPM_CONFIG_PREFIX', 'npm_config_prefix', 'NODE_OPTIONS']) {
    k('env_' + n, setness(n));
  }
  const inputs = Object.keys(env).filter((n) => n.toUpperCase().startsWith('INPUT_')).sort();
  k('input_names', inputs.join('+') || '<none>');
  if ('INPUT_TOKEN' in env) k('in_token', env.INPUT_TOKEN ? 'nonempty' : 'empty');
  if ('INPUT_TMP' in env) k('in_tmp_eq_runner_temp', String(env.INPUT_TMP === env.RUNNER_TEMP));
  if ('INPUT_AP' in env) k('in_ap', rel(env.INPUT_AP, dirname));
  if ('INPUT_AR' in env) k('in_ar', env.INPUT_AR || '<empty>');
  if ('INPUT_AREF' in env) k('in_aref', env.INPUT_AREF || '<empty>');
  if ('INPUT_ACT' in env) k('in_act', env.INPUT_ACT || '<empty>');
  const states = Object.keys(env).filter((n) => n.startsWith('STATE_')).sort();
  k('state_names', states.join('+') || '<none>');
  if (env.STATE_phase !== undefined) k('state_phase', env.STATE_phase);

  if (phase === 'main') {
    const d = 'so_EOF_7f3a';
    appendFile(env.GITHUB_STATE, `phase<<${d}\nmain-${tag}\n${d}\n`);
    appendFile(env.GITHUB_OUTPUT, `o<<${d}\nout-${tag}\n${d}\n`);
  }
  if (phase === 'post' || phase === 'pre') {
    const f = path.join(env.RUNNER_TEMP, 'so-order.txt');
    appendFile(f, `${phase}-${tag};`);
    k('order', fs.readFileSync(f, 'utf8'));
  }
};
