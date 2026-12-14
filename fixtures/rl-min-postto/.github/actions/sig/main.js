const { log, sleep } = require('./lib.js');

const tag = process.env.INPUT_TAG;
log(tag, 'main');
if (process.env.INPUT_MODE === 'sleep') {
  sleep(tag);
} else {
  console.log('DIFF::' + tag + '_main=ran');
}
