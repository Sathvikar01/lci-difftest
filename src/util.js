'use strict';

// planted bug: spaces are not replaced globally
function slug(s) {
  return s.toLowerCase().replace(' ', '-');
}

module.exports = { slug };
