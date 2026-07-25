from __future__ import annotations

import sys

from dotenv import load_dotenv

from .agent import Agent, OllamaAgent
from .config import Config
from .memory import Memory
from .telnet_client import TelnetClient
from .transcript import Transcript, Turn


def login(client: TelnetClient, config: Config) -> str:
    """Send the character name and password. The exact prompts a MUD
    sends before this point vary, so this just waits for the initial
    banter to settle, then sends both lines - adjust the pauses/prompts
    here if your MUD's login sequence looks different.
    """
    banner = client.read_until_quiet(quiet_seconds=1.0, overall_timeout=10.0)
    client.send_line(config.character_name)
    banner += client.read_until_quiet(quiet_seconds=1.0, overall_timeout=10.0)
    client.send_line(config.character_password)
    banner += client.read_until_quiet(quiet_seconds=1.0, overall_timeout=10.0)
    return banner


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
        game_output = login(client, config)
        turn_number = 0
        while True:
            turn_number += 1
            decision = agent.decide(game_output, memory)
            print(f"\n--- Turn {turn_number} ---")
            print(game_output)
            print(f"[thinking] {decision.reasoning}")
            print(f"> {decision.command}")

            if decision.updated_notes:
                memory.notes = decision.updated_notes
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
            game_output = client.read_until_quiet(
                quiet_seconds=config.quiet_period_seconds,
                overall_timeout=config.read_timeout_seconds,
            )
    finally:
        client.close()


def main() -> None:
    load_dotenv()
    run(Config.from_env())


if __name__ == "__main__":
    main()
