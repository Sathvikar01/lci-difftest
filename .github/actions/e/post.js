var t = process.env.STATE_tag || ('nostate-' + process.env.YG_CASE);
function mark(k, v) { console.log('DIFF::' + t + '.post.' + k + '=' + JSON.stringify(v === undefined ? null : v)); }
mark('INPUT_PLAIN', process.env.INPUT_PLAIN);
mark('STATE_PRE', process.env.STATE_PRE);
mark('STATE_tag', process.env.STATE_tag);
mark('GITHUB_ACTION', process.env.GITHUB_ACTION);
