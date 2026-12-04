-- Register v0.10.2 only as automated-test-passed, not production/scientifically approved.
insert into public.engine_versions(engine_id,semantic_version,code_commit,approval_status,test_report_hash)
values
  ('ration_analysis','0.10.2','1402b2316772ae3bd4147d16ada014417dc96125','test_passed','f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697'),
  ('ration_lp','0.10.2','1402b2316772ae3bd4147d16ada014417dc96125','test_passed','f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697')
on conflict (engine_id,semantic_version) do nothing;

do $$
begin
  if not exists (
    select 1 from public.engine_versions
    where engine_id='ration_analysis' and semantic_version='0.10.2'
      and code_commit='1402b2316772ae3bd4147d16ada014417dc96125' and approval_status='test_passed'
      and test_report_hash='f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697'
  ) then raise exception 'ration_analysis v0.10.2 registry verification failed'; end if;
  if not exists (
    select 1 from public.engine_versions
    where engine_id='ration_lp' and semantic_version='0.10.2'
      and code_commit='1402b2316772ae3bd4147d16ada014417dc96125' and approval_status='test_passed'
      and test_report_hash='f199264918566747866e0bab17a811ef58a4325c5e7c840a5776307d07325697'
  ) then raise exception 'ration_lp v0.10.2 registry verification failed'; end if;
end $$;
