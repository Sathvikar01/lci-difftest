const tag: string = process.env.INPUT_TAG ?? 'x';
console.log('DIFF::ran=' + tag + '_' + process.versions.node.split('.')[0] + '_ts');
