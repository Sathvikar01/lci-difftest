var c = require('../lib/core.js');
var m = process.env.INPUT_MODE;
var t = 'ex.' + m;
c.mark(t + '.start', true);
switch (m) {
  case 'exitcode3': process.exitCode = 3; break;
  case 'exitcode256': process.exitCode = 256; break;
  case 'exitneg': process.exit(-1); break;
  case 'throw': throw new Error('boom');
  case 'exit2': process.exit(2); break;
  case 'exit0': process.exit(0); break;
  case 'reject': Promise.reject(new Error('rej')); break;
  case 'errcmd0': process.stdout.write('::error::an error but exit 0\n'); break;
  case 'errcmd0stderr': process.stderr.write('::error::stderr error exit 0\n'); break;
  case 'setfailed': process.stdout.write('::error::failed\n'); process.exitCode = 1; break;
  case 'stderr': process.stderr.write('only stderr\n'); break;
  case 'setenv': process.stdout.write('::set-env name=YG_SE_' + (process.env.YG_TAG || 'x') + '::v\n'); break;
  case 'addpath': process.stdout.write('::add-path::' + (process.platform === 'win32' ? 'C:\\yg-addpath' : '/yg-addpath') + '\n'); break;
  case 'setoutput': process.stdout.write('::set-output name=so::sov\n'); break;
  case 'setoutput-nonl': process.stdout.write('::set-output name=nn::nnv'); break;
  case 'notice-nonl-exit': process.stdout.write('::set-output name=ne::nev'); process.exit(0); break;
  case 'output-after-exitcode': process.exitCode = 4; c.setOutput('late', 'lv'); break;
  case 'output-then-throw': c.setOutput('thrown', 'tv'); c.exportVar('YG_THROWN', 'tv'); throw new Error('after output');
  case 'badcmd': process.stdout.write('::set-output::noname\n'); break;
  case 'savestate-noname': process.stdout.write('::save-state::noname\n'); break;
  case 'timer': setTimeout(function () { c.mark(t + '.timer', true); process.exitCode = 5; }, 300); break;
  case 'beforeexit': process.on('exit', function (code) { c.mark(t + '.exitcode_seen', code); }); process.exitCode = 6; break;
}
