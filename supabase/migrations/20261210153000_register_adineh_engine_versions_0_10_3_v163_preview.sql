-- Register only CI-tested engine builds. This is not production approval.
-- Code commit: 141c526f84ad6f7cd67dde0affddd8e84df8cd11
-- SHA-256 of GitHub Actions integration-evidence artifact:
-- 9af84f32994ef4596e411daeafe6d96386029f82f7f0589721a8c048c148175f

begin;

insert into public.engine_versions (
    engine_id,
    semantic_version,
    code_commit,
    approval_status,
    test_report_hash
)
values
    (
        'ration_lp',
        '0.10.3',
        '141c526f84ad6f7cd67dde0affddd8e84df8cd11',
        'test_passed',
        '9af84f32994ef4596e411daeafe6d96386029f82f7f0589721a8c048c148175f'
    ),
    (
        'ration_analysis',
        '0.10.3',
        '141c526f84ad6f7cd67dde0affddd8e84df8cd11',
        'test_passed',
        '9af84f32994ef4596e411daeafe6d96386029f82f7f0589721a8c048c148175f'
    ),
    (
        'ration_lp_v163_preview',
        '1.6.3+adapter.1',
        '141c526f84ad6f7cd67dde0affddd8e84df8cd11',
        'test_passed',
        '9af84f32994ef4596e411daeafe6d96386029f82f7f0589721a8c048c148175f'
    )
on conflict (engine_id, semantic_version)
do update set
    code_commit = excluded.code_commit,
    test_report_hash = excluded.test_report_hash,
    approval_status = case
        when public.engine_versions.approval_status = 'approved'
            then public.engine_versions.approval_status
        when public.engine_versions.approval_status in ('blocked', 'retired')
            then public.engine_versions.approval_status
        else 'test_passed'
    end;

commit;
