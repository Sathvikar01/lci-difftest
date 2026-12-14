'use strict';
const { slug } = require('./util');

function title(s) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

module.exports = { title, slug };
