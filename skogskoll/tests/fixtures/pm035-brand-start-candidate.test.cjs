// Manual offline comparison pinned to the reviewed A/B exemplars; not a production or browser test.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {createHash} = require('node:crypto');
const {join} = require('node:path');
const dir = join(__dirname, '../browser/customer-journey');
const read = name => readFileSync(join(dir, name), 'utf8');
const digest = value => createHash('sha256').update(value).digest('hex');
const original = read('pm035-status-app-candidate.html');
const candidate = read('pm035-brand-start-candidate.html');
const css = read('pm035-brand-start-candidate.css');
const a = readFileSync(join(__dirname, 'pm035-integrated-layout.html'), 'utf8');
const overlayHash = '3030a6931a18a26a3f509e24b042dfd75fc34230d1238fa6d663c0ea92411a65';
const intro = '<div class="pm035-start-intro"><h2>Skogen i förändring</h2><p>Följ förändringar i skogen och upptäck vad som händer nära dina områden.</p></div>';
const changes = [
  ['<title>Skogssikt – syntetiskt statusprov (app)</title>', '<title>Skogssikt – syntetiskt Start- och varumärkesprov (app)</title>'],
  ['<link rel="stylesheet" href="./pm035-shell-candidate.css">', '<link rel="stylesheet" href="./pm035-shell-candidate.css">\n<link rel="stylesheet" href="./pm035-brand-start-candidate.css">'],
  ['<body>', '<body class="pm035-brand-start">'],
  ['<section id="results" hidden>', '<section id="results" hidden>' + intro]
];
function expected(source) {
  for (const [before, after] of changes) {
    assert.equal(source.split(before).length, 2, 'unique anchor: ' + before);
    source = source.replace(before, after);
  }
  return source;
}
function validate(html, styles) {
  assert.equal(html, expected(original));
  assert.equal(digest(styles), overlayHash);
}
test('exact reviewed baseline, unchanged shared logic and layout reference', () => {
  for (const [name, hash] of Object.entries({
    'pm035-status-app-candidate.html': '0b106c3e3568259fc6ca3cfb9af4b2486ce6afd43ead7de005f41f77cf6442eb',
    'pm035-status-web-candidate.html': '95836b3f1fbb7af48d9c2c11f75e02e579f9cb3094813866472f64f1136ab096',
    'pm035-status-ui.mjs': '58492f12f8ef13d6c974c63c9b5cbfb955feb0460fe75cc608672b0d85934821',
    'pm035-status-model.mjs': 'ed96fbe2cf18a1f549c83d3acc3bb8edc2acd7731a39565b51fd8305256bafeb',
    'pm035-status-workspace.mjs': '1479c6ad84280f480825588855987a29e58a7d49e5a4f5a34b888da44d4f0ad9',
    'pm035-shell-candidate.css': 'bf6ee2d5db3298b3e9c1a679fb6d2e23495bc269709141faa3953bceb432f956'
  })) assert.equal(digest(read(name)),hash,name);
  assert.equal(digest(a),'dbe1926df0abc7f3a06fe119dee114b6d1dc1c8093e9b58422449b897c9fce6c');
  assert.ok(a.includes('<h1 class="hero-heading">Skogen i förändring</h1>'));
  assert.ok(a.includes('<p class="intro">Följ förändringar i skogen och upptäck vad som händer nära dina områden.</p>'));
});
test('exact four additions/replacements; IDs, script, CSP and remaining markup untouched', () => {
  validate(candidate,css);
  assert.deepEqual([...candidate.matchAll(/\bid="([^"]+)"/g)].map(x=>x[1]), [...original.matchAll(/\bid="([^"]+)"/g)].map(x=>x[1]));
  assert.ok(candidate.includes('Statusprov · Syntetisk testmiljö · inga riktiga konton, foton eller kartdata'));
  assert.ok(candidate.indexOf(intro) < candidate.indexOf('Naturfoto reserverat'));
});
test('overlay defaults to hidden and is gated by visible workspace/results and active overview', () => {
  assert.match(css,/\.pm035-brand-start \.pm035-start-intro\s*\{\s*display: none;/);
  const scope='body.pm035-brand-start #workspace:not([hidden]):has(.pm035-primary [data-view="overview"][aria-current="page"]) #results:not([hidden]) ';
  assert.ok(css.includes(scope+'.pm035-start-intro {\n  display: block;'));
  assert.ok(css.includes(scope+'.pm035-photo-reserve {\n  min-height: 6rem;'));
  assert.doesNotMatch(css, /@import|url\s*\(|!important|https?:/i);
});
for (const [label, before, after] of [
  ['synthetic notice','Syntetisk testmiljö','Produktionsmiljö'],
  ['hidden results','<section id="results" hidden>','<section id="results">'],
  ['shared handler','./pm035-status-ui.mjs','./other.mjs'],
  ['status ID','id="status"','id="changed-status"'],
  ['existing A copy','Skogen i förändring','Se skogen med nya ögon'],
  ['external asset','./pm035-brand-start-candidate.css','https://example.invalid/style.css']
]) test('reject altered '+label, () => {
  const mutated=candidate.replace(before,after);
  assert.notEqual(mutated,candidate);
  assert.throws(()=>validate(mutated,css));
});
for (const [label,before,after] of [
  ['default visibility','display: none;','display: block;'],
  ['overview gate','[data-view="overview"]','[data-view="feed"]'],
  ['hidden workspace', '#workspace:not([hidden])', '#workspace'],
  ['external CSS','display: none;','display: none; background: url(https://example.invalid/photo);']
]) test('reject CSS mutation: '+label, () => {
  const mutated=css.replace(before,after);
  assert.notEqual(mutated,css);
  assert.throws(()=>validate(candidate,mutated));
});
