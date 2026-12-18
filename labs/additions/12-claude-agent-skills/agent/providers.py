"""Same agent, three hosting options. Enterprises often prefer the cloud they already govern.

  ANTHROPIC  → Claude API directly                    (ANTHROPIC_API_KEY)
  BEDROCK    → Amazon Bedrock (IAM, VPC endpoints, AgentCore for runtime/memory/identity)
  VERTEX     → Google Vertex AI (IAM, VPC-SC, Agent Builder / ADK)

Model IDs differ per platform. Set them via env vars from the provider's current model catalogue.
"""
from __future__ import annotations

import os

import anthropic

DEFAULT_MODELS = {
    "anthropic": os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5"),
    "bedrock": os.environ.get("BEDROCK_MODEL_ID", "<bedrock model or inference-profile id>"),
    "vertex": os.environ.get("VERTEX_MODEL_ID", "<vertex model id>"),
}


def make_client(provider: str | None = None):
    provider = (provider or os.environ.get("LLM_PROVIDER", "anthropic")).lower()
    if provider == "anthropic":
        return anthropic.Anthropic(), DEFAULT_MODELS["anthropic"]
    if provider == "bedrock":
        return anthropic.AnthropicBedrock(aws_region=os.environ.get("AWS_REGION", "eu-west-2")), DEFAULT_MODELS["bedrock"]
    if provider == "vertex":
        return anthropic.AnthropicVertex(region=os.environ.get("VERTEX_REGION", "europe-west1"), project_id=os.environ["GCP_PROJECT"]), DEFAULT_MODELS["vertex"]
    raise ValueError(f"unknown provider {provider}")
