-- Stage 7 manual workbench API gates.
-- This is an automated-test gate only; it is not scientific or production approval.
-- Evidence report SHA-256:
-- 6a5d72a0b57dd18dc4b9d683c6e6147c6cfb934f719d62f0aca1c8b342ef25ec
-- Tested code commit: 8a0db2da6530beb0334c39d199c77cf91c70486d
-- CI run: 49663413302 (Adineh CI #2638)

update public.engine_versions
set
  code_commit = '8a0db2da6530beb0334c39d199c77cf91c70486d',
  test_report_hash = '6a5d72a0b57dd18dc4b9d683c6e6147c6cfb934f719d62f0aca1c8b342ef25ec',
  approval_status = 'test_passed'
where engine_id in ('ration_analysis', 'ration_lp')
  and semantic_version = '0.10.3'
  and approval_status in ('blocked', 'test_passed');

do $$
begin
  if exists (
    select 1
    from (values ('ration_analysis'), ('ration_lp')) as required(engine_id)
    where not exists (
      select 1
      from public.engine_versions e
      where e.engine_id = required.engine_id
        and e.semantic_version = '0.10.3'
        and e.code_commit = '8a0db2da6530beb0334c39d199c77cf91c70486d'
        and e.test_report_hash = '6a5d72a0b57dd18dc4b9d683c6e6147c6cfb934f719d62f0aca1c8b342ef25ec'
        and e.approval_status in ('test_passed', 'approved')
    )
  ) then
    raise exception 'Stage 7 engine test gate verification failed; manual analysis and LP candidate APIs remain blocked';
  end if;
end $$;
