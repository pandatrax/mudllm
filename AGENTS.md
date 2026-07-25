# AGENTS.md

Guidance for AI coding agents working in this repository.

## What this is

`mudllm` is a telnet harness that lets Claude play [Dead Souls]
(`/home/pandatrax/git_repos/dead-souls` locally), an LPMud, as an ordinary
player: it reads room descriptions and messages, decides what to type
next, and keeps a running scratchpad so it can play coherently over a
long session without replaying full history every turn. It's primarily
a "fun to watch an LLM play a MUD" project; incidentally exercising the
game this way is also a decent way to shake loose real bugs in the
mudlib, but that's a bonus, not the primary goal - don't let bug-hunting
features complicate the core "watch it play" experience.

## Current state

This is an early scaffold (see git history / README "Status" section for
what's been verified working: telnet parsing, transcript writing, memory
trimming). The core loop runs, but several real-world rough edges are
still open - check the README's "Status" section before assuming
something works, and update that section as things get fixed.

## Architecture

- `telnet_client.py` - raw-socket telnet client. Strips every option
  negotiation the server offers out of the stream and ignores it
  (no WONT/DONT replies) rather than implementing real telnet options,
  since we only need a plain text stream. Replies are intentionally
  not sent: Dead Souls' FluffOS driver doesn't cleanly separate telnet
  protocol bytes from raw line input while it's reading the "what name
  do you wish?" prompt, so a reply sent around then gets echoed back
  into the name buffer and garbles login - see git history for how this
  was found. Do not reach for the standard library's `telnetlib` - it's
  removed as of Python 3.13, which is why this exists at all.
- `agent.py` - the Claude-backed decision loop. Asks for a `**Thinking:**` /
  `**Command:**` markdown response (regex-parsed, not tool calls - keep
  it that simple unless there's a real reason not to). Thinking does
  double duty as both the displayed reasoning and the running notes fed
  back next turn - there's no separate notes field. Parsing pulls
  `**Command:**` out independently of `**Thinking:**` and tolerates a
  missing closing backtick, since local models via `OllamaAgent` have
  been observed stopping generation right after the command with no
  closing punctuation (a genuine model choice, not a truncation - check
  Ollama's `done_reason`/`eval_count` before assuming otherwise).
- `memory.py` - the agent's scratchpad. `notes` gets replaced wholesale
  each turn (the model rewrites its own notes), not appended to; only a
  bounded window of recent turns is kept verbatim. This is the mechanism
  that keeps context bounded over a long session - don't change it to
  just concatenate everything forever.
- `transcript.py` - writes both a markdown "screenplay" (the actual
  product, meant to be read by a human for entertainment) and JSONL
  (structured, for later processing). If you touch the markdown format,
  keep it readable as a narrative, not just a data dump.
- `cli.py` / `config.py` - wiring and env-based settings.

## Testing

```
uv sync
uv run pytest tests/
```

The telnet negotiation parser has real edge-case coverage (plain text,
DO/WILL negotiation, subnegotiation blocks, and negotiation sequences
split across separate socket reads) - if you touch `_strip_negotiation`,
run these first. There's no live-MUD integration test (would need a
running server); smoke-test manually against a local Dead Souls instance
per the README before considering a change to the core loop done.

## Relationship to the Dead Souls repo

The MUD this connects to lives at `/home/pandatrax/git_repos/dead-souls`
(a sibling directory locally). That repo's own `AGENTS.md` documents its
path-mapping quirks and FluffOS/LPC gotchas; its `TODO.md` tracks known
mudlib bugs. If you're building the "bug-catching" integration (tailing
`log/runtime` for new warnings/errors correlated with agent actions),
read that `TODO.md` first - some of what's there was found by manual
play and would be excellent things to confirm this harness can
rediscover on its own.

## Known rough edges (see README for the live list)

Don't assume these are fixed without checking: login is currently a
fixed-timeout guess rather than real prompt matching; pagers are
auto-dismissed with `q` (see `cli.run()`'s `_PAGER_PROMPT_RE` check) but
yes/no prompts and other non-command prompts still aren't handled; the
bug-catching log-tailing integration doesn't exist yet.
