import textwrap
from pathlib import Path

import pytest

from agent_architect.skills import load_skills_library


@pytest.fixture
def skills_dir(tmp_path):
    (tmp_path / "manifest.yaml").write_text(
        textwrap.dedent(
            """
            version: "1.0.0"
            domains:
              - api.yaml
            """
        ).strip()
    )
    (tmp_path / "api.yaml").write_text(
        textwrap.dedent(
            """
            domain: "API Design"
            practices:
              - id: "api-001"
                name: "Versioning"
                domain: "API Design"
                severity: "MAJOR"
                criteria: "Endpoints must include /v1/ or /v2/ in the path."
                applies_to: ["GITLAB_PR"]
            """
        ).strip()
    )
    return tmp_path


def test_loads_version_and_practices(skills_dir):
    lib = load_skills_library(skills_dir)
    assert lib.version == "1.0.0"
    assert len(lib.practices) == 1
    p = lib.practices[0]
    assert p.id == "api-001"
    assert p.severity == "MAJOR"
    assert p.applies_to == ("GITLAB_PR",)


def test_by_domain_filters(skills_dir):
    lib = load_skills_library(skills_dir)
    assert len(lib.by_domain("API Design")) == 1
    assert lib.by_domain("DBMS Selection") == ()


def test_for_source_filters(skills_dir):
    lib = load_skills_library(skills_dir)
    assert len(lib.for_source("GITLAB_PR")) == 1
    assert lib.for_source("CLAUDE_CODE") == ()


def test_missing_manifest_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_skills_library(tmp_path)


def test_missing_domain_file_raises(tmp_path):
    (tmp_path / "manifest.yaml").write_text(
        'version: "1.0.0"\ndomains:\n  - missing.yaml\n'
    )
    with pytest.raises(FileNotFoundError):
        load_skills_library(tmp_path)


def test_real_v1_library_loads():
    repo_root = Path(__file__).resolve().parents[2]
    lib = load_skills_library(repo_root / "skills" / "v1")
    assert lib.version == "1.0.0"
    assert len(lib.practices) >= 4
    ids = {p.id for p in lib.practices}
    assert {"api-001", "api-002", "dbms-001", "dbms-002"} <= ids
