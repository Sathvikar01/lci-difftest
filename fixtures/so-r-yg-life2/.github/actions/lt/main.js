var c = require('../lib/core.js');
var t = process.env.INPUT_TAG;
c.mark(t + '.main.later', process.env.INPUT_LATER);
c.mark(t + '.main.stepenv', process.env.YG_STEPENV);
c.saveState('tag', t);
