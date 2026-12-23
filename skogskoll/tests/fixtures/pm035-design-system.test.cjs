'use strict';
// Manual source assertions only; no browser, fonts, network, or release decision.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const hash = source => crypto.createHash('sha256').update(source).digest('hex');
const previousHash = 'e2279910538b2200ad18938e989c9fe51b8aa9fd7830ba651975d5b0013d25ea';
const logoHash = 'dfb315d8701e25508451ab9cb1d01500c9d8cf06bfbf532d51875c6de525b59e';
function tokens(source, prefix) {
  const values = {};
  for (const [, name, value] of source.matchAll(new RegExp('--' + prefix + '-([a-z-]+):\\s*([^;}]+)', 'g'))) {
    assert(!Object.hasOwn(values, name), 'duplicate token: ' + name);
    values[name] = value.trim();
  }
  return values;
}
function luminance(hex) {
  assert.match(hex, /^#[0-9a-f]{6}$/);
  const c = hex.slice(1).match(/../g).map(s => parseInt(s, 16) / 255)
    .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * c[0] + .7152 * c[1] + .0722 * c[2];
}
const pairs = [
  ['ink','paper',4.5],['ink','surface',4.5],['muted','paper',4.5],['muted','surface',4.5],
  ['surface','green',4.5],['green','surface',4.5],['forest','selected',4.5],['reserve-ink','reserve',4.5],
  ['notice-ink','notice-bg',4.5],['uncertain-ink','uncertain-bg',4.5],['control','surface',3],['control','paper',3],
  ['focus','surface',3],['focus','paper',3],['focus','selected',3],['forest','accent',4.5],
  ['map-done-ink','map-done-bg',4.5],['map-watch','map-watch-bg',4.5],['map-boundary','reserve',4.5],
  ['notice-ink','reserve',3],['uncertain-ink','reserve',3],['map-done-ink','reserve',3],['map-watch','reserve',3],
  ['ink','reserve',4.5],['green','paper',4.5],['focus','reserve',3]
];
function validate({css, html, previous, logo}) {
  for (const x of [css, html, previous, logo]) assert.equal(typeof x, 'string', 'required source');
  assert.equal(hash(previous), previousHash, 'previous fixture pin');
  assert.equal(hash(logo), logoHash, 'logo pin');
  const before = tokens(previous, 'profile'), current = tokens(css, 'skog');
  const inherited = Object.entries(before).filter(([n]) => n !== 'font');
  assert.equal(inherited.length, 26);
  for (const [name,value] of inherited) assert.equal(current[name], value, 'inherited role: ' + name);
  for (const [name,value] of Object.entries({
    font:'"Source Sans 3", system-ui, sans-serif', 'weight-body':'400', 'weight-heading':'500',
    'size-body':'1rem','size-small':'.875rem','size-heading':'clamp(1.65rem, 4vw, 2.25rem)',
    'size-subheading':'1.25rem','leading-body':'1.5','leading-heading':'1.2','content-width':'64rem'
  })) assert.equal(current[name],value,'proposed role: ' + name);
  assert.equal(Object.keys(current).length, 36);
  for (const [a,b,min] of pairs) {
    const x = luminance(current[a]), y = luminance(current[b]);
    assert((Math.max(x,y)+.05)/(Math.min(x,y)+.05) >= min, 'contrast '+a+'/'+b);
  }
  const styles = [...html.matchAll(/<style>\n([\s\S]*?)<\/style>/g)];
  assert.equal(styles.length,1);
  assert.equal(styles[0][1],css,'embedded stylesheet differs');
  assert.equal(html.match(/<svg\b[\s\S]*?<\/svg>/g)?.length,1);
  assert.ok(html.includes(logo.trimEnd()),'logo geometry/palette differs');
  assert.doesNotMatch(css, /@import|@font-face|url\s*\(/i);
  assert.doesNotMatch(html,/<(?:script|link|img|iframe|object|embed|form|base|audio|video)\b|\s(?:src|srcset|action|on[a-z]+)\s*=/i);
  assert.doesNotMatch(html.replace(logo.trimEnd(),''), /https?:|\/\//i);
  const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(new Set(ids).size,ids.length);
  const links = [...html.matchAll(/\bhref="([^"]+)"/g)].map(m=>m[1]);
  assert.deepEqual(links.slice(0,4),['#start','#flode','#bevakning','#utforska']);
  assert.ok(links.every(link=>link.startsWith('#')&&ids.includes(link.slice(1))),'only local section links');
  for(const s of ['Anmälan – utförande ej verifierat','Osäker observation','Utförd enligt fiktiv uppgift','Fiktiv områdesgräns','Provbevakning','ingen fontfil ingår','inget fotografi publicerat','prov utan sökfunktion']) assert.ok(html.includes(s),s);
  assert.match(css,/a:focus-visible, input:focus-visible, summary:focus-visible\s*\{\s*outline: 3px solid var\(--skog-focus\)/);
  assert.match(css,/min-height: var\(--skog-target\)/);
  assert.match(css,/\.symbol\.notice \{ border-style: dashed/);
  assert.match(css,/\.symbol\.uncertain \{ border-style: dotted/);
  assert.match(css,/\.symbol\.done \{ border-style: solid/);
  assert.match(css,/\.symbol\.watch \{ border: 3px double/);
  assert.match(css,/\.symbol\.boundary \{ border: 1px dashed/);
  assert.match(css,/@media \(max-width: 40rem\)/);
  return {inherited: inherited.length, colorPairs:pairs.length, visualAcceptance:false, fontDistribution:false, release:'HOLD'};
}
const read = name => fs.readFileSync(path.join(__dirname,name),'utf8');
const candidate = {
  css:read('pm035-design-system.css'),html:read('pm035-design-system.html'),
  previous:read('pm035-map-layers-rehearsal.html'),logo:read('pm035-pixel-tree-reference.svg')
};
assert.deepEqual(validate(candidate),{inherited:26,colorPairs:26,visualAcceptance:false,fontDistribution:false,release:'HOLD'});
const both=(from,to)=>({css:candidate.css.replace(from,to),html:candidate.html.replace(from,to)});
const rejected = [
  {css:candidate.css+'\n'}, both('--skog-ink: #20352a','--skog-ink: #ffffff'),
  both('--skog-target: 44px','--skog-target: 32px'),both('--skog-weight-heading: 500','--skog-weight-heading: 700'),
  both('--skog-font: "Source Sans 3"','--skog-font: "Other"'),
  both('--skog-space: 4px;','--skog-space: 4px; --skog-space: 8px;'),
  both('margin: 0;','margin: 0; background-image: url(test.png);'),
  {html:candidate.html.replace('width="17.5"','width="18"')},
  {html:candidate.html.replace('href="#start"','href="https://example.test/"')},
  {html:candidate.html.replace('href="#flode"','href="#missing"')},
  {html:candidate.html.replaceAll('Osäker observation','Bekräftad förändring')},
  {html:candidate.html.replace('</body>','<script>0</script></body>')},
  {previous:candidate.previous+'\n'},{logo:candidate.logo+'\n'}, {css:undefined}
];
for(const patch of rejected) assert.throws(()=>validate({...candidate,...patch}));
console.log('PASS: 26 inherited profile tokens, 26 declared contrast pairs, exact CSS mirror/logo, four local links, 15/15 rejection cases. No rendered accessibility, font or release approval.');
