# mudllm

Claude plays [Dead Souls](https://github.com/pandatrax/dead-souls), an LPMud.
A small telnet harness that lets an LLM adventure through the game as a
normal player: it reads room descriptions and messages, decides what to
type next, and keeps a running scratchpad of what it's learned about the
world so it can play coherently over a long session.

As a side effect, since it exercises the game in ways manual testing
doesn't always reach, it's also a reasonable way to shake loose real bugs -
that's how several issues in the mudlib itself were found.

## Setup

```
uv sync
```

Set these in the environment (or a `.env` file, loaded automatically):

```
MUD_HOST=localhost
MUD_PORT=6666
MUD_CHARACTER_NAME=...
MUD_CHARACTER_PASSWORD=...
ANTHROPIC_API_KEY=...
```

Use a dedicated, disposable player character, not an admin/creator
account - the agent plays as a normal adventurer and shouldn't have
creator commands available to it.

### Using Ollama instead of Anthropic

For testing without burning Anthropic API calls, point the harness at an
Ollama server instead:

```
MUDLLM_BACKEND=ollama
MUDLLM_OLLAMA_HOST=http://192.168.1.182:11434
MUDLLM_OLLAMA_MODEL=llama3.2:3b
```

`ANTHROPIC_API_KEY` isn't needed in this mode. Model quality varies a lot
here - this is for exercising the harness itself, not for judging how
well an LLM plays.

## Running

```
uv run mudllm
```

Each turn is printed live, and the full session is written to
`transcripts/<timestamp>.md` (a readable "screenplay" of what happened)
and `transcripts/<timestamp>.jsonl` (structured, for later processing).

## Status

This is a first-pass scaffold, not a finished harness. Known rough edges
worth revisiting:

- `cli.login()` sends the character name and password after a fixed quiet
  period rather than actually matching the login prompts - works if Dead
  Souls' prompts show up within the timeout, but isn't robust to a
  different login sequence.
- No log-diffing/bug-catching integration yet (tailing the mudlib's
  `log/runtime` for new warnings/errors correlated with what the agent
  just did).
- Pager prompts (Dead Souls' `NN%:` paging interface, e.g. shown by
  `help`) are auto-dismissed with `q` before reaching the agent - see
  `cli.run()`. No handling yet for a yes/no question or other
  non-command prompts the game might ask.
