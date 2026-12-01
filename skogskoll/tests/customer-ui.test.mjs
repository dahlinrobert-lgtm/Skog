import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const sourceHtml = readFileSync(new URL("../index.html", import.meta.url), "utf8");
const publishedHtml = readFileSync(new URL("../../docs/skogskoll/index.html", import.meta.url), "utf8");
const nav = publishedHtml.match(/<nav class="skog-global-nav"[\s\S]*?<\/nav>/)?.[0] ?? "";

test("customer navigation contains only Skogssikt destinations", () => {
  assert.match(nav, /Skogssikt/);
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

test("watch-area edit mode exposes an explicit save and cancel flow", () => {
  assert.match(publishedHtml, /id="cancelAreaEdit"/);
  assert.match(publishedHtml, /Spara ändringar/);
  assert.match(publishedHtml, /watchAreaRepository\.update\(selectedAreaId,area\)/);
  assert.match(publishedHtml, /clearAreaEditor\(\)/);
});

test("saved watch areas render on the customer map without opening internal Skog pages", () => {
  assert.match(publishedHtml, /id="customerMap"/);
  assert.match(publishedHtml, /script\.src="https:\/\/unpkg\.com\/leaflet@1\.9\.4\/dist\/leaflet\.js"/);
  assert.match(publishedHtml, /L\.map\("customerMap"\)\.setView\(initialCenter,10\)/);
  assert.match(publishedHtml, /L\.circle\(\[area\.center\[1\],area\.center\[0\]\]/);
  assert.match(publishedHtml, /L\.geoJSON\(area\.geometry/);
  assert.doesNotMatch(publishedHtml, /window\.open|docs\/karta\.html/);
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


test("deleting the mapped watch area clears only that area from the customer map", () => {
  for (const html of [sourceHtml, publishedHtml]) {
    assert.match(html, /let customerMap=null,customerMapLayer=null,customerMapAreaId=null,leafletPromise=null/);
    assert.match(html, /customerMapAreaId=area\.id/);
    assert.match(html, /if\(customerMapAreaId===area\.id\)/);
    assert.match(html, /customerMap\.removeLayer\(customerMapLayer\)/);
    assert.match(html, /customerMapLayer=null/);
    assert.match(html, /customerMapAreaId=null/);
    assert.match(html, /Bevakningen har tagits bort\. Kartan har uppdaterats\./);
    assert.match(html, /Kunde inte ta bort bevakningen:/);
  }
});


test("password recovery is supported by the published and source customer pages", () => {
  for (const html of [sourceHtml, publishedHtml]) {
    assert.match(html, /id="resetPasswordRequest"/);
    assert.match(html, /id="passwordRecoveryForm"/);
    assert.match(html, /id="newAuthPassword"/);
    assert.match(html, /id="confirmAuthPassword"/);
    assert.match(html, /supabase\.auth\.resetPasswordForEmail/);
    assert.match(html, /supabase\.auth\.updateUser\(\{password\}\)/);
    assert.match(html, /event==="PASSWORD_RECOVERY"/);
    assert.match(html, /error_code/);
    assert.match(html, /otp_expired/);
  }
  assert.match(publishedHtml, /window\.location\.origin\+window\.location\.pathname/);
});
