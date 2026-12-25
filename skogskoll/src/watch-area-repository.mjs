import { toDatabaseArea } from "./watch-area-preview.mjs";

function unwrap(result) {
  if (result?.error) throw result.error;
  return result?.data;
}

function fromDatabaseArea(row) {
  if (!row || typeof row.id !== "string" || !row.geom) {
    throw new TypeError("Invalid watch-area row returned by Supabase.");
  }
  if (row.radius_m != null) {
    if (row.geom.type !== "Point") throw new TypeError("Radius watch area must use a Point geometry.");
    return { id: row.id, name: row.name, type: "radius", center: row.geom.coordinates, radiusM: row.radius_m, enabled: row.enabled, createdAt: row.created_at, updatedAt: row.updated_at };
  }
  if (!["Polygon", "MultiPolygon"].includes(row.geom.type)) throw new TypeError("Polygon watch area has an unsupported geometry.");
  return { id: row.id, name: row.name, type: "polygon", geometry: row.geom, enabled: row.enabled, createdAt: row.created_at, updatedAt: row.updated_at };
}

export function createWatchAreaRepository(client) {
  if (!client?.auth?.getUser || !client?.from) throw new TypeError("A Supabase client is required.");
  async function requireUser() {
    const { data, error } = await client.auth.getUser();
    if (error) throw error;
    if (!data?.user?.id) throw new Error("Authentication required.");
    return data.user.id;
  }
  return {
    async list(expectedUserId) {
      const userId = await requireUser();
      if (expectedUserId !== undefined && expectedUserId !== userId) throw new Error("Session changed.");
      let query = client.from("watch_areas").select("id,name,geom,radius_m,enabled,created_at,updated_at");
      if (expectedUserId !== undefined) query = query.eq("user_id", userId);
      const result = await query.order("created_at", { ascending: false });
      return unwrap(result).map(fromDatabaseArea);
    },
    async create(area) {
      const userId = await requireUser();
      const payload = toDatabaseArea(area, userId);
      const result = await client.from("watch_areas").insert(payload).select("id,name,geom,radius_m,enabled,created_at,updated_at").single();
      return fromDatabaseArea(unwrap(result));
    },
    async update(id, area) {
      if (!id) throw new TypeError("Watch-area id is required.");
      const userId = await requireUser();
      const payload = toDatabaseArea(area, userId);
      // An ordinary editor omits enabled; do not overwrite a newer paused/active state.
      if (typeof area.enabled !== "boolean") delete payload.enabled;
      const result = await client.from("watch_areas").update(payload).eq("id", id).select("id,name,geom,radius_m,enabled,created_at,updated_at").single();
      return fromDatabaseArea(unwrap(result));
    },
    async setEnabled(id, enabled, expectedUserId) {
      if (typeof id !== "string" || !id.trim() || typeof enabled !== "boolean" ||
          typeof expectedUserId !== "string" || !expectedUserId.trim()) throw new TypeError("Watch-area id, boolean status and expected owner are required.");
      const userId = await requireUser();
      if (userId !== expectedUserId) throw new Error("Session changed.");
      const result = await client.from("watch_areas").update({ enabled }).eq("id", id).eq("user_id", userId)
        .select("id,user_id,name,geom,radius_m,enabled,created_at,updated_at").single();
      const row = unwrap(result);
      if (row?.id !== id || row?.user_id !== userId || row?.enabled !== enabled) throw new Error("Watch-area status could not be confirmed.");
      return fromDatabaseArea(row);
    },
    async remove(id) {
      if (!id) throw new TypeError("Watch-area id is required.");
      await requireUser();
      const result = await client.from("watch_areas").delete().eq("id", id);
      unwrap(result);
    }
  };
}

export { fromDatabaseArea };
