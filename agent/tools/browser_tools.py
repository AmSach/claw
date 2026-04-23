#!/usr/bin/env python3
"""Browser tools - web surfing with Playwright."""
import os, json, time

def _get_browser_engine():
    from claw.browser.engine import get_engine, BrowserEngine
    return get_engine()

from .registry import tool, ToolContext, ToolResult

@tool("browser_navigate", "Navigate to a URL",
      {"url": {"type": "string"}, "session_id": {"type": "string"}},
      {"readOnlyHint": True})
def browser_navigate(args, ctx):
    try:
        engine = _get_browser_engine()
        session_id = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.new_session(session_id)
        result = session.goto(args["url"])
        return ToolResult(success=result.get("success", False),
                         content=f"URL: {result.get('url')}\nTitle: {result.get('title','')}",
                         metadata=result)
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_click", "Click an element",
      {"selector": {"type": "string"}, "session_id": {"type": "string"}})
def browser_click(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session. Call browser_navigate first.")
        result = session.click(args["selector"])
        return ToolResult(success=result.get("success", False), content=str(result))
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_fill", "Fill a form field",
      {"selector": {"type": "string"}, "value": {"type": "string"}, "session_id": {"type": "string"}})
def browser_fill(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session")
        result = session.fill(args["selector"], args["value"])
        return ToolResult(success=result.get("success", False), content=str(result))
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_type", "Type text character by character",
      {"selector": {"type": "string"}, "text": {"type": "string"}, "delay": {"type": "integer"}, "session_id": {"type": "string"}})
def browser_type(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session")
        result = session.type_text(args["selector"], args["text"], args.get("delay", 50))
        return ToolResult(success=result.get("success", False), content=str(result))
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_get_text", "Get text from page",
      {"selector": {"type": "string"}, "session_id": {"type": "string"}},
      {"readOnlyHint": True})
def browser_get_text(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session")
        return ToolResult(success=True, content=session.get_text(args.get("selector", "body"))[:5000])
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_screenshot", "Take a screenshot",
      {"path": {"type": "string"}, "session_id": {"type": "string"}},
      {"readOnlyHint": True})
def browser_screenshot(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session")
        path = session.screenshot(args.get("path"))
        return ToolResult(success=True, content=f"Screenshot: {path}", metadata={"path": path})
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_elements", "List interactive elements",
      {"session_id": {"type": "string"}},
      {"readOnlyHint": True})
def browser_elements(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session")
        elements = session.get_all_elements()
        return ToolResult(success=True, content=json.dumps(elements[:50], indent=2), metadata={"count": len(elements)})
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_press", "Press keyboard key",
      {"key": {"type": "string"}, "session_id": {"type": "string"}})
def browser_press(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session")
        result = session.press(args["key"])
        return ToolResult(success=result.get("success", False), content=str(result))
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_scroll", "Scroll page",
      {"direction": {"type": "string", "enum": ["down", "up"]}, "amount": {"type": "integer"}, "session_id": {"type": "string"}})
def browser_scroll(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session")
        result = session.scroll(args.get("direction", "down"), args.get("amount", 500))
        return ToolResult(success=result.get("success", False), content=str(result))
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("browser_wait", "Wait",
      {"seconds": {"type": "number"}})
def browser_wait(args, ctx):
    import time
    time.sleep(args.get("seconds", 1))
    return ToolResult(success=True, content=f"Waited {args.get('seconds')}s")

@tool("browser_execute", "Run JavaScript",
      {"script": {"type": "string"}, "session_id": {"type": "string"}})
def browser_execute(args, ctx):
    try:
        engine = _get_browser_engine()
        sid = args.get("session_id") or ctx.conversation_id or "default"
        session = engine.get_session(sid)
        if not session: return ToolResult(success=False, error="No session")
        result = session.execute_js(args["script"])
        return ToolResult(success=True, content=json.dumps(result))
    except Exception as e:
        return ToolResult(success=False, error=str(e))
