var c = require('../lib/core.js');
var tag = process.env.YG_CASE || 'x';
var ks = c.keys('INPUT_');
c.mark(tag + '.keys', ks.map(function (k) { return k; }).join(','));
ks.forEach(function (k) { c.mark(tag + '.' + c.safe(k), process.env[k]); });
