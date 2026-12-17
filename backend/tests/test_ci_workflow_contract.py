from pathlib import Path

import yaml


class UniqueKeyLoader(yaml.BaseLoader):
    """YAML loader that rejects duplicate keys instead of silently overwriting them."""


def _construct_unique_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"duplicate key {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


def test_github_actions_workflow_has_unique_jobs_and_required_gates():
    workflow_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml"
    workflow = yaml.load(workflow_path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)

    assert workflow["name"] == "Adineh CI"
    assert set(workflow["jobs"]) == {"archive-integrity", "backend", "frontend", "publish-engine-v1-1"}
    assert workflow["jobs"]["backend"]["needs"] == "archive-integrity"
    assert workflow["jobs"]["frontend"]["needs"] == "archive-integrity"
    publisher = workflow["jobs"]["publish-engine-v1-1"]
    assert publisher["needs"] == ["archive-integrity", "backend", "frontend"]
    assert "github.event_name == 'push'" in publisher["if"]
    assert "[publish-engine-v1.1]" in publisher["if"]
    assert publisher["permissions"]["contents"] == "write"

    push_branches = workflow["on"]["push"]["branches"]
    assert "feature/v0.10-foundation" in push_branches
    assert "main" in push_branches
    assert "backend/vendor/**" in workflow["on"]["push"]["paths-ignore"]

    for job_name in ("archive-integrity", "backend", "frontend", "publish-engine-v1-1"):
        assert workflow["jobs"][job_name]["steps"], f"{job_name} must contain executable steps"



def test_stage8_database_workflow_covers_inventory_backend_and_engine_changes():
    workflow_path = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "stage8-inventory-db.yml"
    workflow = yaml.load(workflow_path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)

    required = {
        "backend/src/adineh/database.py",
        "backend/src/adineh/main.py",
        "backend/src/adineh/schemas.py",
        "backend/tests/test_stage8_**.py",
        "backend/scripts/stage8_inventory_race_test.sh",
        "backend/scripts/stage8_local_backup_restore_test.sh",
        "backend/tests/test_ci_workflow_contract.py",
        "backend/tests/fixtures/ross308_iran_zinc_2024_price_scenario_1405-09-24.csv",
        "backend/src/adineh_v163/stock_projection.py",
        "backend/src/adineh_v163/procurement.py",
        "backend/src/adineh_v163/mixing_sheet.py",
        "backend/tests/v1_6_3/test_v163_v15_workbench_mixing_robust_sensitivity.py",
        "backend/vendor/adineh_v163/package/core_engine/src/adineh/stock_projection.py",
        "backend/vendor/adineh_v163/package/core_engine/src/adineh/procurement.py",
    }
    assert required.issubset(set(workflow["on"]["push"]["paths"]))
    assert required.issubset(set(workflow["on"]["pull_request"]["paths"]))
    assert {"feature/v0.10-foundation", "feature/**", "integration/**"}.issubset(
        set(workflow["on"]["pull_request"]["branches"])
    )
    # Each GitHub-hosted job has an isolated runner; a shared concurrency group
    # would cancel the pending push or PR database replay unnecessarily.
    assert "concurrency" not in workflow
    assert "supabase db reset --local" in str(workflow["jobs"]["local-supabase"]["steps"])
    assert "supabase test db" in str(workflow["jobs"]["local-supabase"]["steps"])
    assert "stage8_inventory_race_test.sh" in str(workflow["jobs"]["local-supabase"]["steps"])
    assert "bash -n backend/scripts/stage8_inventory_race_test.sh" in str(workflow["jobs"]["local-supabase"]["steps"])
    assert "bash -n backend/scripts/stage8_local_backup_restore_test.sh" in str(workflow["jobs"]["local-supabase"]["steps"])
    assert "stage8_local_backup_restore_test.sh" in str(workflow["jobs"]["local-supabase"]["steps"])
    assert "Install PostgreSQL client" in str(workflow["jobs"]["local-supabase"]["steps"])
