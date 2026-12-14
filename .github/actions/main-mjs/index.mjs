import c from '../lib/core.js';
import { fileURLToPath } from 'url';
var tag = process.env.YG_CASE;
c.mark(tag + '.ran', true);
c.mark(tag + '.argv1', c.rel(process.argv[1]));
c.mark(tag + '.file', c.rel(fileURLToPath(import.meta.url)));
