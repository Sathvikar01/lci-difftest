const fs = require('fs');
const os = require('os');
const n = process.env.INPUT_NAME || 'X';
const d = 'ghadelimiter_' + require('crypto').randomUUID();
process.stdout.write(`::add-mask::sbc_node_${n}${os.EOL}`);
console.log(`DIFF::c_${n}_s5_self=sbc_node_${n}`);
console.log(`DIFF::c_${n}_s5_sh=sbc_sh_${n}`);
fs.appendFileSync(process.env.GITHUB_OUTPUT, `o5<<${d}${os.EOL}node-${n}${os.EOL}${d}${os.EOL}`);
// a stderr command, then stdout without newline at exit
process.stderr.write(`::warning title=NodeT::node warn ${n}${os.EOL}`);
process.stdout.write(`::notice::node note no newline ${n}`);
