var c = require('../lib/core.js');
var id = process.env.GITHUB_ACTION;
var tag = process.env.YG_CASE || id;
c.mark(tag + '.main', true);
c.mark(tag + '.main.ownstate', c.keys('STATE_'));
c.saveState('tag', tag);
c.saveState('input', process.env.INPUT_TAG || '');
if (process.env.INPUT_FAIL === 'main') { process.exitCode = 1; }
