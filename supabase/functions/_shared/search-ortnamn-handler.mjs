import { normalizePlaceSearchText, resolvePlaceSearch } from "./ortnamn-search.mjs";

const BUCKET = "reference-data";
const INDEX_VERSION = "20261130-lulea-test";
const MUNICIPALITY_CODE = "2580";
const ATTRIBUTION = "Källa: Ortnamn Nedladdning, vektor, ©Lantmäteriet. Bearbetad information. CC BY 4.0.";
const MAX_BODY_BYTES = 4096;
const MAX_QUERY_LENGTH = 100;
const MAX_RESULTS = 12;

function json(body, status, corsHeaders = {}) {
  return new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...corsHeaders } });
}
function baseHeaders(origin, allowedOrigins) {
  if (!origin) return {};
  if (!allowedOrigins.has(origin)) return null;
  return { "access-control-allow-origin": origin, "vary": "Origin", "access-control-allow-methods": "POST, OPTIONS",
    "access-control-allow-headers": "authorization, apikey, content-type", "access-control-max-age": "600" };
}
async function sha256Hex(bytes) {
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map(byte => byte.toString(16).padStart(2, "0")).join("");
}
async function decompressGzip(bytes) {
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}
async function fetchStorageObject(fetchImpl, baseUrl, serviceKey, path) {
  const url = `${baseUrl}/storage/v1/object/authenticated/${BUCKET}/${path.split("/").map(encodeURIComponent).join("/")}`;
  const response = await fetchImpl(url, { headers: { apikey: serviceKey, authorization: `Bearer ${serviceKey}` } });
  if (!response.ok) throw new Error(`Storage read failed (${response.status}).`);
  return new Uint8Array(await response.arrayBuffer());
}
export function createSearchHandler({ env, fetchImpl = fetch }) {
  const baseUrl = env.SUPABASE_URL?.replace(/\\/$/, "");
  const anonKey = env.SUPABASE_ANON_KEY;
  const serviceKey = env.SUPABASE_SERVICE_ROLE_KEY;
  const allowedOrigins = new Set((env.ORTNAMN_ALLOWED_ORIGINS || "").split(",").map(value => value.trim()).filter(Boolean));
  let indexPromise = null;

  async function loadIndex() {
    if (!indexPromise) {
      indexPromise = (async () => {
        const manifestBytes = await fetchStorageObject(fetchImpl, baseUrl, serviceKey, `ortnamn/${INDEX_VERSION}/manifest.json`);
        let manifest;
        try { manifest = JSON.parse(new TextDecoder().decode(manifestBytes)); }
        catch { throw new Error("Index manifest is invalid JSON."); }
        if (manifest.schemaVersion !== 1 || manifest.indexVersion !== INDEX_VERSION ||
            !Array.isArray(manifest.municipalities) || manifest.municipalityCount !== 1 ||
            manifest.featureCount !== manifest.municipalities[0]?.featureCount ||
            manifest.municipalities[0]?.code !== MUNICIPALITY_CODE ||
            manifest.municipalities[0]?.file !== `places/${MUNICIPALITY_CODE}.json.gz` ||
            !Number.isInteger(manifest.municipalities[0]?.compressedBytes) ||
            !/^[a-f0-9]{64}$/.test(manifest.municipalities[0]?.sha256 || "") ||
            typeof manifest.source?.attribution !== "string" || !manifest.source.attribution.includes("©Lantmäteriet")) {
          throw new Error("Index manifest does not match the supported Luleå index contract.");
        }
        const partitionPath = `ortnamn/${INDEX_VERSION}/${manifest.municipalities[0].file}`;
        const compressed = await fetchStorageObject(fetchImpl, baseUrl, serviceKey, partitionPath);
        if (compressed.byteLength !== manifest.municipalities[0].compressedBytes) throw new Error("Partition byte length does not match manifest.");
        if (await sha256Hex(compressed) !== manifest.municipalities[0].sha256) throw new Error("Partition SHA-256 does not match manifest.");
        let records;
        try { records = JSON.parse(new TextDecoder().decode(await decompressGzip(compressed))); }
        catch { throw new Error("Partition gzip or JSON payload is invalid."); }
        if (!Array.isArray(records) || records.length !== manifest.featureCount ||
            records.some(record => record?.municipalityCode !== MUNICIPALITY_CODE)) {
          throw new Error("Partition record count or municipality scope does not match manifest.");
        }
        return { records, attribution: manifest.source.attribution };
      })().catch(error => { indexPromise = null; throw error; });
    }
    return indexPromise;
  }

  return async function handle(req) {
    const origin = req.headers.get("origin");
    const cors = baseHeaders(origin, allowedOrigins);
    if (cors === null) return json({ error: "Origin not allowed." }, 403);
    if (req.method === "OPTIONS") {
      if (origin && !cors) return json({ error: "Origin not allowed." }, 403);
      return new Response(null, { status: 204, headers: cors || {} });
    }
    if (req.method !== "POST") return json({ error: "Method not allowed." }, 405, cors || {});
    if (!baseUrl || !anonKey || !serviceKey) return json({ error: "Search service is not configured." }, 503, cors || {});
    const authorization = req.headers.get("authorization") || "";
    const match = authorization.match(/^Bearer\\s+(.+)$/i);
    if (!match) return json({ error: "Authentication required." }, 401, cors || {});
    const userResponse = await fetchImpl(`${baseUrl}/auth/v1/user`, { headers: { apikey: anonKey, authorization: `Bearer ${match[1]}` } });
    if (!userResponse.ok) return json({ error: "Invalid or expired user session." }, 401, cors || {});
    let user;
    try { user = await userResponse.json(); } catch { return json({ error: "Invalid authentication response." }, 401, cors || {}); }
    if (!user?.id) return json({ error: "Invalid authenticated user." }, 401, cors || {});
    const contentType = req.headers.get("content-type") || "";
    if (!contentType.toLowerCase().includes("application/json")) return json({ error: "Content-Type must be application/json." }, 415, cors || {});
    const declaredLength = Number(req.headers.get("content-length") || 0);
    if (declaredLength > MAX_BODY_BYTES) return json({ error: "Request body is too large." }, 413, cors || {});
    let body;
    try {
      const raw = await req.text();
      if (new TextEncoder().encode(raw).byteLength > MAX_BODY_BYTES) return json({ error: "Request body is too large." }, 413, cors || {});
      body = JSON.parse(raw);
    } catch { return json({ error: "Request body must be valid JSON." }, 400, cors || {}); }
    if (!body || typeof body !== "object" || Array.isArray(body) ||
        Object.keys(body).some(key => !["query", "municipalityCode", "limit"].includes(key))) {
      return json({ error: "Request must contain only query, municipalityCode, and limit." }, 400, cors || {});
    }
    if (typeof body.query !== "string" || body.query.length > MAX_QUERY_LENGTH) return json({ error: "query must be a string of at most 100 characters." }, 400, cors || {});
    const normalizedQuery = normalizePlaceSearchText(body.query);
    if (normalizedQuery.length < 2) return json({ status: "idle", results: [], municipalities: [], attribution: ATTRIBUTION }, 200, cors || {});
    if (body.municipalityCode != null && body.municipalityCode !== MUNICIPALITY_CODE) return json({ error: "Only municipality 2580 (Luleå) is available in this prototype." }, 400, cors || {});
    if (body.limit != null && (!Number.isInteger(body.limit) || body.limit < 1)) return json({ error: "limit must be a positive integer." }, 400, cors || {});
    const limit = Math.min(body.limit ?? MAX_RESULTS, MAX_RESULTS);
    try {
      const index = await loadIndex();
      const result = resolvePlaceSearch(index.records, body.query, { municipalityCode: MUNICIPALITY_CODE, limit });
      return json({ ...result, attribution: index.attribution }, 200, cors || {});
    } catch (error) {
      return json({ error: "Place index is temporarily unavailable.", code: "INDEX_UNAVAILABLE" }, 503, cors || {});
    }
  };
}
