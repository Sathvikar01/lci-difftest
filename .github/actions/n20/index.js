const t = process.env.RCTAG || 'n20';
console.log('DIFF::' + t + '_major=' + process.versions.node.split('.')[0]);
