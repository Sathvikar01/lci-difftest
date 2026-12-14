const tag = process.env.INPUT_TAG || 'n';
const w = (s) => process.stdout.write(s + '\n');
w('DIFF::post_' + tag + '_state=' + (process.env.STATE_st || '<unset>'));
w('DIFF::post_' + tag + '_flag=' + (process.env.ACTIONS_ALLOW_UNSECURE_COMMANDS || '<unset>'));
w('::set-env name=WW_POST_' + tag.toUpperCase() + '::' + tag);
w('::warning::ww-node-post-' + tag);
