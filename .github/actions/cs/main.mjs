// Talks to the actions cache service v2 (twirp) the way @actions/cache does, with Node built-ins only.
// Prints only flags, status codes and JSON key sets (no URLs, no tokens).
const e = process.env;
const out = (k, v) => console.log(`DIFF::cs_${k}=${v}`);
out('has_results_url', String(!!e.ACTIONS_RESULTS_URL));
out('svc_v2', e.ACTIONS_CACHE_SERVICE_V2 === undefined ? '<unset>' : e.ACTIONS_CACHE_SERVICE_V2.toLowerCase());
if (!e.ACTIONS_RESULTS_URL || !e.ACTIONS_RUNTIME_TOKEN) process.exit(0);

const base = new URL('twirp/github.actions.results.api.v1.CacheService/', e.ACTIONS_RESULTS_URL.endsWith('/') ? e.ACTIONS_RESULTS_URL : e.ACTIONS_RESULTS_URL + '/');
const uniq = `so-cs-${e.GITHUB_RUN_ID}-${e.GITHUB_RUN_ATTEMPT}-${e.RUNNER_OS}-${Date.now()}`;
const V = 'a'.repeat(64);
const V2 = 'b'.repeat(64);

async function call(method, body) {
  const r = await fetch(new URL(method, base), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${e.ACTIONS_RUNTIME_TOKEN}` },
    body: JSON.stringify(body),
  });
  const text = await r.text();
  let j = null;
  try { j = JSON.parse(text); } catch { /* not json */ }
  return { status: r.status, j };
}
const keys = (j) => (j && typeof j === 'object' ? Object.keys(j).sort().join('+') || '<none>' : '<notjson>');
const show = (name, r, fields = []) => {
  out(`${name}_status`, r.status);
  out(`${name}_keys`, keys(r.j));
  for (const f of fields) out(`${name}_${f}`, r.j && f in r.j ? String(r.j[f]).replaceAll(uniq, 'U') : '<absent>');
};

async function put(url, data) {
  const r = await fetch(url, { method: 'PUT', headers: { 'x-ms-blob-type': 'BlockBlob', 'Content-Type': 'application/octet-stream' }, body: data });
  await r.arrayBuffer();
  return r.status;
}

try {
  show('miss', await call('GetCacheEntryDownloadURL', { key: `${uniq}-k1`, restore_keys: [], version: V }), ['ok', 'matched_key']);
  const c = await call('CreateCacheEntry', { key: `${uniq}-k1`, version: V });
  show('create', c, ['ok']);
  const data = Buffer.from('hello cache\n');
  if (c.j && c.j.signed_upload_url) {
    const st = await put(c.j.signed_upload_url, data);
    out('put_status_2xx', String(st >= 200 && st < 300));
  }
  show('finalize', await call('FinalizeCacheEntryUpload', { key: `${uniq}-k1`, version: V, size_bytes: String(data.length) }), ['ok']);
  const hit = await call('GetCacheEntryDownloadURL', { key: `${uniq}-k1`, restore_keys: [], version: V });
  show('hit', hit, ['ok', 'matched_key']);
  if (hit.j && hit.j.signed_download_url) {
    const r = await fetch(hit.j.signed_download_url);
    const body = Buffer.from(await r.arrayBuffer());
    out('download_eq', String(body.equals(data)));
  }
  show('othervers', await call('GetCacheEntryDownloadURL', { key: `${uniq}-k1`, restore_keys: [], version: V2 }), ['ok', 'matched_key']);
  show('prefix', await call('GetCacheEntryDownloadURL', { key: `${uniq}-zz`, restore_keys: [`${uniq}-k`], version: V }), ['ok', 'matched_key']);
  show('exactonly', await call('GetCacheEntryDownloadURL', { key: `${uniq}-k`, restore_keys: [], version: V }), ['ok', 'matched_key']);
  show('upper', await call('GetCacheEntryDownloadURL', { key: `${uniq}-K1`.toUpperCase(), restore_keys: [], version: V }), ['ok', 'matched_key']);
  show('recreate', await call('CreateCacheEntry', { key: `${uniq}-k1`, version: V }), ['ok']);
  show('badfinal', await call('FinalizeCacheEntryUpload', { key: `${uniq}-never`, version: V, size_bytes: '5' }), ['ok']);
  show('emptykey', await call('GetCacheEntryDownloadURL', { key: '', restore_keys: [], version: V }), ['ok']);
  show('nover', await call('GetCacheEntryDownloadURL', { key: `${uniq}-k1`, restore_keys: [] }), ['ok']);
  show('longkey', await call('GetCacheEntryDownloadURL', { key: `${uniq}-` + 'x'.repeat(600), restore_keys: [], version: V }), ['ok']);
  show('comma', await call('CreateCacheEntry', { key: `${uniq}-a,b`, version: V }), ['ok']);
  show('nomethod', await call('NoSuchMethod', {}), []);
  // The v1 cache API routes.
  out('v1_url_set', String(!!e.ACTIONS_CACHE_URL));
} catch (err) {
  out('error', String(err && err.name));
}
