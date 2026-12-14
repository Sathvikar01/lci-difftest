'use strict';
const test = require('node:test');
const assert = require('node:assert');
const { title, slug } = require('../src/index');

test('title', () => {
  assert.strictEqual(title('abc'), 'Abc');
});

test('slug', () => {
  assert.strictEqual(slug('A B C'), 'a-b-c');
});
