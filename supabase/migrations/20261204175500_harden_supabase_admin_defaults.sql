-- v0.10.18: harden Supabase-managed object defaults, not only postgres-owned defaults.
-- Supabase migrations may create objects as supabase_admin; its default ACLs previously
-- granted broad client privileges to new public tables/functions.
alter default privileges for role supabase_admin in schema public
  revoke all privileges on tables from anon, authenticated;
alter default privileges for role supabase_admin in schema public
  grant all privileges on tables to service_role;

alter default privileges for role supabase_admin in schema public
  revoke all privileges on sequences from anon, authenticated;
alter default privileges for role supabase_admin in schema public
  grant all privileges on sequences to service_role;

alter default privileges for role supabase_admin in schema public
  revoke execute on functions from public, anon, authenticated;
