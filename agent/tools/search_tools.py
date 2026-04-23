#!/usr/bin/env python3
"""Search tools - web search."""
import urllib.request, urllib.parse, json
from .registry import tool, ToolContext, ToolResult

@tool("web_search", "Search the web (DuckDuckGo JSON API)",
      {"query": {"type": "string"}, "num_results": {"type": "integer"}},
      {"readOnlyHint": True})
def web_search(args, ctx: ToolContext) -> ToolResult:
    q = urllib.parse.quote(args["query"])
    url = f"https://api.duckduckgo.com/?q={q}&format=json&no_redirect=1"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Claw/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
        results = []
        for topic in data.get("RelatedTopics", [])[:args.get("num_results", 10)]:
            if "Text" in topic:
                results.append(f"- {topic['Text'][:300]}")
        if data.get("AbstractText"):
            results.insert(0, f"Summary: {data['AbstractText'][:500]}")
        return ToolResult(success=True, content="\n\n".join(results) or "No results found")
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("ddg_instant_answer", "Get instant answer from DuckDuckGo",
      {"query": {"type": "string"}},
      {"readOnlyHint": True})
def ddg_instant_answer(args, ctx: ToolContext) -> ToolResult:
    q = urllib.parse.quote(args["query"])
    url = f"https://api.duckduckgo.com/?q={q}&format=json"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
        answer = data.get("AbstractText") or data.get("Answer", "")
        if not answer and data.get("RelatedTopics"):
            for t in data["RelatedTopics"]:
                if "Text" in t:
                    answer = t["Text"]
                    break
        return ToolResult(success=True, content=answer[:1000] or "No instant answer found")
    except Exception as e:
        return ToolResult(success=False, error=str(e))
