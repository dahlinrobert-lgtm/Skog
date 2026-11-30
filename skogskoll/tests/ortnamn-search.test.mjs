import test from "node:test";
import assert from "node:assert/strict";
import {
  formatPlaceOption,
  listPlaceMunicipalities,
  normalizePlaceSearchText,
  resolvePlaceSearch,
  searchPlaceNames
} from "../src/ortnamn-search.mjs";

const records = [
  { municipalityCode: "2580", municipalityName: "Luleå", name: "Sunderbyn", detailType: "TRAKTTX", longitude: 22.0, latitude: 65.7 },
  { municipalityCode: "2580", municipalityName: "Luleå", name: "Södra Sunderbyn", detailType: "BEBTÄTTX", longitude: 21.9, latitude: 65.6 },
  { municipalityCode: "2480", municipalityName: "Umeå", name: "Sunderbyn", detailType: "BEBTX", longitude: 20.0, latitude: 64.0 },
  { municipalityCode: "2580", municipalityName: "Luleå", name: "Notviken", detailType: "BEBTX", longitude: 22.1, latitude: 65.6 },
  { municipalityCode: "2580", municipalityName: "Luleå", name: "Notviken", detailType: "ANLTX", longitude: 22.11, latitude: 65.61 }
];

test("normalizes Swedish diacritics and punctuation for search", () => {
  assert.equal(normalizePlaceSearchText("  SÖDRA-Sunderbyn! "), "sodra sunderbyn");
});

test("municipality list is distinct and sorted by municipality name", () => {
  assert.deepEqual(listPlaceMunicipalities(records), [
    { code: "2580", name: "Luleå" },
    { code: "2480", name: "Umeå" }
  ]);
});

test("same place name in several municipalities requires municipality selection", () => {
  const result = resolvePlaceSearch(records, "Sunderbyn");
  assert.equal(result.status, "choose_municipality");
  assert.deepEqual(new Set(result.municipalities.map(item => item.code)), new Set(["2580", "2480"]));
});

test("municipality filter resolves a unique result without confusing another municipality", () => {
  const result = resolvePlaceSearch(records, "Södra", { municipalityCode: "2580" });
  assert.equal(result.status, "ready");
  assert.equal(result.selected.name, "Södra Sunderbyn");
  assert.equal(result.selected.coordinateSemantics, "cartographic_label_position");
});

test("multiple records with same name in one municipality require place selection", () => {
  const result = resolvePlaceSearch(records, "Notviken", { municipalityCode: "2580" });
  assert.equal(result.status, "choose_place");
  assert.equal(result.results.length, 2);
  assert.notEqual(result.results[0].detailType, result.results[1].detailType);
});

test("search is accent-insensitive and supports partial names", () => {
  const result = searchPlaceNames(records, "sodra sunder");
  assert.equal(result.length, 1);
  assert.equal(result[0].name, "Södra Sunderbyn");
});

test("short queries and missing results are explicit", () => {
  assert.equal(resolvePlaceSearch(records, "s").status, "idle");
  assert.equal(resolvePlaceSearch(records, "Atlantis").status, "no_results");
});

test("invalid WGS84 coordinates and conflicting municipality names fail closed", () => {
  assert.throws(() => searchPlaceNames([{ ...records[0], longitude: 400 }], "Sund"), /WGS84/);
  assert.throws(() => listPlaceMunicipalities([
    records[0],
    { ...records[0], municipalityName: "Fel kommun" }
  ]), /conflicting municipality names/);
});

test("invalid municipality codes and missing coordinates are rejected", () => {
  assert.throws(() => searchPlaceNames([{ ...records[0], municipalityCode: "258" }], "Sund"), /four-digit/);
  assert.throws(() => searchPlaceNames([{ ...records[0], longitude: null }], "Sund"), /coordinates are required/);
});

test("municipality ambiguity is detected even beyond the displayed result limit", () => {
  const crowded = [
    ...Array.from({ length: 12 }, (_, index) => ({
      ...records[0],
      longitude: 22 + index / 1000
    })),
    records[2]
  ];
  const result = resolvePlaceSearch(crowded, "Sunderbyn");
  assert.equal(result.status, "choose_municipality");
  assert.equal(result.results.length, 12);
  assert.deepEqual(new Set(result.municipalities.map(item => item.code)), new Set(["2580", "2480"]));
});

test("place option labels expose municipality and source detail type", () => {
  assert.equal(formatPlaceOption(records[0]), "Sunderbyn · Luleå · TRAKTTX");
});
