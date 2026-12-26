from pathlib import Path


BACKEND = Path(__file__).resolve().parents[1]


def test_production_container_uses_python_and_hashed_runtime_lock():
    dockerfile = (BACKEND / "Dockerfile").read_text(encoding="utf-8")
    assert "FROM python:3.11-slim-bookworm" in dockerfile
    assert "public.ecr.aws" not in dockerfile
    assert "requirements-prod.lock" in dockerfile
    assert "--require-hashes" in dockerfile
    assert 'pip==26.3' in dockerfile
    assert "requirements.txt" not in dockerfile


def test_production_lock_excludes_development_tooling():
    lock = (BACKEND / "requirements-prod.lock").read_text(encoding="utf-8").lower()
    for package in ("pip-audit==", "pytest==", "pytest-cov==", "ruff==", "pglast==", "httpx2=="):
        assert package not in lock
