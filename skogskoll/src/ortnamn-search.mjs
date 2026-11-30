const DEFAULT_LIMIT = 12;

export function normalizePlaceSearchText(value) {
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLocaleLowerCase("sv-SE")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim();
}

function validateRecord(record) {
  if (!record || typeof record !== "object") {
    throw new TypeError("Place record must be an object.");
  }
  for (const field of ["municipalityCode", "municipalityName", "name", "detailType"]) {
    if (typeof record[field] !== "string" || !record[field].trim()) {
      throw new TypeError(`Place record requires ${field}.`);
    }
  }
  if (!/^\d{4}$/.test(record.municipalityCode.trim())) {
    throw new TypeError("Municipality code must be a four-digit string.");
  }
  if (record.longitude == null || record.longitude === "" || record.latitude == null || record.latitude === "") {
    throw new TypeError("Place coordinates are required in WGS84 longitude/latitude.");
  }
  const longitude = Number(record.longitude);
  const latitude = Number(record.latitude);
  if (!Number.isFinite(longitude) || longitude < -180 || longitude > 180 ||
      !Number.isFinite(latitude) || latitude < -90 || latitude > 90) {
    throw new TypeError("Place coordinates must be WGS84 longitude/latitude.");
  }
  return {
    ...record,
    municipalityCode: record.municipalityCode.trim(),
    municipalityName: record.municipalityName.trim(),
    name: record.name.trim(),
    detailType: record.detailType.trim(),
    longitude,
    latitude,
    normalizedName: normalizePlaceSearchText(record.name)
  };
}

function prepareRecords(records) {
  if (!Array.isArray(records)) throw new TypeError("Place records must be an array.");
  return records.map(validateRecord);
}

export function listPlaceMunicipalities(records) {
  const municipalities = new Map();
  for (const record of prepareRecords(records)) {
    const existing = municipalities.get(record.municipalityCode);
    if (existing && existing.name !== record.municipalityName) {
      throw new TypeError("A municipality code maps to conflicting municipality names.");
    }
    municipalities.set(record.municipalityCode, {
      code: record.municipalityCode,
      name: record.municipalityName
    });
  }
  return [...municipalities.values()].sort((a, b) =>
    a.name.localeCompare(b.name, "sv")
  );
}

export function searchPlaceNames(records, query, {
  municipalityCode = null,
  limit = DEFAULT_LIMIT
} = {}) {
  const normalizedQuery = normalizePlaceSearchText(query);
  if (normalizedQuery.length < 2) return [];
  const prepared = prepareRecords(records);
  const filtered = prepared.filter(record =>
    (!municipalityCode || record.municipalityCode === String(municipalityCode)) &&
    record.normalizedName.includes(normalizedQuery)
  );
  filtered.sort((a, b) => {
    const aExact = a.normalizedName === normalizedQuery ? 0 : 1;
    const bExact = b.normalizedName === normalizedQuery ? 0 : 1;
    if (aExact !== bExact) return aExact - bExact;
    const aPrefix = a.normalizedName.startsWith(normalizedQuery) ? 0 : 1;
    const bPrefix = b.normalizedName.startsWith(normalizedQuery) ? 0 : 1;
    if (aPrefix !== bPrefix) return aPrefix - bPrefix;
    return a.name.localeCompare(b.name, "sv") ||
      a.municipalityName.localeCompare(b.municipalityName, "sv") ||
      a.detailType.localeCompare(b.detailType, "sv") ||
      a.latitude - b.latitude ||
      a.longitude - b.longitude;
  });
  const safeLimit = Number.isInteger(limit) && limit > 0 ? limit : DEFAULT_LIMIT;
  return filtered.slice(0, safeLimit).map(({ normalizedName, ...record }) => record);
}

/**
 * Resolves the next interaction step without silently choosing among duplicates.
 * municipalityCode should be supplied after the user has selected a municipality.
 */
export function resolvePlaceSearch(records, query, { municipalityCode = null, limit = DEFAULT_LIMIT } = {}) {
  const normalizedQuery = normalizePlaceSearchText(query);
  if (normalizedQuery.length < 2) {
    return { status: "idle", results: [], municipalities: [] };
  }

  const allResults = searchPlaceNames(records, query, {
    municipalityCode,
    limit: Number.MAX_SAFE_INTEGER
  });
  if (!allResults.length) {
    return { status: "no_results", results: [], municipalities: [] };
  }

  const safeLimit = Number.isInteger(limit) && limit > 0 ? limit : DEFAULT_LIMIT;
  const results = allResults.slice(0, safeLimit);
  const municipalities = [...new Map(allResults.map(record => [
    record.municipalityCode,
    { code: record.municipalityCode, name: record.municipalityName }
  ])).values()].sort((a, b) => a.name.localeCompare(b.name, "sv"));

  if (!municipalityCode && municipalities.length > 1) {
    return { status: "choose_municipality", results, municipalities };
  }
  if (allResults.length > 1) {
    return { status: "choose_place", results, municipalities };
  }
  return {
    status: "ready",
    results,
    municipalities,
    selected: {
      ...results[0],
      coordinateSemantics: "cartographic_label_position"
    }
  };
}

export function formatPlaceOption(record) {
  const parts = [record.name, record.municipalityName, record.detailType].filter(Boolean);
  return parts.join(" · ");
}
