import { createSearchHandler } from "../_shared/search-ortnamn-handler.mjs";

const env = {
  SUPABASE_URL: Deno.env.get("SUPABASE_URL"),
  SUPABASE_ANON_KEY: Deno.env.get("SUPABASE_ANON_KEY"),
  SUPABASE_SERVICE_ROLE_KEY: Deno.env.get("SUPABASE_SERVICE_ROLE_KEY"),
  ORTNAMN_ALLOWED_ORIGINS: Deno.env.get("ORTNAMN_ALLOWED_ORIGINS")
};

Deno.serve(createSearchHandler({ env }));
