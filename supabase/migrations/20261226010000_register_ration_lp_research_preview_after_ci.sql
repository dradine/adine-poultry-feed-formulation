-- Register only the tested research-preview engine identity.
-- This does not approve any scientific source, ingredient profile, use policy, or production run.
-- Test evidence: docs/CI_TEST_REPORT_RATION_BUILDER_PR71_2026-12-26.md
-- SHA-256: 12be4df590cf5301e60a82065a8dff377ecd44ad968921f0389cb3d50461dc6b

INSERT INTO public.engine_versions (
    engine_id,
    semantic_version,
    code_commit,
    approval_status,
    test_report_hash
)
VALUES (
    'ration_lp_research_preview',
    '0.10.2',
    '47d6cef5107803254ed7d49acfbde7708c02f6b1',
    'test_passed',
    '12be4df590cf5301e60a82065a8dff377ecd44ad968921f0389cb3d50461dc6b'
)
ON CONFLICT (engine_id, semantic_version) DO NOTHING;
