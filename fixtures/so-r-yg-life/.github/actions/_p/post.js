var c = require('../lib/core.js');
var tag = process.env.STATE_tag || ('nostate-' + process.env.GITHUB_ACTION);
c.mark(tag + '.post', true);
c.mark(tag + '.post.input', process.env.INPUT_TAG);
c.mark(tag + '.post.stateinput', process.env.STATE_input);
c.mark(tag + '.post.action', process.env.GITHUB_ACTION);
if (process.env.INPUT_FAIL === 'post') { process.exitCode = 1; }
