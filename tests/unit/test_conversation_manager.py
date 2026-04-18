from unittest.mock import MagicMock, patch
from cadtool_freecad.ai.conversation_manager import ConversationManager
from cadtool_freecad.ai.types import Response, ToolCall, ToolResult, Delta
from cadtool_freecad.config.config import AppConfig, ProviderConfig

def _make_manager(provider_response: Response):
    mock_provider = MagicMock()
    mock_provider.chat.return_value = provider_response

    context_builder = MagicMock()
    context_builder.build.return_value = []

    registry = MagicMock()
    registry.schemas.return_value = []

    config = AppConfig(provider=ProviderConfig(name="claude"))
    with patch("cadtool_freecad.ai.conversation_manager.build_provider", return_value=mock_provider):
        manager = ConversationManager(config, context_builder, registry)
    return manager, mock_provider, registry

def test_send_simple_response_yields_deltas():
    manager, _, _ = _make_manager(Response(content="Hello world"))
    deltas = list(manager.send("hi"))
    text = "".join(d.content for d in deltas if d.content)
    assert text == "Hello world"

def test_send_appends_to_history():
    manager, _, _ = _make_manager(Response(content="reply"))
    list(manager.send("question"))
    history = manager.history.all()
    assert history[0].role == "user"
    assert history[0].content == "question"
    assert history[1].role == "assistant"
    assert history[1].content == "reply"

def test_send_executes_tool_calls():
    tool_call = ToolCall(id="tc1", name="get_objects", arguments={})
    first_response = Response(content="", tool_calls=[tool_call])
    second_response = Response(content="Here are the objects.")

    mock_provider = MagicMock()
    mock_provider.chat.side_effect = [first_response, second_response]

    registry = MagicMock()
    registry.schemas.return_value = []
    registry.execute.return_value = ToolResult(tool_call_id="tc1", content="Box1 (Part::Box): Box")

    context_builder = MagicMock()
    context_builder.build.return_value = []

    config = AppConfig(provider=ProviderConfig(name="claude"))
    with patch("cadtool_freecad.ai.conversation_manager.build_provider", return_value=mock_provider):
        manager = ConversationManager(config, context_builder, registry)

    deltas = list(manager.send("list objects"))
    registry.execute.assert_called_once_with("get_objects", {})
    text = "".join(d.content for d in deltas if d.content)
    assert "Here are the objects." in text

def test_final_delta_is_final():
    manager, _, _ = _make_manager(Response(content="done"))
    deltas = list(manager.send("x"))
    assert deltas[-1].is_final is True
