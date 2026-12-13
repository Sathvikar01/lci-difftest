const fs = require('fs');
const os = require('os');
console.log('DIFF::node_mask=[sbmé€\u{1F600}]');
process.stdout.write('::set-output name=o2::né€\u{1F600}' + os.EOL);
fs.appendFileSync(process.env.GITHUB_OUTPUT, 'o1=né€\u{1F600}' + os.EOL);
// a UTF-8 sequence split over two writes
const b = Buffer.from('DIFF::node_split=€\n', 'utf8');
process.stdout.write(b.subarray(0, b.length - 2));
setTimeout(() => process.stdout.write(b.subarray(b.length - 2)), 300);
