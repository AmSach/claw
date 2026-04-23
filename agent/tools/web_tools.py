#!/usr/bin/env python3
"""Web tools - fetch pages, download files."""
import urllib.request, urllib.error, json, os
from .registry import tool, ToolContext, ToolResult

@tool("web_fetch", "Fetch a web page and return text content",
      {"url": {"type": "string"}, "prompt": {"type": "string", "description": "What to extract from the page"}},
      {"readOnlyHint": True})
def web_fetch(args, ctx: ToolContext) -> ToolResult:
    url = args["url"]
    prompt = args.get("prompt", "")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Claw/1.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            content = r.read().decode("utf-8", errors="replace")
            content = content[:8000]  # limit
        return ToolResult(success=True, content=content, metadata={"url": url, "size": len(content)})
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("download_file", "Download a file to workspace",
      {"url": {"type": "string"}, "path": {"type": "string"}},
      {"destructiveHint": True})
def download_file(args, ctx: ToolContext) -> ToolResult:
    url = args["url"]
    path = os.path.expanduser(args.get("path", ""))
    if not path:
        path = os.path.join(os.environ.get("CLAW_WORKSPACE", "~/claw_workspace"), os.path.basename(url))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read()
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
        return ToolResult(success=True, content=f"Downloaded {len(data)} bytes to {path}")
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("http_request", "Make HTTP requests (GET/POST/PUT/DELETE)",
      {"url": {"type": "string"}, "method": {"type": "string", "enum": ["GET","POST","PUT","DELETE"]}, "headers": {"type": "object"}, "body": {"type": "string"}},
      {"readOnlyHint": False})
def http_request(args, ctx: ToolContext) -> ToolResult:
    url = args["url"]
    method = args.get("method", "GET")
    headers = args.get("headers", {})
    body = args.get("body")
    try:
        data = body.encode() if body else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=15) as r:
            resp_body = r.read().decode("utf-8", errors="replace")[:4000]
            return ToolResult(success=True, content=resp_body, metadata={"status": r.status, "headers": dict(r.headers)})
    except urllib.error.HTTPError as e:
        return ToolResult(success=False, error=f"HTTP {e.code}: {e.read().decode()[:500]}")
    except Exception as e:
        return ToolResult(success=False, error=str(e))
