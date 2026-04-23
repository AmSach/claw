#!/usr/bin/env python3
"""Tool Registry with decorator-based registration."""
from typing import Any, Dict, Callable, Optional
from dataclasses import dataclass, field

@dataclass
class ToolResult:
    success: bool
    content: str = ""
    error: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ToolContext:
    user_id: str = "local"
    conversation_id: str = ""
    workspace_path: str = ""
    conversation_history: list = field(default_factory=list)

ToolFunc = Callable[[Dict[str, Any], ToolContext], ToolResult]

_global_registry = None

def get_registry():
    global _global_registry
    if _global_registry is None:
        _global_registry = ToolRegistry()
    return _global_registry

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, Dict[str, Any]] = {}

    def register(self, name: str, description: str, input_schema: Dict,
                 fn: Callable, annotations: Dict = None):
        fn.__tool_name__ = name
        self._tools[name] = {
            "name": name, "description": description,
            "input_schema": input_schema, "fn": fn,
            "annotations": annotations or {}
        }

    def get(self, name: str) -> Optional[Dict]:
        return self._tools.get(name)

    def list(self) -> list:
        return [{"name": t["name"], "description": t["description"],
                 "input_schema": t["input_schema"], "annotations": t.get("annotations", {})}
                for t in self._tools.values()]

    def execute(self, name: str, args: Dict, ctx: ToolContext) -> ToolResult:
        t = self.get(name)
        if not t:
            return ToolResult(success=False, error=f"Tool not found: {name}")
        try:
            return t["fn"](args, ctx)
        except Exception as e:
            return ToolResult(success=False, error=str(e))

def tool(name: str, description: str, input_schema: Dict, annotations: Dict = None):
    def decorator(fn: Callable):
        fn.__tool_name__ = name
        fn.__tool_desc__ = description
        fn.__tool_schema__ = input_schema
        fn.__tool_annotations__ = annotations or {}
        get_registry().register(name, description, input_schema, fn, annotations)
        return fn
    return decorator
