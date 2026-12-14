import { createRequire } from 'module';
const require = createRequire(import.meta.url);
const c = require('../lib/core.js');
c.mark(process.env.YG_CASE + '.ran', true);
