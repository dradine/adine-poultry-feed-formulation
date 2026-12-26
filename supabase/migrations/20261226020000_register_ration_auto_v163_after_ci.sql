-- Register only the tested automatic formulation engine identity.
-- This is a software CI gate, not scientific source approval or production release.
-- Test evidence: backend/docs/CI_TEST_REPORT_AUTO_FORMULATION_2026-12-26_FA.md
-- SHA-256: c2821e847918283f466c7d1d8570633f5c1347707578618ec06ac271b38f3fda

INSERT INTO public.engine_versions (
    engine_id,
    semantic_version,
    code_commit,
    approval_status,
    test_report_hash
)
VALUES (
    'ration_auto_v163',
    '1.6.3+auto.1',
    'bb00b46fd738ad7afdfe4b581d06b3a7a8ae0af2',
    'test_passed',
    'c2821e847918283f466c7d1d8570633f5c1347707578618ec06ac271b38f3fda'
)
ON CONFLICT (engine_id, semantic_version) DO NOTHING;
