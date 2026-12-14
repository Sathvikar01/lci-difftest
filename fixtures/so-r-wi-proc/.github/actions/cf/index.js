'use strict';
const fs = require('fs');
const os = require('os');
// p: command first, file later. q: file first, command later.
console.log('::set-output name=p::from-cmd');
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'p=from-file' + os.EOL);
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'q=from-file' + os.EOL);
console.log('::set-output name=q::from-cmd');
console.log('::save-state name=s::from-cmd');
fs.appendFileSync(process.env.GITHUB_STATE, 's=from-file' + os.EOL);
fs.appendFileSync(process.env.GITHUB_STATE, 't=from-file' + os.EOL);
console.log('::save-state name=t::from-cmd');
