const t = process.env.RCTAG || 'n12';
console.log('DIFF::' + t + '_major=' + process.versions.node.split('.')[0]);
