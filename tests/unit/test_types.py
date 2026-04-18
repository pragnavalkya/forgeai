from cadtool_freecad.ai.types import Message, ToolCall, ToolResult, ToolSchema, Response, Delta


def test_message_construction():
    m = Message(role="user", content="hello")
    assert m.role == "user"
    assert m.content == "hello"
    assert m.tool_call_id is None
    assert m.tool_calls is None


def test_tool_result_is_mutable():
    r = ToolResult(tool_call_id="", content="ok")
    r.tool_call_id = "abc"
    assert r.tool_call_id == "abc"


def test_response_default_tool_calls():
    r = Response(content="hi")
    assert r.tool_calls == []


def test_delta_defaults():
    d = Delta()
    assert d.content == ""
    assert d.is_final is False
