from mudllm.cli import _PAGER_PROMPT_RE, _strip_noise


def test_matches_pager_prompt():
    assert _PAGER_PROMPT_RE.search("\x1b[1m34%:\x1b[0m \x1b[0m")
    assert _PAGER_PROMPT_RE.search("100%:")
    assert _PAGER_PROMPT_RE.search("(1-24 33%) press enter: ")


def test_does_not_match_normal_room_text():
    assert not _PAGER_PROMPT_RE.search("You are in the main intersection of the village.")


def test_strips_autosaving_notice():
    text = "Autosaving...\x1b[0m\x1b[0m\r\nVillage Road Intersection\r\n"
    assert _strip_noise(text) == "Village Road Intersection\r\n"


def test_strip_noise_leaves_normal_output_untouched():
    text = "You are in the main intersection of the village.\r\n"
    assert _strip_noise(text) == text
