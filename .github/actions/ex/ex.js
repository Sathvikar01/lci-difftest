// Exit paths of a CommonJS node action. INPUT_MODE picks one.
const mode = process.env.INPUT_MODE;
const p = (k, v) => console.log(`DIFF::ex.${mode}.${k}=${v}`);
p('start', 'yes');
switch (mode) {
  case 'exitcode2':
    process.exitCode = 2;
    break;
  case 'exit2':
    process.exit(2);
    break;
  case 'reject':
    Promise.reject(new Error('boom'));
    break;
  case 'throw':
    throw new Error('boom');
  case 'timer-throw':
    setTimeout(() => { throw new Error('late'); }, 50);
    break;
  case 'nonl-exit':
    process.stdout.write('DIFF::ex.nonl-exit.tail=yes');
    process.exit(0);
    break;
  case 'big-exit': {
    const line = 'x'.repeat(63) + '\n';
    process.stdout.write(line.repeat(16384)); // 1 MiB
    process.stdout.write('DIFF::ex.big-exit.tail=yes\n');
    process.exit(0);
    break;
  }
  case 'big-stderr-exit': {
    const line = 'e'.repeat(63) + '\n';
    process.stderr.write(line.repeat(16384));
    process.stdout.write('DIFF::ex.big-stderr-exit.tail=yes\n');
    process.exit(0);
    break;
  }
  case 'exitcode-then-reject':
    process.exitCode = 3;
    Promise.reject(new Error('boom'));
    break;
  case 'exit-in-exit':
    process.on('exit', (c) => { console.log(`DIFF::ex.exit-in-exit.code=${c}`); process.exitCode = 4; });
    break;
  default:
    p('unknown', mode);
}
