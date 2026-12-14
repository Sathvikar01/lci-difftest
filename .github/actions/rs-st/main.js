const fs = require('fs');
const mode = process.env.INPUT_MODE || 'a';
const texts = {
  // CRLF heredoc, empty heredoc, value ending in an empty line, names with blanks, case pair
  a: 's1<<EOF\r\nv\r\nEOF\r\n' +
     's2<<EOF\nEOF\n' +
     's3<<EOF\na\n\nEOF\n' +
     's 4=x\n' +
     's5 <<EOF\nq\nEOF\n' +
     'S6=1\ns6=2\n' +
     's7=a=b\n' +
     's8<<EOF\nEOFx\nxEOF\nEOF\n',
  // UTF-8 BOM at the start
  b: '﻿s0=bom\ns9=after\n',
  // unclosed heredoc
  c: 'c1=before\nc2<<EOF\nnever closed\n',
  // CRLF heredoc whose end line has a trailing blank
  d: 'd1<<EOF\r\nv\r\nEOF \r\nd2=after\n',
};
fs.appendFileSync(process.env.GITHUB_STATE, texts[mode], 'utf8');
console.log(`DIFF::main_${mode}=1`);
