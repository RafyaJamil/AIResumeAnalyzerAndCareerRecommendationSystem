"""LangGraph checkpointing & resumable workflow support."""

from __future__ import annotations

from typing import Any

from langgraph.checkpoint.memory import MemorySaver


class CoordinatorCheckpointManager:
    """Provides thread-scoped LangGraph checkpointing for resumable multi-turn workflows."""

    def __init__(self, saver: Any | None = None) -> None:
        self._saver = saver or MemorySaver()

    @property
    def saver(self) -> Any:
        return self._saver

    @staticmethod
    def thread_config(thread_id: str) -> dict[str, dict[str, str]]:
        return {"configurable": {"thread_id": thread_id}}


_DEFAULT_CHECKPOINT_MANAGER = CoordinatorCheckpointManager()


def get_checkpoint_manager() -> CoordinatorCheckpointManager:
    """Return shared checkpoint manager preserving resumable state across requests."""
    return _DEFAULT_CHECKPOINT_MANAGER
