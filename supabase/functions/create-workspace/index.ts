import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { createClient } from "npm:@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Content-Type": "application/json",
  "Cache-Control": "no-store",
};

function json(status: number, body: Record<string, unknown>) {
  return new Response(JSON.stringify(body), { status, headers: corsHeaders });
}

Deno.serve(async (request: Request) => {
  if (request.method === "OPTIONS") return new Response("ok", { headers: corsHeaders });
  if (request.method !== "POST") return json(405, { error: "METHOD_NOT_ALLOWED" });

  const authorization = request.headers.get("Authorization") ?? "";
  const tokenMatch = authorization.match(/^Bearer\s+(.+)$/i);
  if (!tokenMatch) return json(401, { error: "AUTH_REQUIRED" });

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return json(400, { error: "INVALID_JSON" });
  }
  if (!body || typeof body !== "object" || Array.isArray(body)) {
    return json(400, { error: "INVALID_BODY" });
  }
  const rawName = (body as Record<string, unknown>).name;
  if (typeof rawName !== "string") return json(422, { error: "INVALID_WORKSPACE_NAME" });
  const name = rawName.trim();
  if (name.length < 2 || name.length > 120) {
    return json(422, { error: "WORKSPACE_NAME_LENGTH", min_length: 2, max_length: 120 });
  }

  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const anonKey = Deno.env.get("SUPABASE_ANON_KEY");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");
  if (!supabaseUrl || !anonKey || !serviceRoleKey) {
    return json(503, { error: "SERVER_CONFIGURATION_MISSING" });
  }

  const authClient = createClient(supabaseUrl, anonKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { data: userData, error: authError } = await authClient.auth.getUser(tokenMatch[1]);
  if (authError || !userData.user) return json(401, { error: "INVALID_SESSION" });

  const adminClient = createClient(supabaseUrl, serviceRoleKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const { data: tenantId, error: createError } = await adminClient.rpc("adineh_create_tenant", {
    p_user_id: userData.user.id,
    p_tenant_name: name,
  });
  if (createError || typeof tenantId !== "string") {
    // Keep database details out of the public response; the request ID can be correlated in function logs.
    console.error("create-workspace RPC failed", createError?.code ?? "unknown");
    return json(503, { error: "WORKSPACE_CREATION_FAILED" });
  }

  return json(201, { tenant_id: tenantId, tenant_name: name, role: "owner" });
});
