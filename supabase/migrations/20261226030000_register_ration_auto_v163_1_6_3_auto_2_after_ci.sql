-- Register only the tested auto-formulation engine implementation.
-- This does not approve any breeder source, ingredient reference, variant, policy, lot, assay or production run.
-- CI report: backend/docs/CI_TEST_REPORT_AUTO_FORMULATION_1_6_3_AUTO_2_2026-12-26_FA.md
-- Report SHA-256: 72ba241b55deeba69871d86560782080a98928545036909c27c87acd59d4a610

INSERT INTO public.engine_versions (
    engine_id,
    semantic_version,
    code_commit,
    approval_status,
    test_report_hash
)
VALUES (
    'ration_auto_v163',
    '1.6.3+auto.2',
    '255c6d647a1cbae796649e82b04a978ae65f42bd',
    'test_passed',
    '72ba241b55deeba69871d86560782080a98928545036909c27c87acd59d4a610'
)
ON CONFLICT (engine_id, semantic_version) DO NOTHING;
