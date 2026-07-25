from __future__ import annotations

import re
from dataclasses import dataclass

import anthropic

from .memory import Memory

SYSTEM_PROMPT = """\
You are playing Dead Souls, a text-based LPMud (a MUD - multi-user dungeon). \
You connect to it the same way a human player would: you read room \
descriptions and messages, then type a single command.

Play like a curious adventurer: explore, read signs and books, talk to \
NPCs, fight when it makes sense, pick up useful items. You do not have \
creator/admin privileges - play as a normal player would.

Respond in exactly this format, nothing else:

<reasoning>
A few sentences on what you notice and what you're trying to do next.
</reasoning>
<notes>
Your updated running notes: what you know about the map, your goals, \
your inventory, anything worth remembering. Replace your old notes \
entirely with this - write the full updated version, not a diff.
</notes>
<command>
The single command to type next. Just the command, no quotes.
</command>
"""

_TAG_RE = re.compile(r"<reasoning>(.*?)</reasoning>.*?<notes>(.*?)</notes>.*?<command>(.*?)</command>", re.DOTALL)


@dataclass
class Decision:
    reasoning: str
    updated_notes: str
    command: str


class Agent:
    def __init__(self, api_key: str, model: str, max_tokens: int = 1024) -> None:
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens

    def decide(self, game_output: str, memory: Memory) -> Decision:
        user_message = (
            f"Your notes so far:\n{memory.notes or '(none yet)'}\n\n"
            f"Recent history:\n{memory.recent_history_text() or '(start of session)'}\n\n"
            f"Latest game output:\n{game_output}"
        )
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        )
        text = "".join(block.text for block in response.content if block.type == "text")
        return self._parse(text)

    def _parse(self, text: str) -> Decision:
        match = _TAG_RE.search(text)
        if not match:
            return Decision(reasoning=text.strip(), updated_notes="", command="look")
        reasoning, notes, command = (group.strip() for group in match.groups())
        return Decision(reasoning=reasoning, updated_notes=notes, command=command)
