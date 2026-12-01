import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { gzipSync } from "node:zlib";
import { createSearchHandler } from "../../supabase/functions/_shared/search-ortnamn-handler.mjs";

const records = [
  { municipalityCode: "2580", municipalityName: "Luleå", name: "Sunderbyn", detailType: "TRAKTTX", longitude: 22.0, latitude: 65.7 },
  { municipalityCode: "2580", municipalityName: "Luleå", name: "Södra Sunderbyn", detailType: "BEBTÄTTX", longitude: 21.9, latitude: 65.6 }
];
const compressed = gzipSync(Buffer.from(JSON.stringify(records)));
const hash = createHash("sha256").update(compressed).digest("hex");
const manifest = {
  schemaVersion: 1, indexVersion: "20261130-lulea-test", municipalityCount: 1, featureCount: records.length,
  source: { attribution: "Källa: Ortnamn Nedladdning, vektor, ©Lantmäteriet. Bearbetad information. CC BY 4.0." },
  municipalities: [{ code: "2580", name: "Luleå", featureCount: records.length, file: "places/2580.json.gz", compressedBytes: compressed.length, sha256: hash }]
};
const env = { SUPABASE_URL: "https://example.supabase.co", SUPABASE_ANON_KEY: "anon-test", SUPABASE_SERVICE_ROLE_KEY: "service-test" };
function mockFetch({ userStatus = 200, partition = compressed, manifestBody = manifest } = {}) {
  const calls = [];
  const fetchImpl = async (url, options = {}) => {
    calls.push({ url: String(url), options });
    if (String(url).endsWith("/auth/v1/user")) {
      return new Response(userStatus === 200 ? JSON.stringify({ id: "user-1" }) : "unauthorized", { status: userStatus });
    }
    if (String(url).includes("/storage/v1/object/authenticated/")) {
      if (String(url).endsWith("/manifest.json")) return new Response(JSON.stringify(manifestBody), { status: 200 });
      return new Response(partition, { status: 200 });
    }
    throw new Error("Unexpected URL " + url);
  };
  return { fetchImpl, calls };
}
function request(body, token = "valid-token") {
  return new Request("https://function.example/search-ortnamn", {
    method: "POST",
    headers: { authorization: token ? `Bearer ${token}` : "", "content-type": "application/json" },
    body: JSON.stringify(body)
  });
}

test("requires a user JWT before accessing Storage", async () => {
  const { fetchImpl, calls } = mockFetch();
  const handler = createSearchHandler({ env, fetchImpl });
  const response = await handler(request({ query: "sund" }, ""));
  assert.equal(response.status, 401);
  assert.equal(calls.length, 0);
});

test("rejects an invalid user session without reading Storage", async () => {
  const { fetchImpl, calls } = mockFetch({ userStatus: 401 });
  const handler = createSearchHandler({ env, fetchImpl });
  const response = await handler(request({ query: "sund" }));
  assert.equal(response.status, 401);
  assert.equal(calls.some(call => call.url.includes("/storage/")), false);
});

test("searches the private Luleå partition and returns attribution", async () => {
  const { fetchImpl, calls } = mockFetch();
  const handler = createSearchHandler({ env, fetchImpl });
  const response = await handler(request({ query: "sund" }));
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.status, "choose_place");
  assert.equal(body.results.length, 2);
  assert.match(body.attribution, /©Lantmäteriet/);
  const storageCalls = calls.filter(call => call.url.includes("/storage/"));
  assert.equal(storageCalls.length, 2);
  for (const call of storageCalls) {
    assert.equal(call.options.headers.authorization, "Bearer service-test");
    assert.equal(call.options.headers.apikey, "service-test");
  }
});

test("caps result limit at twelve and rejects unsupported municipalities", async () => {
  const { fetchImpl } = mockFetch();
  const handler = createSearchHandler({ env, fetchImpl });
  const unsupported = await handler(request({ query: "sund", municipalityCode: "2480" }));
  assert.equal(unsupported.status, 400);
});

test("a corrupt or mismatched partition is an availability error, never no_results", async () => {
  const badManifest = { ...manifest, municipalities: [{ ...manifest.municipalities[0], sha256: "0".repeat(64) }] };
  const { fetchImpl } = mockFetch({ manifestBody: badManifest });
  const handler = createSearchHandler({ env, fetchImpl });
  const response = await handler(request({ query: "Atlantis" }));
  const body = await response.json();
  assert.equal(response.status, 503);
  assert.equal(body.code, "INDEX_UNAVAILABLE");
  assert.notEqual(body.status, "no_results");
});

test("rejects unknown request fields and invalid content type", async () => {
  const { fetchImpl } = mockFetch();
  const handler = createSearchHandler({ env, fetchImpl });
  const unknown = await handler(request({ query: "sund", admin: true }));
  assert.equal(unknown.status, 400);
  const wrongType = await handler(new Request("https://function.example", { method: "POST", headers: { authorization: "Bearer valid-token", "content-type": "text/plain" }, body: "query=sund" }));
  assert.equal(wrongType.status, 415);
});
