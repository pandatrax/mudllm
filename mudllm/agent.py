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

Your name is murderbot and your account has already been setup. Play like a curious adventurer: explore, read signs and books, talk to \
NPCs, fight when it makes sense, pick up useful items. You do not have \
creator/admin privileges - play as a normal player would.

If you're ever unsure what commands are valid, or how to interact with \
something, send `help` as your command instead of guessing - the game \
will show you a list of commands you can use.

Respond in exactly this format, nothing else:

**Thinking:** A few sentences on what you notice, what you're trying to do \
next, and anything worth remembering for later (map, goals, inventory, \
open threads). This replaces everything you were thinking last turn, so \
include whatever context you still need going forward.

**Command:** `the single command to type next`
"""

_THINKING_RE = re.compile(r"\*\*Thinking:\*\*\s*(.*?)\s*\*\*Command:\*\*", re.DOTALL)
_COMMAND_CLOSED_RE = re.compile(r"\*\*Command:\*\*\s*`(.*?)`", re.DOTALL)
_COMMAND_OPEN_RE = re.compile(r"\*\*Command:\*\*\s*`?\s*(.*)", re.DOTALL)


@dataclass
class Decision:
    reasoning: str
    command: str


def _user_message(game_output: str, memory: Memory) -> str:
    return (
        f"Your notes so far:\n{memory.notes or '(none yet)'}\n\n"
        f"Recent history:\n{memory.recent_history_text() or '(start of session)'}\n\n"
        f"Latest game output:\n{game_output}"
    )


def _extract_command(text: str) -> str | None:
    """Some local models cut generation short right after opening the
    backtick (a genuine model stopping decision, not a token-budget
    truncation - confirmed against Ollama's done_reason/eval_count),
    never writing the closing backtick. Fall back to the first line
    after **Command:** rather than discarding a perfectly good command.
    """
    match = _COMMAND_CLOSED_RE.search(text)
    if match:
        return match.group(1).strip()
    match = _COMMAND_OPEN_RE.search(text)
    if not match:
        return None
    rest = match.group(1).strip()
    return rest.splitlines()[0].strip("` ") if rest else None


def _parse(text: str) -> Decision:
    command = _extract_command(text)
    if command is None:
        return Decision(reasoning=text.strip(), command="look")

    thinking_match = _THINKING_RE.search(text)
    reasoning = thinking_match.group(1).strip() if thinking_match else text[: text.find("**Command:**")].strip()

    return Decision(reasoning=reasoning, command=command)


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
