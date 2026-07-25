from mudllm.agent import _parse


def test_parses_well_formed_response():
    text = "**Thinking:** Looks quiet here.\n\n**Command:** `look`"
    decision = _parse(text)
    assert decision.reasoning == "Looks quiet here."
    assert decision.command == "look"


def test_recovers_command_when_closing_backtick_is_missing():
    text = "**Thinking:** Looks quiet here, a sign is nearby.\n\n**Command:** `read"
    decision = _parse(text)
    assert decision.command == "read"
    assert decision.reasoning == "Looks quiet here, a sign is nearby."


def test_falls_back_to_look_when_no_command_present():
    decision = _parse("**Thinking:** just musing, no command here")
    assert decision.command == "look"
