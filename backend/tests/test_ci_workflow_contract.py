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

    expected_jobs = {
        "archive-integrity",
        "backend",
        "frontend",
        "stage6-database-tests",
        "publish-engine-v1-1",
    }
    assert workflow["name"] == "Adineh CI"
    assert set(workflow["jobs"]) == expected_jobs
    assert workflow["jobs"]["backend"]["needs"] == "archive-integrity"
    assert workflow["jobs"]["frontend"]["needs"] == "archive-integrity"

    database_tests = workflow["jobs"]["stage6-database-tests"]
    assert database_tests["needs"] == ["archive-integrity", "backend", "frontend"]
    database_commands = "\n".join(
        step.get("run", "") for step in database_tests["steps"]
    )
    assert "supabase start" in database_commands
    assert "supabase db reset --local" in database_commands
    assert "supabase test db" in database_commands

    publisher = workflow["jobs"]["publish-engine-v1-1"]
    assert publisher["needs"] == ["archive-integrity", "backend", "frontend"]
    assert "github.event_name == 'push'" in publisher["if"]
    assert "[publish-engine-v1.1]" in publisher["if"]
    assert publisher["permissions"]["contents"] == "write"

    push_branches = workflow["on"]["push"]["branches"]
    assert "feature/v0.10-foundation" in push_branches
    assert "main" in push_branches
    assert "backend/vendor/**" in workflow["on"]["push"]["paths-ignore"]

    for job_name in expected_jobs:
        assert workflow["jobs"][job_name]["steps"], f"{job_name} must contain executable steps"
