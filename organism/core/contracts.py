"""Immutable messages exchanged across the layer boundaries."""
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class DataClassification(StrEnum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


@dataclass(frozen=True)
class Observation:
    payload: str
    classification: DataClassification
    synthetic: bool = False


@dataclass(frozen=True)
class Decision:
    decision_id: str
    channel: str
    success: float
    latency_ms: float
    cost: float
    synthetic: bool = False


@dataclass(frozen=True)
class Outcome:
    decision_id: str
    success: bool
    latency_ms: float
    cost: float
    synthetic: bool = False


@dataclass(frozen=True)
class PolicyResult:
    allowed: bool
    reason: str


class Organ(Protocol):
    def observe(self, observation: Observation) -> None: ...


class Adapter(Protocol):
    family: str
    channel: str
    external: bool

    def execute(self, observation: Observation, decision: Decision) -> Outcome: ...


class Authorize(Protocol):
    def __call__(self, item: Observation, destination: str, *, external: bool) -> PolicyResult: ...
