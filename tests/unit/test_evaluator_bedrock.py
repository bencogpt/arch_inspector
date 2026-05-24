from unittest.mock import MagicMock

import pytest


@pytest.fixture
def stub_anthropic_bedrock(monkeypatch):
    """Stub anthropic.AnthropicBedrock so the factory doesn't try real AWS auth."""
    import anthropic  # force the real module to load before we patch a single attr

    sentinel = MagicMock(name="AnthropicBedrock_instance")
    constructor = MagicMock(name="AnthropicBedrock_class", return_value=sentinel)
    monkeypatch.setattr(anthropic, "AnthropicBedrock", constructor, raising=False)
    return constructor, sentinel


def test_factory_uses_default_region_and_model(stub_anthropic_bedrock, monkeypatch):
    monkeypatch.delenv("AGENT_ARCH_BEDROCK_REGION", raising=False)
    monkeypatch.delenv("AGENT_ARCH_BEDROCK_MODEL", raising=False)
    constructor, sentinel = stub_anthropic_bedrock

    from agent_architect.evaluator.bedrock import make_bedrock_assessor

    assessor = make_bedrock_assessor()
    constructor.assert_called_once_with(aws_region="us-east-1")
    assert assessor._client is sentinel
    assert assessor._model == "anthropic.claude-sonnet-4-6-v1:0"


def test_factory_honors_env_overrides(stub_anthropic_bedrock, monkeypatch):
    monkeypatch.setenv("AGENT_ARCH_BEDROCK_REGION", "eu-central-1")
    monkeypatch.setenv("AGENT_ARCH_BEDROCK_MODEL", "anthropic.claude-haiku-4-5-v1:0")
    constructor, _ = stub_anthropic_bedrock

    from agent_architect.evaluator.bedrock import make_bedrock_assessor

    assessor = make_bedrock_assessor()
    constructor.assert_called_once_with(aws_region="eu-central-1")
    assert assessor._model == "anthropic.claude-haiku-4-5-v1:0"


def test_get_assessor_dispatches_to_bedrock_factory(stub_anthropic_bedrock, monkeypatch):
    monkeypatch.setenv("AGENT_ARCH_EVALUATOR", "bedrock")
    monkeypatch.delenv("AGENT_ARCH_BEDROCK_REGION", raising=False)
    monkeypatch.delenv("AGENT_ARCH_BEDROCK_MODEL", raising=False)

    from agent_architect.evaluator import get_assessor
    from agent_architect.evaluator.claude import ClaudeComplianceAssessor

    assessor = get_assessor()
    assert isinstance(assessor, ClaudeComplianceAssessor)


def test_get_assessor_rejects_unknown_impl(monkeypatch):
    monkeypatch.setenv("AGENT_ARCH_EVALUATOR", "nonsense")
    from agent_architect.evaluator import get_assessor

    with pytest.raises(ValueError, match="unknown AGENT_ARCH_EVALUATOR"):
        get_assessor()
