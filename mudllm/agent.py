from __future__ import annotations

import re
from dataclasses import dataclass

import anthropic
import httpx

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

_REASONING_RE = re.compile(r"<reasoning>(.*?)</reasoning>", re.DOTALL)
_NOTES_RE = re.compile(r"<notes>(.*?)</notes>", re.DOTALL)
_COMMAND_RE = re.compile(r"<command>(.*?)</command>", re.DOTALL)


@dataclass
class Decision:
    reasoning: str
    updated_notes: str
    command: str


def _user_message(game_output: str, memory: Memory) -> str:
    return (
        f"Your notes so far:\n{memory.notes or '(none yet)'}\n\n"
        f"Recent history:\n{memory.recent_history_text() or '(start of session)'}\n\n"
        f"Latest game output:\n{game_output}"
    )


def _parse(text: str) -> Decision:
    command_match = _COMMAND_RE.search(text)
    if not command_match:
        return Decision(reasoning=text.strip(), updated_notes="", command="look")

    reasoning_match = _REASONING_RE.search(text)
    reasoning = reasoning_match.group(1).strip() if reasoning_match else text[: command_match.start()].strip()

    notes_match = _NOTES_RE.search(text)
    notes = notes_match.group(1).strip() if notes_match else ""

    return Decision(reasoning=reasoning, updated_notes=notes, command=command_match.group(1).strip())


class Agent:
    """Anthropic-backed agent - the default, for actual play."""

    def __init__(self, api_key: str, model: str, max_tokens: int = 1024) -> None:
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens

    def decide(self, game_output: str, memory: Memory) -> Decision:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": _user_message(game_output, memory)}],
        )
        text = "".join(block.text for block in response.content if block.type == "text")
        return _parse(text)


class OllamaAgent:
    """Ollama-backed agent - for testing against a local/remote model
    without spending Anthropic API calls. Talks to Ollama's native
    /api/chat endpoint.
    """

    def __init__(self, host: str, model: str, max_tokens: int = 1024, timeout: float = 600.0) -> None:
        self.host = host.rstrip("/")
        self.model = model
        self.max_tokens = max_tokens
        self.client = httpx.Client(timeout=timeout)

    def decide(self, game_output: str, memory: Memory) -> Decision:
        response = self.client.post(
            f"{self.host}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "options": {"num_predict": self.max_tokens},
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": _user_message(game_output, memory)},
                ],
            },
        )
        response.raise_for_status()
        text = response.json()["message"]["content"]
        return _parse(text)
