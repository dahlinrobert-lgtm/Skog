import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const sourceHtml = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const publishedHtml = readFileSync(new URL("../../docs/skogskoll/index.html", import.meta.url), "utf8");
const nav = publishedHtml.match(/<nav class="skog-global-nav"[\s\S]*?<\/nav>/)?.[0] ?? "";

test("customer navigation contains only Skogskoll destinations", () => {
  assert.match(nav, /Skogskoll/);
  for (const href of ["#flow", "#map-preview", "#watch-areas", "#history", "#account"]) {
    assert.ok(nav.includes('href="' + href + '"'), "missing customer destination " + href);
    assert.match(publishedHtml, new RegExp('id="' + href.slice(1) + '"'));
  }
  assert.doesNotMatch(nav, /\.\.\/|docs\/|bevakning\.html|karta\.html|historik\.html/);
});

test("published customer page contains the current auth and watch-area integration", () => {
  for (const token of ['id="authEmail"', 'id="authPassword"', 'id="signUp"', 'id="signIn"', 'createWatchAreaRepository', 'supabase.auth.signUp']) {
    assert.ok(publishedHtml.includes(token), "published customer page is missing " + token);
  }
  assert.ok(sourceHtml.includes('id="signUp"'), "source customer page should retain the signup action");
});

test("customer page does not link to internal Skog pages", () => {
  assert.doesNotMatch(publishedHtml, /href=["'][^"']*(?:\.\.\/|\/docs\/karta\.html|\/Skog\/karta\.html)/);
});

test("daily change feed is primary and clearly marks disconnected data", () => {
  assert.match(publishedHtml, /id="flow"/);
  assert.match(publishedHtml, /Förändringar – dag för dag/);
  assert.match(publishedHtml, /id="flowDate"/);
  assert.match(publishedHtml, /Inga verifierade snapshots är anslutna ännu/);
  assert.match(publishedHtml, /kompletta, jämförbara snapshots/);
});

test("map preview never opens the internal Skog map", () => {
  const mapArea = publishedHtml.match(/function mapArea\(area\)\{[\s\S]*?\n\}/)?.[0] ?? "";
  assert.ok(mapArea);
  assert.doesNotMatch(mapArea, /window\.open|docs\/karta\.html/);
  assert.match(mapArea, /Kundkartan är ännu inte ansluten/);
});


test("auth actions validate credentials before calling Supabase", () => {
  const credentialReader = publishedHtml.match(/function readAuthCredentials\(\)\{[\s\S]*?\n\}/)?.[0] ?? "";
  assert.ok(credentialReader, "missing shared auth credential validation");
  assert.match(credentialReader, /if\(!email\)/);
  assert.match(credentialReader, /giltig e-postadress/);
  assert.match(credentialReader, /if\(!password\)/);
  assert.match(credentialReader, /password\.length<8/);

  const signIn = publishedHtml.match(/byId\("signIn"\)\.addEventListener\("click",async\(\)=>\{[\s\S]*?\n\}\);/)?.[0] ?? "";
  const signUp = publishedHtml.match(/byId\("signUp"\)\.addEventListener\("click",async\(\)=>\{[\s\S]*?\n\}\);/)?.[0] ?? "";
  assert.ok(signIn && signUp, "missing auth click handlers");
  assert.ok(signIn.indexOf("readAuthCredentials()") < signIn.indexOf("supabase.auth.signInWithPassword"));
  assert.ok(signUp.indexOf("readAuthCredentials()") < signUp.indexOf("supabase.auth.signUp"));
  assert.match(signUp, /if\(!credentials\)return/);
});
