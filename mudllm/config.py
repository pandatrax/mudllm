from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Config:
    mud_host: str = "localhost"
    mud_port: int = 6666
    character_name: str = ""
    character_password: str = ""

    anthropic_api_key: str = ""
    model: str = "claude-sonnet-5"
    max_tokens: int = 1024

    quiet_period_seconds: float = 0.5
    read_timeout_seconds: float = 30.0

    transcript_dir: str = "transcripts"

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            mud_host=os.environ.get("MUD_HOST", cls.mud_host),
            mud_port=int(os.environ.get("MUD_PORT", cls.mud_port)),
            character_name=os.environ.get("MUD_CHARACTER_NAME", ""),
            character_password=os.environ.get("MUD_CHARACTER_PASSWORD", ""),
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
            model=os.environ.get("MUDLLM_MODEL", cls.model),
            transcript_dir=os.environ.get("MUDLLM_TRANSCRIPT_DIR", cls.transcript_dir),
        )
