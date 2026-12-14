'use strict';
const path = require('path');
module.exports = function (using) {
  const tag = process.env.WI_TAG || 'none';
  const major = process.versions.node.split('.')[0];
  console.log('DIFF::' + tag + '.' + using + '.major=' + major);
  const dir = path.dirname(process.execPath).toLowerCase();
  const inPath = (process.env.PATH || '').split(path.delimiter).some((p) => p.toLowerCase() === dir);
  console.log('DIFF::' + tag + '.' + using + '.execdir_in_path=' + inPath);
};
