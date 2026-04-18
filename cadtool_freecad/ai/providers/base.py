from abc import ABC, abstractmethod
from cadtool_freecad.ai.types import Message, ToolSchema, Response

class BaseProvider(ABC):
    @abstractmethod
    def chat(self, messages: list[Message], tools: list[ToolSchema]) -> Response:
        ...
