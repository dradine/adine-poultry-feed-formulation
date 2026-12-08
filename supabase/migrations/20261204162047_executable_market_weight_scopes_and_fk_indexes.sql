-- v0.10.13: make breeder target-market-weight bands executable and cover FK indexes.
update public.requirement_profiles rp
set market_weight_min_g=0, market_weight_max_g=2000
from public.strain_profile_versions spv
where spv.profile_version_id=rp.profile_version_id
  and spv.strain_profile_id in ('ROSS_308_AP','ARBOR_ACRES_PLUS')
  and rp.policy_label like '%Table 1';

update public.requirement_profiles rp
set market_weight_min_g=2001, market_weight_max_g=3500
from public.strain_profile_versions spv
where spv.profile_version_id=rp.profile_version_id
  and spv.strain_profile_id in ('ROSS_308_AP','ARBOR_ACRES_PLUS')
  and rp.policy_label like '%Table 2';

update public.requirement_profiles rp
set market_weight_min_g=3501, market_weight_max_g=null
from public.strain_profile_versions spv
where spv.profile_version_id=rp.profile_version_id
  and spv.strain_profile_id in ('ROSS_308_AP','ARBOR_ACRES_PLUS')
  and rp.policy_label like '%Table 3';

update public.requirement_profiles rp
set market_weight_min_g=1800, market_weight_max_g=2200
from public.strain_profile_versions spv
where spv.profile_version_id=rp.profile_version_id
  and spv.strain_profile_id='HUBBARD_EFFICIENCY_PLUS'
  and rp.policy_label like '%1.8-2.2kg';

update public.requirement_profiles rp
set market_weight_min_g=2201, market_weight_max_g=3000
from public.strain_profile_versions spv
where spv.profile_version_id=rp.profile_version_id
  and spv.strain_profile_id='HUBBARD_EFFICIENCY_PLUS'
  and rp.policy_label like '%2.2-3.0kg';

create index if not exists ingredient_analyses_created_by_idx on public.ingredient_analyses(created_by);
create index if not exists ingredient_analyses_reviewed_by_idx on public.ingredient_analyses(reviewed_by);
create index if not exists ingredient_analyses_supersedes_analysis_idx on public.ingredient_analyses(supersedes_analysis_id);
create index if not exists ingredient_lots_verified_by_idx on public.ingredient_lots(verified_by);
