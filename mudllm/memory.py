from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Memory:
    """The agent's running scratchpad: what it has learned about the
    world so far (map notes, goals, inventory, open threads). Replaces
    the previous scratchpad wholesale each turn rather than growing
    forever, so context stays bounded over a long session.
    """

    notes: str = ""
    recent_turns: list[str] = field(default_factory=list)

    max_recent_turns: int = 6

    def add_turn(self, command: str, game_output: str) -> None:
        self.recent_turns.append(f"> {command}\n{game_output}")
        if len(self.recent_turns) > self.max_recent_turns:
            self.recent_turns.pop(0)

    def recent_history_text(self) -> str:
        return "\n\n".join(self.recent_turns)
