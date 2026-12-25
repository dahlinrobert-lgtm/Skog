import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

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
  assert.match(publishedHtml, /Flödet är inte anslutet ännu/);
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


// Execute only the exact inline date handling, without fetching scripts or data.
function feedParts(html) {
  const section = html.match(/<section class="card wide feed-card" id="flow"[\s\S]*?<\/section>/)?.[0];
  const code = html.match(/const flowDate=byId\("flowDate"\);[\s\S]*?setFeedDay\(lastFeedDay\);/)?.[0];
  assert.ok(section && code, "missing feed fragment");
  return { section, code };
}

function feedHarness(html) {
  const { code } = feedParts(html);
  const handlers = {};
  const elements = Object.fromEntries(["flowDate", "previousFeedDay", "nextFeedDay", "feedSelectedDay"].map(id => [id, {
    value: "", disabled: false, textContent: "",
    addEventListener(event, callback) { handlers[id + ":" + event] = callback; }
  }]));
  class FixedDate extends Date {
    constructor(...args) { super(...(args.length ? args : [2026, 11, 25, 12])); }
  }
  runInNewContext(code, { Date: FixedDate, byId(id) {
    assert.ok(Object.hasOwn(elements, id), "unexpected element: " + id);
    return elements[id];
  }}, { timeout: 1000 });
  const date = elements.flowDate;
  return {
    elements, date,
    change(value) { date.value = value; handlers["flowDate:change"](); },
    previous() { handlers["previousFeedDay:click"](); },
    next() { handlers["nextFeedDay:click"](); },
    check(value) {
      assert.equal(date.value, value);
      assert.equal(elements.feedSelectedDay.textContent, "Snapshot för vald dag: " + value);
    }
  };
}

test("source and Pages feed markup and executed date handler stay identical", () => {
  assert.deepEqual(feedParts(sourceHtml), feedParts(publishedHtml));
});

for (const [label, html] of [["source", sourceHtml], ["Pages", publishedHtml]]) {
  test(label + ": disconnected status is unknown, not zero or a verified empty day", () => {
    const { section } = feedParts(html);
    assert.match(section, /PROTOTYP · EJ ANSLUTEN/);
    assert.match(section, /Flödet är inte anslutet ännu/);
    assert.match(section, /Okänt – data saknas/);
    assert.match(section, /Datumvalet hämtar inga data/);
    assert.match(section, /kompletta, jämförbara snapshots med verifierad kundvisningsrätt/);
    assert.match(section, /id="feedSelectedDay" aria-live="polite"/);
    assert.match(section, /id="flowDate" type="date" min="0001-01-01" max="9999-12-31"/);
    assert.doesNotMatch(section, /Dagens snapshot|Inga publicerade|Inga verifierade snapshots för vald dag/);
    const h = feedHarness(html);
    h.check("2026-12-25");
    h.previous(); h.check("2026-12-24");
    h.next(); h.check("2026-12-25");
  });

  test(label + ": empty, malformed and impossible dates restore last valid day", () => {
    const h = feedHarness(html);
    h.change("2024-02-29"); h.check("2024-02-29");
    for (const value of ["", "NaN-NaN-NaN", "2023-02-29", "2026-04-31", "2026-00-05", "2026-13-01", "2026-01-00", "0000-01-01", "10000-01-01", "2026-1-01", " 2026-01-01", "2026-01-01\n"]) {
      h.change(value); h.check("2024-02-29");
    }
    h.date.value = ""; h.previous(); h.check("2024-02-28");
    h.date.value = ""; h.next(); h.check("2024-02-29");
  });

  test(label + ": stepping handles calendar boundaries and leap years", () => {
    const h = feedHarness(html);
    for (const [from, to] of [["2026-12-31", "2027-01-01"], ["2024-02-28", "2024-02-29"], ["2024-02-29", "2024-03-01"], ["2023-02-28", "2023-03-01"], ["1900-02-28", "1900-03-01"], ["2000-02-28", "2000-02-29"], ["2026-03-29", "2026-03-30"], ["2026-10-25", "2026-10-26"], ["0099-12-31", "0100-01-01"]]) {
      h.change(from); h.next(); h.check(to);
      h.previous(); h.check(from);
    }
  });

  test(label + ": date limits remain valid and arrows recover after changing date", () => {
    const h = feedHarness(html);
    h.change("0001-01-01"); h.check("0001-01-01");
    assert.equal(h.elements.previousFeedDay.disabled, true);
    h.previous(); h.check("0001-01-01");
    h.next(); h.check("0001-01-02");
    assert.equal(h.elements.previousFeedDay.disabled, false);
    h.change("9999-12-31"); h.check("9999-12-31");
    assert.equal(h.elements.nextFeedDay.disabled, true);
    h.next(); h.check("9999-12-31");
    h.previous(); h.check("9999-12-30");
    assert.equal(h.elements.nextFeedDay.disabled, false);
  });
}


// Standalone owner preview: exercise the exact shipped feed, not a second implementation.
const previewHtml = readFileSync(new URL("./fixtures/pm028-feed-mobile-preview.html", import.meta.url), "utf8");
const { createHash } = await import("node:crypto");
const previewScript = previewHtml.match(/<script>([\s\S]*?)<\/script>/)?.[1];
const previewStyle = previewHtml.match(/<style>([\s\S]*?)<\/style>/)?.[1];

test("PM-028 preview preserves exact merged feed markup, handler and styling", () => {
  assert.deepEqual(feedParts(previewHtml), feedParts(sourceHtml));
  assert.deepEqual(feedParts(previewHtml), feedParts(publishedHtml));
  const tokens = readFileSync(new URL("../assets/css/tokens.css", import.meta.url), "utf8");
  const shell = readFileSync(new URL("../assets/css/app-shell.css", import.meta.url), "utf8");
  assert.equal(previewStyle, "\n" + sourceHtml.match(/<style>([\s\S]*?)<\/style>/)[1] + "\n" + tokens + "\n" + shell + "\n");
  assert.match(previewHtml, /Isolerad testvy · inga verkliga data/);
  assert.match(previewHtml, /name="viewport" content="width=device-width, initial-scale=1"/);
});

test("PM-028 preview has only hash-pinned inline script and style and no external references", () => {
  assert.ok(previewScript && previewStyle);
  const digest = value => createHash("sha256").update(value).digest("base64");
  const policy = "default-src 'none'; script-src 'sha256-" + digest(previewScript) + "'; style-src 'sha256-" + digest(previewStyle) + "'; connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'";
  assert.ok(previewHtml.includes('<meta http-equiv="Content-Security-Policy" content="' + policy + '">'));
  assert.ok(previewHtml.indexOf("Content-Security-Policy") < previewHtml.indexOf("<style>"));
  assert.equal((previewHtml.match(/<script\b/gi) || []).length, 1);
  assert.equal((previewHtml.match(/<style\b/gi) || []).length, 1);
  assert.doesNotMatch(previewHtml, /\b(?:src|href|srcset|action|poster|on[a-z]+|style)\s*=|<(?:link|iframe|img|object|embed|form|base)\b|@import\b|url\s*\(/i);
  assert.equal(previewScript, '\nconst byId=id=>document.getElementById(id);\n' + feedParts(sourceHtml).code + '\nbyId("previewClearDate").addEventListener("click",()=>{\n flowDate.value="";\n flowDate.dispatchEvent(new Event("change"));\n});\n');
});

test("PM-028 preview exact handler passes invalid date and civil day tests", () => {
  const h = feedHarness(previewHtml);
  h.check("2026-12-25");
  h.change("2024-02-29"); h.check("2024-02-29");
  h.change(""); h.check("2024-02-29");
  h.next(); h.check("2024-03-01");
  h.previous(); h.check("2024-02-29");
  h.change("9999-12-31"); h.next(); h.check("9999-12-31");
});

test("PM-028 preview test-only clear button executes the real change listener", () => {
  const handlers = new Map();
  const elements = Object.fromEntries(["flowDate", "previousFeedDay", "nextFeedDay", "feedSelectedDay", "previewClearDate"].map(id => [id, {
    value: "", disabled: false, textContent: "",
    addEventListener(event, callback) { handlers.set(id + ":" + event, callback); },
    dispatchEvent(event) { handlers.get(id + ":" + event.type)(); }
  }]));
  class LocalEvent { constructor(type) { this.type = type; } }
  runInNewContext(previewScript, { Date, Event: LocalEvent, document: {
    getElementById(id) { assert.ok(Object.hasOwn(elements, id)); return elements[id]; }
  }}, { timeout: 1000 });
  elements.flowDate.value = "2024-12-31";
  handlers.get("flowDate:change")();
  handlers.get("previewClearDate:click")();
  assert.equal(elements.flowDate.value, "2024-12-31");
  assert.equal(elements.feedSelectedDay.textContent, "Snapshot för vald dag: 2024-12-31");
  handlers.get("nextFeedDay:click")();
  assert.equal(elements.flowDate.value, "2025-01-01");
});
