const fs = require('fs');
const id = process.env.INPUT_ID;
fs.appendFileSync(process.env.GITHUB_STATE, `k=${id}\n`);
console.log(`DIFF::nslow_${id}_main=1`);
process.on('SIGINT', () => { console.log(`DIFF::nslow_${id}_sigint=1`); process.exit(5); });
setTimeout(() => console.log(`DIFF::nslow_${id}_main_end=1`), 100000);
