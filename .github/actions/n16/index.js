const t = process.env.RCTAG || 'n16';
console.log('DIFF::' + t + '_major=' + process.versions.node.split('.')[0]);
