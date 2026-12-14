const { log, events, sleep } = require('./lib.js');

const tag = process.env.INPUT_TAG;
console.log('DIFF::' + tag + '_post_st=' + process.env.INPUT_ST);
// what every tag recorded so far (posts of other actions that ran before)
for (const t of (process.env.INPUT_TAG === '' ? [] : ['jm', 'pb', 'cj', 'fpb', 'ct', 'ff'])) {
  const ev = events(t);
  if (ev) console.log('DIFF::' + tag + '_sees_' + t + '=' + ev);
}
log(tag, 'post');
if (process.env.INPUT_POSTMODE === 'sleep') {
  sleep(tag);
}
