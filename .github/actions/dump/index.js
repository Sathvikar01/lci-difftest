var c = require('../lib/core.js');
var o = JSON.parse(process.env.INPUT_J);
var ks = Object.keys(o).sort();
c.mark('o.keys', ks.join('|'));
ks.forEach(function (k) { c.mark('o.' + c.safe(k), o[k]); });
