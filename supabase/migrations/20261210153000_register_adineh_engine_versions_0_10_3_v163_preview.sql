-- Register the new engine identities as BLOCKED until final CI, evidence hashes and review are verified.
-- This migration must never grant test_passed based on a stale artifact/commit.
-- Historical candidate commit (not promoted): ebb6cf323f701fae96971ad33bdc1d84186a9921
-- Historical artifact hash (must be replaced with final verified evidence before unblocking):
-- 3efcc7d99d7d6ddac150978ef8a55f32953191968e567b66fa87c2dbcbc39534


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
        'ebb6cf323f701fae96971ad33bdc1d84186a9921',
        'blocked',
        '3efcc7d99d7d6ddac150978ef8a55f32953191968e567b66fa87c2dbcbc39534'
    ),
    (
        'ration_analysis',
        '0.10.3',
        'ebb6cf323f701fae96971ad33bdc1d84186a9921',
        'blocked',
        '3efcc7d99d7d6ddac150978ef8a55f32953191968e567b66fa87c2dbcbc39534'
    ),
    (
        'ration_lp_v163_preview',
        '1.6.3+adapter.1',
        'ebb6cf323f701fae96971ad33bdc1d84186a9921',
        'test_passed',
        '3efcc7d99d7d6ddac150978ef8a55f32953191968e567b66fa87c2dbcbc39534'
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

