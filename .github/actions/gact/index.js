'use strict';
const fs = require('fs');
const os = require('os');
const mode = process.env.INPUT_MODE;
function mark(k, v) { console.log('DIFF::gact.' + mode + '.' + k + '=' + JSON.stringify(v === undefined ? 'unset' : v)); }
mark('GITHUB_ACTION', process.env.GITHUB_ACTION);
mark('inputs', Object.keys(process.env).filter((k) => k.startsWith('INPUT_')).sort());
mark('INPUT_MODE', process.env.INPUT_MODE);
mark('WI_COMP_ENV', process.env.WI_COMP_ENV);
mark('WI_STEP_ENV', process.env.WI_STEP_ENV);
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'g=out-' + mode + os.EOL);
