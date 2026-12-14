const fs = require('fs');
const id = process.env.INPUT_ID;
console.log(`DIFF::np_main_${id}=${process.env.INPUT_STATUS}`);
fs.appendFileSync(process.env.GITHUB_STATE, `k=${id}\n`);
