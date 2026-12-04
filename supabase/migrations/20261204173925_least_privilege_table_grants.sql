-- v0.10.17: remove inherited table privileges that bypass RLS (TRUNCATE/MAINTAIN)
-- and restore only the minimum grants required by the explicit policies.
revoke all privileges on all tables in schema public from anon, authenticated;

grant usage on schema public to authenticated, service_role;

grant select on public.source_documents, public.source_versions, public.nutrient_definitions,
  public.strain_profiles, public.strain_profile_versions, public.requirement_profiles,
  public.requirement_values, public.ingredient_catalog, public.model_registry,
  public.model_parameters, public.engine_versions, public.tenants, public.tenant_memberships,
  public.ingredient_lots, public.ingredient_analyses, public.flocks, public.flock_observations,
  public.feed_mill_constraints, public.engine_runs, public.formula_candidates, public.formula_lines,
  public.audit_events, public.sync_operations, public.added_supplement_specs,
  public.ingredient_lot_prices, public.ration_drafts
to authenticated;

grant insert, update on public.ingredient_lots, public.flocks,
  public.feed_mill_constraints to authenticated;
grant insert on public.ingredient_analyses, public.flock_observations,
  public.ingredient_lot_prices to authenticated;

grant all privileges on all tables in schema public to service_role;

alter default privileges for role postgres in schema public
  revoke all privileges on tables from anon, authenticated;
alter default privileges for role postgres in schema public
  grant all privileges on tables to service_role;
