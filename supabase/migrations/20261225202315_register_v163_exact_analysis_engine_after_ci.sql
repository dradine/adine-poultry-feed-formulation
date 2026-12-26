-- Register the v1.6.3 exact-formula analysis persistence identity.
-- The exact application code at f1ecb3ad5f0510a9418e769075eac5419d6299ff
-- passed Adineh CI (run 51815864391), v1.6.3 vendor CI (run 51815864411),
-- and Stage 8 database verification (run 51815864396).
-- Evidence artifact SHA-256: cd21938ef401b32a77ca8cc8514ada648c09f871e8f57812c980e1644495ad42
-- This is a software release gate only. It does NOT approve scientific sources,
-- requirement profiles, ingredient composition, candidate outputs, or production use.

insert into public.engine_versions (
    engine_id,
    semantic_version,
    code_commit,
    approval_status,
    test_report_hash
)
values (
    'manual_formula_analysis_v163',
    '0.10.2',
    'f1ecb3ad5f0510a9418e769075eac5419d6299ff',
    'test_passed',
    'cd21938ef401b32a77ca8cc8514ada648c09f871e8f57812c980e1644495ad42'
)
-- Never overwrite an existing approval decision (especially blocked/rejected/retired).
-- Existing rows require their own explicit review workflow; this migration only seeds
-- the CI-passed software identity when it does not exist yet.
on conflict (engine_id, semantic_version) do nothing;
