const t = process.env.INPUT_TAG;
for (let i = 1; i <= 8; i++) {
  process.stdout.write(`::warning title=post ${t}::post warning ${t} ${i}\n`);
  process.stdout.write(`::notice::post notice ${t} ${i}\n`);
}
console.log(`DIFF::post_${t}=ran`);
