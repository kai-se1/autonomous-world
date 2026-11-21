"""Phase 2+ contracts only; no building, trading or LLM implementations."""
from typing import Protocol


class WorldExtension(Protocol):
    def after_tick(self, world) -> None: ...


class DialogueProvider(Protocol):
    def reply(self, speaker_id: int, listener_id: int, context: dict) -> str: ...


class ProjectPlanner(Protocol):
    def propose(self, world, agent_id: int) -> dict | None: ...
