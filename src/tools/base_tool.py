from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class ToolResult:
    success: bool
    data: Any = None
    error: Optional[str] = None
    retry_count: int = 0


class BaseTool(ABC):
    """所有工具的抽象基类"""

    name: str = "base_tool"
    description: str = ""

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        ...

    def get_input_schema(self) -> dict:
        return {}


class ToolBackendRegistry:
    """工具后端注册表，实现可插拔架构"""

    _backends: dict[str, dict[str, type]] = {}

    @classmethod
    def register(cls, tool_name: str, backend_name: str, backend_class: type):
        cls._backends.setdefault(tool_name, {})
        cls._backends[tool_name][backend_name] = backend_class
        logger.info(f"注册后端: {tool_name} -> {backend_name}")

    @classmethod
    def get(cls, tool_name: str, backend_name: str):
        backend = cls._backends.get(tool_name, {}).get(backend_name)
        if backend is None:
            raise ValueError(f"未找到后端: {tool_name}/{backend_name}")
        return backend()

    @classmethod
    def list_backends(cls, tool_name: str) -> list[str]:
        return list(cls._backends.get(tool_name, {}).keys())
