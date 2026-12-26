begin;

-- Keep the printed 2.0 kg overlap explicit. Neither Table 1 nor Table 2
-- is selected automatically at exactly 2,000 g until the breeder clarifies it.
update public.requirement_profiles rp
set scope = rp.scope || jsonb_build_object(
      'blocked_market_weight_g_values', jsonb_build_array(2000),
      'market_weight_boundary_policy', 'exact_2000g_blocked_due_to_source_table_overlap'
    ),
    source_selection_note = concat_ws(' ', nullif(rp.source_selection_note, ''),
      'Exactly 2,000 g is blocked because the source introduction and printed table captions overlap at this boundary.')
from public.source_versions sv
join public.source_documents sd using (source_document_id)
where sv.source_version_id = rp.source_version_id
  and sd.source_id in ('ROSS_NUTRITION_2022', 'ARBOR_ACRES_NUTRITION_2022');

-- Explicit official product-page mappings. These are separate strain-profile
-- versions backed by the breeder-linked generic broiler numeric table, not
-- silent genetic aliases or parent-stock substitutions.
create temporary table _strain_clone_targets (
  old_profile_id uuid not null,
  new_strain_id text not null,
  mapping_note text not null
) on commit drop;

insert into _strain_clone_targets (old_profile_id, new_strain_id, mapping_note)
select rp.requirement_profile_id, target.new_strain_id, target.mapping_note
from public.requirement_profiles rp
join public.strain_profile_versions old_spv
  on old_spv.profile_version_id = rp.profile_version_id
join public.source_versions sv
  on sv.source_version_id = rp.source_version_id
join public.source_documents sd
  on sd.source_document_id = sv.source_document_id
cross join (values
  ('ROSS_BROILER_2022',
   'Generic Ross Broiler 2022 numeric tables; the source itself is the generic Ross broiler specification.'),
  ('ROSS_308',
   'Aviagen official Ross 308 Broiler product page lists Broiler Nutrition Specifications; the linked numeric table remains the generic Ross 2022 document, with its three as-hatched live-weight bands.'),
  ('ROSS_708',
   'Aviagen official Ross 708 Broiler product page lists Broiler Nutrition Specifications; the linked numeric table remains the generic Ross 2022 document, with its three as-hatched live-weight bands.')
) as target(new_strain_id, mapping_note)
where sd.source_id = 'ROSS_NUTRITION_2022'
  and old_spv.strain_profile_id = 'ROSS_308_AP'
  and not exists (
    select 1 from public.strain_profile_versions existing
    where existing.strain_profile_id = target.new_strain_id
      and existing.source_version_id = sv.source_version_id
      and existing.version_label = sv.version_label
  );

insert into _strain_clone_targets (old_profile_id, new_strain_id, mapping_note)
select rp.requirement_profile_id, 'ARBOR_ACRES_PLUS_S',
       'Aviagen official Arbor Acres Plus page groups Arbor Acres Plus S / Arbor Acres Plus Broiler and lists Broiler Nutrition Specifications; numeric values remain the linked Arbor Acres 2022 broiler tables.'
from public.requirement_profiles rp
join public.strain_profile_versions old_spv
  on old_spv.profile_version_id = rp.profile_version_id
join public.source_versions sv
  on sv.source_version_id = rp.source_version_id
join public.source_documents sd
  on sd.source_document_id = sv.source_document_id
where sd.source_id = 'ARBOR_ACRES_NUTRITION_2022'
  and old_spv.strain_profile_id = 'ARBOR_ACRES_PLUS'
  and not exists (
    select 1 from public.strain_profile_versions existing
    where existing.strain_profile_id = 'ARBOR_ACRES_PLUS_S'
      and existing.source_version_id = sv.source_version_id
      and existing.version_label = sv.version_label
  );

create temporary table _strain_version_clone_map (
  new_strain_id text primary key,
  new_profile_version_id uuid not null,
  source_version_id uuid not null,
  version_label text not null,
  sex_basis text not null,
  start_day integer,
  end_day integer,
  payload jsonb not null
) on commit drop;

insert into _strain_version_clone_map
select
  t.new_strain_id,
  gen_random_uuid(),
  old_spv.source_version_id,
  old_spv.version_label,
  old_spv.sex_basis,
  old_spv.start_day,
  old_spv.end_day,
  old_spv.payload || jsonb_build_object(
    'source_selection_note', t.mapping_note,
    'source_mapping_type', 'official_product_page_linked_numeric_specification'
  )
from _strain_clone_targets t
join public.requirement_profiles old_rp
  on old_rp.requirement_profile_id = t.old_profile_id
join public.strain_profile_versions old_spv
  on old_spv.profile_version_id = old_rp.profile_version_id
group by t.new_strain_id, old_spv.source_version_id, old_spv.version_label,
  old_spv.sex_basis, old_spv.start_day, old_spv.end_day, old_spv.payload, t.mapping_note;

insert into public.strain_profile_versions (
  profile_version_id, strain_profile_id, source_version_id, version_label,
  sex_basis, start_day, end_day, approval_status, payload
)
select
  vm.new_profile_version_id, vm.new_strain_id, vm.source_version_id,
  vm.version_label, vm.sex_basis, vm.start_day, vm.end_day, 'draft', vm.payload
from _strain_version_clone_map vm;

create temporary table _requirement_profile_clone_map (
  old_profile_id uuid not null,
  new_profile_id uuid not null,
  new_strain_id text not null,
  new_profile_version_id uuid not null,
  mapping_note text not null
) on commit drop;

insert into _requirement_profile_clone_map
select
  t.old_profile_id,
  gen_random_uuid(),
  t.new_strain_id,
  vm.new_profile_version_id,
  t.mapping_note
from _strain_clone_targets t
join public.requirement_profiles old_rp
  on old_rp.requirement_profile_id = t.old_profile_id
join _strain_version_clone_map vm
  on vm.new_strain_id = t.new_strain_id;

insert into public.requirement_profiles (
  requirement_profile_id, profile_version_id, source_version_id,
  evidence_class, policy_label, approval_status, scope,
  market_weight_min_g, market_weight_max_g, market_class, priority,
  source_selection_note
)
select
  pm.new_profile_id,
  pm.new_profile_version_id,
  old_rp.source_version_id,
  old_rp.evidence_class,
  old_rp.policy_label || ' · ' || pm.new_strain_id,
  'draft',
  old_rp.scope || jsonb_build_object(
    'strain_profile_id', pm.new_strain_id,
    'blocked_market_weight_g_values', jsonb_build_array(2000),
    'market_weight_boundary_policy', 'exact_2000g_blocked_due_to_source_table_overlap',
    'official_product_mapping', pm.mapping_note
  ),
  old_rp.market_weight_min_g,
  old_rp.market_weight_max_g,
  old_rp.market_class,
  old_rp.priority,
  concat_ws(' ', nullif(old_rp.source_selection_note, ''), pm.mapping_note,
    'Exactly 2,000 g is blocked because the source tables overlap at that target live weight.')
from _requirement_profile_clone_map pm
join public.requirement_profiles old_rp
  on old_rp.requirement_profile_id = pm.old_profile_id;

insert into public.requirement_values (
  requirement_profile_id, nutrient_id, age_day_min, age_day_max,
  bw_g_min, bw_g_max, lower_value, target_value, upper_value,
  unit, basis, digestibility_system, energy_system, source_locator,
  phase_code, constraint_role, ratio_energy_nutrient_id,
  ratio_numerator_unit, ratio_denominator_unit, source_version_id
)
select
  pm.new_profile_id, rv.nutrient_id, rv.age_day_min, rv.age_day_max,
  rv.bw_g_min, rv.bw_g_max, rv.lower_value, rv.target_value, rv.upper_value,
  rv.unit, rv.basis, rv.digestibility_system, rv.energy_system, rv.source_locator,
  rv.phase_code, rv.constraint_role, rv.ratio_energy_nutrient_id,
  rv.ratio_numerator_unit, rv.ratio_denominator_unit, rv.source_version_id
from _requirement_profile_clone_map pm
join public.requirement_values rv
  on rv.requirement_profile_id = pm.old_profile_id;

commit;
