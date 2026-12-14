const t = process.env.RCTAG || 'n24';
console.log('DIFF::' + t + '_major=' + process.versions.node.split('.')[0]);
