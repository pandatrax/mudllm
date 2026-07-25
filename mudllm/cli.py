from __future__ import annotations

import re
import sys

from dotenv import load_dotenv

from .agent import Agent, OllamaAgent
from .config import Config
from .memory import Memory
from .telnet_client import TelnetClient
from .transcript import Transcript, Turn

_PAGER_PROMPT_RE = re.compile(r"\d{1,3}%[:)]|press enter", re.IGNORECASE)

# Server chatter that's not meaningful gameplay content and just wastes
# context / confuses the model - e.g. the agent has no use for periodic
# autosave notices and shouldn't be reacting to them.
_NOISE_RE = re.compile(r"Autosaving\.\.\.(?:\x1b\[[0-9;]*m)*\r?\n?")


def _strip_noise(text: str) -> str:
    return _NOISE_RE.sub("", text)

_BASIC_HELP = """\
# Basic player commands:

* look      - get a view of your environment
* inventory - take stock of your possessions
* stat      - your health and statistics
* score     - your overall ranking and information

## Dealing with objects:
* `look at` or `look in`
* `get`, `drop`, `put` or `give`
* `open` or `close`
* `read`
* `wield`, `unwield`, `wear` or `remove`

## Moving around:
* `n`, `s`, `e`, `w`, `ne`, `nw`, `se`, `sw`, `u` or `d`
* `enter`, `go out`, `climb up`, `climb down` or `jump down`
* `crawl` or `fly`

See also: help help
"""


def login(client: TelnetClient, config: Config) -> str:
    """Send the character name and password. The exact prompts a MUD
    sends before this point vary, so this just waits for the initial
    banter to settle, then sends both lines - adjust the pauses/prompts
    here if your MUD's login sequence looks different.

    Only the post-login screen is returned, not the banner or the
    name/password prompts - the agent never decides the login (config
    supplies the credentials directly), so showing it that exchange
    just confused it into thinking it still needed to pick a name and
    sending "name ..." as if it were a real gameplay command.
    """
    client.read_until_quiet(quiet_seconds=1.0, overall_timeout=10.0)
    client.send_line(config.character_name)
    client.read_until_quiet(quiet_seconds=1.0, overall_timeout=10.0)
    client.send_line(config.character_password)
    game_output = client.read_until_quiet(quiet_seconds=1.0, overall_timeout=10.0)

    # A tall screen height stops Dead Souls' pager from ever kicking in
    # (confirmed: even "help commands", which used to page, prints in
    # one shot after this) - simpler and more reliable than reacting to
    # pager prompts after the fact. The acknowledgement isn't shown to
    # the agent, it's just session setup, not gameplay.
    client.send_line("screen 79 9999")
    client.read_until_quiet(quiet_seconds=1.0, overall_timeout=10.0)

    return _strip_noise(game_output)


def build_agent(config: Config) -> Agent | OllamaAgent:
    if config.llm_backend == "ollama":
        return OllamaAgent(config.ollama_host, config.ollama_model, config.max_tokens)
    if config.llm_backend == "anthropic":
        if not config.anthropic_api_key:
            sys.exit("Set ANTHROPIC_API_KEY in the environment.")
        return Agent(config.anthropic_api_key, config.model, config.max_tokens)
    sys.exit(f"Unknown MUDLLM_BACKEND {config.llm_backend!r}, expected 'anthropic' or 'ollama'.")


def run(config: Config) -> None:
    if not config.character_name or not config.character_password:
        sys.exit("Set MUD_CHARACTER_NAME and MUD_CHARACTER_PASSWORD in the environment.")

    agent = build_agent(config)
    memory = Memory()
    transcript = Transcript(config.transcript_dir)

    client = TelnetClient(config.mud_host, config.mud_port)
    client.connect()
    try:
        game_output = f"{_BASIC_HELP}\n{login(client, config)}"
        turn_number = 0
        while True:
            if _PAGER_PROMPT_RE.search(game_output):
                print("\n[pager] auto-dismissing with 'q'")
                client.send_line("q")
                game_output = client.read_until_quiet(
                    quiet_seconds=config.quiet_period_seconds,
                    overall_timeout=config.read_timeout_seconds,
                )
                continue

            turn_number += 1
            decision = agent.decide(game_output, memory)
            print(f"\n--- Turn {turn_number} ---")
            print(game_output)
            print(f"[thinking] {decision.reasoning}")
            print(f"> {decision.command}")

            if decision.reasoning:
                memory.notes = decision.reasoning
            memory.add_turn(decision.command, game_output)
            transcript.record(
                Turn(
                    turn_number=turn_number,
                    game_output=game_output,
                    reasoning=decision.reasoning,
                    command=decision.command,
                )
            )

            client.send_line(decision.command)
            game_output = _strip_noise(
                client.read_until_quiet(
                    quiet_seconds=config.quiet_period_seconds,
                    overall_timeout=config.read_timeout_seconds,
                )
            )
    finally:
        client.close()


def main() -> None:
    load_dotenv()
    run(Config.from_env())


if __name__ == "__main__":
    main()
