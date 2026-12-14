var c = require('../lib/core.js');
var path = require('path');
var t = process.env.STATE_tag;
c.mark(t + '.post.later_input', process.env.INPUT_LATER);
c.mark(t + '.post.later_env', process.env.YG_LATER);
c.mark(t + '.post.stepenv', process.env.YG_STEPENV);
c.mark(t + '.post.jobenv', process.env.YG_JOBENV);
c.mark(t + '.post.path_has_later', (process.env.PATH || process.env.Path || '').split(path.delimiter).some(function (p) { return p.indexOf('yg-later-bin') >= 0; }));
