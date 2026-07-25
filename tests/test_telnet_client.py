from mudllm.telnet_client import DO, IAC, SB, SE, WILL, TelnetClient


def make_client() -> TelnetClient:
    return TelnetClient.__new__(TelnetClient)


def test_strips_plain_text_untouched():
    client = make_client()
    client._raw_buffer = b""
    client._send = lambda data: None
    assert client._strip_negotiation(b"hello world\r\n") == "hello world\r\n"


def test_strips_do_will_negotiation():
    client = make_client()
    client._raw_buffer = b""
    sent = []
    client._send = lambda data: sent.append(data)
    data = bytes([IAC, DO, 24]) + b"hi" + bytes([IAC, WILL, 1])
    assert client._strip_negotiation(data) == "hi"
    assert not sent, "negotiation should be ignored, not replied to"


def test_strips_subnegotiation_block():
    client = make_client()
    client._raw_buffer = b""
    client._send = lambda data: None
    data = b"before" + bytes([IAC, SB, 1, 2, 3, IAC, SE]) + b"after"
    assert client._strip_negotiation(data) == "beforeafter"


def test_handles_split_iac_sequence_across_reads():
    client = make_client()
    client._raw_buffer = b""
    client._send = lambda data: None
    first = client._strip_negotiation(b"partial" + bytes([IAC]))
    second = client._strip_negotiation(bytes([DO, 24]) + b"rest")
    assert first + second == "partialrest"
