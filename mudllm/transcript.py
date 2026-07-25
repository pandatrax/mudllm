from __future__ import annotations

import datetime
import json
import os
from dataclasses import asdict, dataclass


@dataclass
class Turn:
    turn_number: int
    game_output: str
    reasoning: str
    command: str


class Transcript:
    """Writes a paired reasoning/command/output transcript, both as
    JSONL (for later processing) and a human-readable markdown log
    (the "screenplay" view - this is the part meant to be fun to read).
    """

    def __init__(self, transcript_dir: str, session_name: str | None = None) -> None:
        os.makedirs(transcript_dir, exist_ok=True)
        session_name = session_name or datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        self.jsonl_path = os.path.join(transcript_dir, f"{session_name}.jsonl")
        self.markdown_path = os.path.join(transcript_dir, f"{session_name}.md")
        with open(self.markdown_path, "w") as f:
            f.write(f"# mudllm session {session_name}\n\n")

    def record(self, turn: Turn) -> None:
        with open(self.jsonl_path, "a") as f:
            f.write(json.dumps(asdict(turn)) + "\n")
        with open(self.markdown_path, "a") as f:
            f.write(f"## Turn {turn.turn_number}\n\n")
            f.write(f"**Game says:**\n```\n{turn.game_output}\n```\n\n")
            f.write(f"**Thinking:** {turn.reasoning}\n\n")
            f.write(f"**Command:** `{turn.command}`\n\n---\n\n")
