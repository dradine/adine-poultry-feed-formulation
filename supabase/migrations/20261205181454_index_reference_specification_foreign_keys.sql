-- Add indexes for foreign keys flagged by the live Supabase Performance Advisor.
-- These are lookup/delete/update support indexes; no data or policy semantics change.

create index if not exists ingredient_quality_marker_reference_values_source_version_id_idx
  on public.ingredient_quality_marker_reference_values (source_version_id);

create index if not exists ingredient_specification_limits_ingredient_id_idx
  on public.ingredient_specification_limits (ingredient_id);

create index if not exists ingredient_specification_limits_marker_id_idx
  on public.ingredient_specification_limits (marker_id);

create index if not exists ingredient_specification_limits_nutrient_id_idx
  on public.ingredient_specification_limits (nutrient_id);

create index if not exists ingredient_specification_limits_source_version_id_idx
  on public.ingredient_specification_limits (source_version_id);
