"""AWS Bedrock factory for the Claude evaluator.

Wires `ClaudeComplianceAssessor` with `AnthropicBedrock` instead of the direct
Anthropic API client. Same prompt, same JSON-schema parsing — only the
transport changes. IAM auth via the task role; no `ANTHROPIC_API_KEY`.

Selected via `AGENT_ARCH_EVALUATOR=bedrock`. Configured via:
  - `AGENT_ARCH_BEDROCK_REGION` (default: us-east-1)
  - `AGENT_ARCH_BEDROCK_MODEL`  (default: anthropic.claude-sonnet-4-6-v1:0)
"""
import os

from agent_architect.evaluator.claude import ClaudeComplianceAssessor


def make_bedrock_assessor() -> ClaudeComplianceAssessor:
    from anthropic import AnthropicBedrock

    region = os.environ.get("AGENT_ARCH_BEDROCK_REGION", "us-east-1")
    model = os.environ.get(
        "AGENT_ARCH_BEDROCK_MODEL",
        "anthropic.claude-sonnet-4-6-v1:0",
    )
    client = AnthropicBedrock(aws_region=region)
    return ClaudeComplianceAssessor(model=model, client=client)
