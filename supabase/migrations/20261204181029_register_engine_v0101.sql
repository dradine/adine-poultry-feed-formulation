-- Register v0.10.1 only as automated-test-passed, not production/scientifically approved.
insert into public.engine_versions(engine_id,semantic_version,code_commit,approval_status,test_report_hash)
values
  ('ration_analysis','0.10.1','d170be0dd8ac210c206c59180e9c5004e0320811','test_passed','3ecfd2f0f8068890d422f72c8f4d0ed699fc3248a3cffb79b54d4a3219228402'),
  ('ration_lp','0.10.1','d170be0dd8ac210c206c59180e9c5004e0320811','test_passed','3ecfd2f0f8068890d422f72c8f4d0ed699fc3248a3cffb79b54d4a3219228402')
on conflict (engine_id,semantic_version) do nothing;

do $$
begin
  if not exists (
    select 1 from public.engine_versions
    where engine_id='ration_analysis' and semantic_version='0.10.1'
      and code_commit='d170be0dd8ac210c206c59180e9c5004e0320811' and approval_status='test_passed'
      and test_report_hash='3ecfd2f0f8068890d422f72c8f4d0ed699fc3248a3cffb79b54d4a3219228402'
  ) then raise exception 'ration_analysis v0.10.1 registry verification failed'; end if;
  if not exists (
    select 1 from public.engine_versions
    where engine_id='ration_lp' and semantic_version='0.10.1'
      and code_commit='d170be0dd8ac210c206c59180e9c5004e0320811' and approval_status='test_passed'
      and test_report_hash='3ecfd2f0f8068890d422f72c8f4d0ed699fc3248a3cffb79b54d4a3219228402'
  ) then raise exception 'ration_lp v0.10.1 registry verification failed'; end if;
end $$;
