from cadtool_freecad.ai.tool_registry import ToolRegistry
from cadtool_freecad.ai.types import ToolSchema, ToolResult

def _make_schema(name: str) -> ToolSchema:
    return ToolSchema(name=name, description=f"Tool {name}", parameters={"type": "object", "properties": {}, "required": []})

def test_register_and_schemas():
    reg = ToolRegistry()
    reg.register(_make_schema("my_tool"), lambda _: ToolResult(tool_call_id="", content="ok"))
    schemas = reg.schemas()
    assert len(schemas) == 1
    assert schemas[0].name == "my_tool"

def test_execute_calls_handler():
    reg = ToolRegistry()
    reg.register(_make_schema("greet"), lambda args: ToolResult(tool_call_id="", content=f"hello {args.get('name', '')}"))
    result = reg.execute("greet", {"name": "world"})
    assert result.content == "hello world"
    assert result.is_error is False

def test_execute_unknown_tool_returns_error():
    reg = ToolRegistry()
    result = reg.execute("nope", {})
    assert result.is_error is True

def test_execute_handler_exception_returns_error():
    reg = ToolRegistry()
    def bad(_args):
        raise RuntimeError("boom")
    reg.register(_make_schema("bad_tool"), bad)
    result = reg.execute("bad_tool", {})
    assert result.is_error is True
    assert "boom" in result.content

def test_has():
    reg = ToolRegistry()
    reg.register(_make_schema("t"), lambda _: ToolResult(tool_call_id="", content=""))
    assert reg.has("t") is True
    assert reg.has("missing") is False
