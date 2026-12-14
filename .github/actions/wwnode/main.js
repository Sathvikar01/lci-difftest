const tag = process.env.INPUT_TAG || 'n';
const w = (s) => process.stdout.write(s + '\n');
w('::set-output name=o::' + tag);
w('::save-state name=st::' + tag + '-state');
w('::set-env name=WW_NODE_' + tag.toUpperCase() + '::' + tag);
w('::add-path::/wwp-' + tag);
w('::warning::ww-node-main-' + tag);
