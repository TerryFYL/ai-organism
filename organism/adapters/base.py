"""Offline adapter and inert provider extension points. No subprocess or network."""
import json
import os
from abc import ABC, abstractmethod
from pathlib import Path

from organism.core.contracts import Decision, Observation, Outcome


def load_config(path: Path) -> dict:
    """Read the JSON-compatible YAML subset with whole-line comments."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return json.loads("\n".join(line for line in lines if not line.lstrip().startswith("#")))


class ModelAdapter(ABC):
    family: str
    external = True

    def __init__(self, config: dict | None = None):
        settings = (config or {}).get("providers", {}).get(self.family, {})
        self.channel = self.family
        self.command = os.getenv(f"{self.family.upper()}_CLI", settings.get("command"))

    @abstractmethod
    def execute(self, observation: Observation, decision: Decision) -> Outcome:
        """Run one authorized request."""


class MockAdapter(ModelAdapter):
    family = "mock"
    external = False

    def execute(self, observation: Observation, decision: Decision) -> Outcome:
        return Outcome(decision.decision_id, True, 10, 0, observation.synthetic)


class _Template(ModelAdapter):
    def execute(self, observation: Observation, decision: Decision) -> Outcome:
        raise NotImplementedError(f"configure a transport for {self.family}")


class CodexAdapter(_Template):
    family = "codex"


class ClaudeAdapter(_Template):
    family = "claude"


class GeminiAdapter(_Template):
    family = "gemini"


class GrokAdapter(_Template):
    family = "grok"


class GLMAdapter(_Template):
    family = "glm"


class MiniMaxAdapter(_Template):
    family = "minimax"
