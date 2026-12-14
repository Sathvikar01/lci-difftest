const fs = require("fs");
const name = process.env.INPUT_NAME;
const phase = process.env.STATE_PHASE ? "post" : "main";
console.log(`DIFF::life.${name}.${phase}=ran`);
if (phase === "main") fs.appendFileSync(process.env.GITHUB_STATE, `PHASE=main-${name}\n`);
else console.log(`DIFF::life.${name}.state=${process.env.STATE_PHASE}`);
