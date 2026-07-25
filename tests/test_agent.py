from mudllm.agent import _parse


def test_parses_well_formed_response():
    text = (
        "<reasoning>\nLooks quiet here.\n</reasoning>\n"
        "<notes>\nIn the village square.\n</notes>\n"
        "<command>\nlook\n</command>"
    )
    decision = _parse(text)
    assert decision.reasoning == "Looks quiet here."
    assert decision.updated_notes == "In the village square."
    assert decision.command == "look"


def test_recovers_command_when_opening_reasoning_tag_is_missing():
    text = (
        "reasoning\nLooks quiet here.\n</reasoning>\n"
        "<notes>\nIn the village square.\n</notes>\n"
        "<command>\nread sign\n</command>"
    )
    decision = _parse(text)
    assert decision.command == "read sign"
    assert decision.updated_notes == "In the village square."


def test_falls_back_to_look_when_no_command_tag_present():
    decision = _parse("reasoning\nsome text\nnotes\nsome notes\ncommand\nread sign")
    assert decision.command == "look"
    assert decision.updated_notes == ""
