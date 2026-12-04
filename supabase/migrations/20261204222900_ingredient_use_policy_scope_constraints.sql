do $$
begin
  if not exists (select 1 from pg_constraint where conname='ingredient_use_policies_chicken_broiler_scope_check') then
    alter table public.ingredient_use_policies
      add constraint ingredient_use_policies_chicken_broiler_scope_check
      check (scope->>'species'='chicken' and scope->>'production_class'='broiler');
  end if;
  if not exists (select 1 from pg_constraint where conname='ingredient_use_policies_nonempty_scope_arrays_check') then
    alter table public.ingredient_use_policies
      add constraint ingredient_use_policies_nonempty_scope_arrays_check
      check (jsonb_array_length(scope->'strain_profile_ids')>0 and jsonb_array_length(scope->'sex_basis')>0);
  end if;
  if not exists (select 1 from pg_constraint where conname='ingredient_use_policies_integer_age_scope_check') then
    alter table public.ingredient_use_policies
      add constraint ingredient_use_policies_integer_age_scope_check
      check (
        (scope->>'age_day_min')::numeric=trunc((scope->>'age_day_min')::numeric)
        and (scope->>'age_day_max')::numeric=trunc((scope->>'age_day_max')::numeric)
      );
  end if;
  if not exists (select 1 from pg_constraint where conname='ingredient_use_policies_market_weight_scope_check') then
    alter table public.ingredient_use_policies
      add constraint ingredient_use_policies_market_weight_scope_check
      check (
        (not (scope ? 'target_market_weight_min_g')
          or (jsonb_typeof(scope->'target_market_weight_min_g')='number' and (scope->>'target_market_weight_min_g')::numeric>0))
        and
        (not (scope ? 'target_market_weight_max_g')
          or (jsonb_typeof(scope->'target_market_weight_max_g')='number' and (scope->>'target_market_weight_max_g')::numeric>0))
        and
        (not (scope ? 'target_market_weight_min_g') or not (scope ? 'target_market_weight_max_g')
          or (scope->>'target_market_weight_min_g')::numeric <= (scope->>'target_market_weight_max_g')::numeric)
      );
  end if;
end $$;
