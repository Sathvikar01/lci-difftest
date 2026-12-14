var c = require('../lib/core.js');
var t = process.env.STATE_tag || 'none';
var ks = c.keys('STATE_');
c.mark(t + '.post.keys', ks.join(','));
ks.forEach(function (k) { c.mark(t + '.post.' + c.safe(k), process.env[k]); });
c.mark(t + '.post.envfrommain', process.env.YG_FROM_MAIN);
