#!/usr/bin/env python3
"""Memory tools - Claw's persistent memory."""
import json
from .registry import tool, ToolContext, ToolResult
from storage.db import set_memory, get_memory, list_memory

@tool("memory_set", "Store a key-value pair in persistent memory",
      {"key": {"type": "string"}, "value": {"type": "string"}})
def memory_set(args, ctx: ToolContext) -> ToolResult:
    set_memory(args["key"], args["value"])
    return ToolResult(success=True, content=f"Saved: {args['key']}")

@tool("memory_get", "Retrieve a value from persistent memory",
      {"key": {"type": "string"}},
      {"readOnlyHint": True})
def memory_get(args, ctx: ToolContext) -> ToolResult:
    val = get_memory(args["key"])
    if val is None:
        return ToolResult(success=False, error=f"Key not found: {args['key']}")
    return ToolResult(success=True, content=val)

@tool("memory_list", "List all memory keys",
      {},
      {"readOnlyHint": True})
def memory_list(args, ctx: ToolContext) -> ToolResult:
    entries = list_memory()
    return ToolResult(success=True, content=json.dumps(entries, indent=2))

@tool("memory_search", "Search memory by key pattern",
      {"pattern": {"type": "string"}},
      {"readOnlyHint": True})
def memory_search(args, ctx: ToolContext) -> ToolResult:
    entries = list_memory()
    pattern = args["pattern"].lower()
    matches = [e for e in entries if pattern in e["key"].lower() or pattern in e["value"].lower()]
    return ToolResult(success=True, content=json.dumps(matches, indent=2))
