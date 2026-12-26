// Test-only projection; no production import, I/O, clock access or authority.
// Exact synthetic dataset bindings use existing registry keys, not object IDs.
const bindings = Object.freeze({
  "skogsstyrelsen.harvest_notifications": "fixture.harvest",
  "skogsstyrelsen.volume.omdrev3": "fixture.volume",
  "lansstyrelsen.actions_in_water": "fixture.water",
  "naturvardsverket.protected_areas": "fixture.protected",
  "lantmateriet.fastighetsindelning_nedladdning_vector": "fixture.property-download",
  "lantmateriet.fastighetsindelning_direkt": "fixture.property-direct",
});
const unknown = "Okänt";
const labels = Object.freeze({
  documented: "Dokumenterad i provet", conditional: "Villkorad i provet", unknown,
  required: "Krävs i provet", recommended: "Rekommenderas i provet",
  not_required: "Krävs inte i provet", pending_dataset_review: "Produktgranskning återstår",
  approved: "Simulerat godkänd", pending_product_layer_check: "Produktgranskning återstår",
  pending_written_or_ordered_scope: "Separat prövning återstår",
  not_assessed: "Ej bedömd",
  complete: "Komplett inom provets scope", partial: "Ofullständig",
  failed: "Misslyckad",
});
const reject = () => { throw new TypeError("Invalid synthetic source-information input"); };
function exact(obj, keys) {
  if (!obj || Object.getPrototypeOf(obj) !== Object.prototype ||
      Object.keys(obj).length !== keys.length ||
      Reflect.ownKeys(obj).length !== keys.length ||
      !keys.every(k => Object.hasOwn(obj,k) && Object.hasOwn(Object.getOwnPropertyDescriptor(obj,k),"value"))) reject();
}
function bounded(value, nullable = false) {
  if (nullable && value === null) return;
  if (typeof value !== "string" || value.length < 1 || value.length > 240 ||
      value.trim() !== value || /[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/u.test(value)) reject();
}
function oneOf(value, allowed) { if (!allowed.includes(value)) reject(); }
function utc(value, nullable = false) {
  if (nullable && value === null) return null;
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/.test(value)) reject();
  const ms = Date.parse(value);
  if (!Number.isFinite(ms) || new Date(ms).toISOString().replace(".000Z","Z") !== value) reject();
  return ms;
}
function date(value) {
  if (value === null) return;
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) reject();
  utc(value+"T00:00:00Z");
}

export function projectSourceInformation(record) {
  exact(record, ["mode","source_key","dataset_id","dataset_name","producer","distributor",
    "processing","rights","observation","as_of","freshness_limit_hours"]);
  if (record.mode !== "synthetic" || typeof record.source_key !== "string" || !Object.hasOwn(bindings,record.source_key) ||
      bindings[record.source_key] !== record.dataset_id) reject();
  for (const k of ["dataset_name","producer","distributor","processing"]) bounded(record[k], k === "distributor" || k === "processing");
  const asOf = utc(record.as_of);
  if (!Number.isInteger(record.freshness_limit_hours) || record.freshness_limit_hours < 1 ||
      record.freshness_limit_hours > 720) reject();
  const r = record.rights;
  exact(r, ["assessment","licence","licence_url","licence_scope","reviewed_on",
    "attribution_status","attribution_text","customer_display_status"]);
  oneOf(r.assessment, ["documented","conditional","unknown"]);
  oneOf(r.attribution_status, ["required","recommended","not_required","unknown","pending_dataset_review"]);
  oneOf(r.customer_display_status, ["approved","conditional","pending_product_layer_check",
    "pending_written_or_ordered_scope","not_assessed","unknown"]);
  for (const k of ["licence","licence_url","licence_scope","attribution_text"]) bounded(r[k],true);
  date(r.reviewed_on);
  if (r.reviewed_on !== null && r.reviewed_on > record.as_of.slice(0,10)) reject();
  // Only an inert, fictional URI; never create a live link from a fixture.
  if (r.licence_url !== null && !/^https:\/\/example\.invalid\/licence\/[a-z0-9-]{1,60}$/.test(r.licence_url)) reject();
  if (r.assessment === "unknown" && (r.licence !== null || r.licence_url !== null)) reject();
  if (r.assessment !== "unknown" && (r.licence === null || r.licence_scope === null || r.reviewed_on === null)) reject();
  if (["required","recommended"].includes(r.attribution_status) && r.attribution_text === null) reject();
  if (r.customer_display_status === "approved" &&
      (r.assessment !== "documented" || r.licence_url === null ||
       ["unknown","pending_dataset_review"].includes(r.attribution_status))) reject();

  const o = record.observation;
  exact(o, ["source_date","scope","latest_attempt_status","latest_attempt_at","last_complete_at"]);
  bounded(o.scope);
  date(o.source_date);
  if (o.source_date !== null && o.source_date > record.as_of.slice(0,10)) reject();
  oneOf(o.latest_attempt_status, ["complete","partial","failed","unknown"]);
  const attempt = utc(o.latest_attempt_at,true);
  const complete = utc(o.last_complete_at,true);
  if ((attempt !== null && attempt > asOf) || (complete !== null && complete > asOf)) reject();
  if (o.latest_attempt_status === "unknown" ? attempt !== null : attempt === null) reject();
  if (o.latest_attempt_status === "complete" && (complete === null || complete !== attempt)) reject();
  if (["partial","failed"].includes(o.latest_attempt_status) && complete !== null && complete >= attempt) reject();
  const ageHours = complete === null ? null : (asOf-complete)/3600000;
  const freshness = ageHours === null ? "unknown" :
    ageHours > record.freshness_limit_hours ? "over_fixture_limit" : "within_fixture_limit";
  const freshnessLabel = freshness === "unknown" ? unknown : freshness === "over_fixture_limit" ?
    "Äldre än provets gräns" : "Inom provets åldersgräns";
  const attributionText = ["unknown","pending_dataset_review"].includes(r.attribution_status) ?
    null : r.attribution_text;
  // Closed projection: no raw source record, credentials, geometry, payload, links or release capability.
  return Object.freeze({
    fixture: true, customerDisplayAuthorized: false, freshness, ageHours,
    title: record.dataset_name,
    rows: Object.freeze([
      ["Källnyckel (prov)",record.source_key], ["Dataset (fiktivt ID)",record.dataset_id],
      ["Producent",record.producer], ["Distributör",record.distributor ?? unknown],
      ["Bearbetning",record.processing ?? unknown], ["Licens (prov)",r.licence ?? unknown],
      ["Licenslänk (fiktiv)",r.licence_url ?? unknown], ["Licensens omfattning",r.licence_scope ?? unknown],
      ["Rättighetsbedömning",labels[r.assessment]], ["Rättighetskontroll (prov)",r.reviewed_on ?? unknown],
      ["Attribution",labels[r.attribution_status]], ["Källangivelse (prov)",attributionText ?? unknown],
      ["Kundvisningsstatus (prov)",labels[r.customer_display_status]],
      ["Källans eget datum",o.source_date ?? unknown], ["Geografiskt scope (prov)",o.scope],
      ["Senaste försök",labels[o.latest_attempt_status]], ["Försökstid (UTC)",o.latest_attempt_at ?? unknown],
      ["Senaste kompletta observation (UTC)",o.last_complete_at ?? unknown],
      ["Ålder vid provtid",ageHours === null ? unknown : ageHours.toFixed(1)+" timmar"],
      ["Aktualitet (syntetisk gräns)",freshnessLabel], ["Provtid (UTC)",record.as_of],
    ].map(row=>Object.freeze(row))),
  });
}

// Render only through textContent; no innerHTML, live URLs, network or production DOM dependency.
// Validate before showing anything; on rejection replace old content with a neutral message.
// The container and its document are test-harness dependencies.
export function renderSourceInformation(container, record) {
  const d = container.ownerDocument;
  let model;
  try { model = projectSourceInformation(record); } catch (e) {
    if (!(e instanceof TypeError)) throw e;
    const message = d.createElement("p");
    message.textContent = "Ogiltigt provunderlag – ingen källinformation visas.";
    container.replaceChildren(message);
    return false;
  }
  const section = d.createElement("section");
  const heading = d.createElement("h2");
  heading.textContent = model.title;
  const notice = d.createElement("p");
  notice.textContent = "Syntetisk testdata – ingen verklig kundvisning godkänd.";
  const list = d.createElement("dl");
  for (const [label,value] of model.rows) {
    const term = d.createElement("dt"), description = d.createElement("dd");
    term.textContent = label;
    description.textContent = value;
    list.append(term,description);
  }
  section.append(heading,notice,list);
  container.replaceChildren(section);
  return true;
}
