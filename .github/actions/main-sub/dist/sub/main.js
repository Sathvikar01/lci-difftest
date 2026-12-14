var c = require('../../../lib/core.js');
var tag = (process.env.YG_CASE || 'x');
c.mark(tag + '.ran', true);
c.mark(tag + '.argv1', c.rel(process.argv[1]));
c.mark(tag + '.file', c.rel(__filename));
