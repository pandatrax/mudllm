from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Config:
    mud_host: str = "localhost"
    mud_port: int = 6666
    character_name: str = ""
    character_password: str = ""

    llm_backend: str = "anthropic"

    anthropic_api_key: str = ""
    model: str = "claude-sonnet-5"
    max_tokens: int = 1024

    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"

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
            llm_backend=os.environ.get("MUDLLM_BACKEND", cls.llm_backend),
            anthropic_api_key=os.environ.get("ANTHROPIC_API_KEY", ""),
            model=os.environ.get("MUDLLM_MODEL", cls.model),
            ollama_host=os.environ.get("MUDLLM_OLLAMA_HOST", cls.ollama_host),
            ollama_model=os.environ.get("MUDLLM_OLLAMA_MODEL", cls.ollama_model),
            transcript_dir=os.environ.get("MUDLLM_TRANSCRIPT_DIR", cls.transcript_dir),
        )
