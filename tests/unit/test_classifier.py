from agent_architect.classifier import Classification, classify_gitlab_pr


def test_low_impact_pr_classified_routine():
    result = classify_gitlab_pr(
        {"changes": ["docs/readme.md", "tests/test_foo.py"], "labels": []}
    )
    assert result.classification == Classification.ROUTINE
    assert result.matched_rules == ()


def test_high_impact_via_file_count():
    result = classify_gitlab_pr(
        {"changes": [f"src/file_{i}.py" for i in range(15)], "labels": []}
    )
    assert result.classification == Classification.HIGH_IMPACT
    assert "HIR-001" in result.matched_rules


def test_high_impact_via_service_path():
    result = classify_gitlab_pr(
        {"changes": ["services/auth/handler.py", "tests/test.py"], "labels": []}
    )
    assert result.classification == Classification.HIGH_IMPACT
    assert "HIR-002" in result.matched_rules


def test_high_impact_via_migration_path():
    result = classify_gitlab_pr(
        {"changes": ["migrations/0042_add_users.sql"], "labels": []}
    )
    assert result.classification == Classification.HIGH_IMPACT
    assert "HIR-002" in result.matched_rules


def test_high_impact_via_architectural_label():
    result = classify_gitlab_pr(
        {"changes": ["src/foo.py"], "labels": ["architectural"]}
    )
    assert result.classification == Classification.HIGH_IMPACT
    assert "HIR-003" in result.matched_rules


def test_high_impact_label_case_insensitive():
    result = classify_gitlab_pr(
        {"changes": ["src/foo.py"], "labels": ["Breaking-Change"]}
    )
    assert result.classification == Classification.HIGH_IMPACT
    assert "HIR-003" in result.matched_rules


def test_high_impact_multiple_rules_matched():
    result = classify_gitlab_pr(
        {
            "changes": ["services/auth/handler.py"]
            + [f"src/f{i}.py" for i in range(15)],
            "labels": ["adr-required"],
        }
    )
    assert result.classification == Classification.HIGH_IMPACT
    assert set(result.matched_rules) >= {"HIR-001", "HIR-002", "HIR-003"}


def test_unrelated_labels_do_not_match():
    result = classify_gitlab_pr(
        {"changes": ["src/foo.py"], "labels": ["bug", "wip", "feature"]}
    )
    assert result.classification == Classification.ROUTINE
