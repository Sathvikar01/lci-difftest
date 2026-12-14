for (const n of Object.keys(process.env).filter((n) => n.startsWith('INPUT_')).sort()) console.log('DIFF::req_' + n + '=' + (process.env[n] || '<empty>'));
