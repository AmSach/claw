#!/usr/bin/env python3
"""Claw Agent Engine - full agent loop with tool calling and BYOK."""
import os, json, time, re
from typing import List, Dict, Any
from .provider import BYOKProvider
from storage.db import save_message, get_messages
from .tools.registry import ToolContext

WORKSPACE = os.environ.get("CLAW_WORKSPACE", os.path.expanduser("~/claw_workspace"))

class ClawAgent:
    def __init__(self, provider="anthropic", model=None, system_prompt=None, workspace=None):
        self.provider_obj = BYOKProvider()
        self.provider_name = provider
        self.model = model
        self.workspace = workspace or WORKSPACE
        self.system = system_prompt or self._default_system()
        self.tools = self._build_tool_funcs()
        os.makedirs(self.workspace, exist_ok=True)

    def _default_system(self):
        return """You are Claw, a powerful AI computer assistant that can:
- Read, write, edit files and run shell commands
- Use git for version control
- Browse the web and fill forms like a human
- Search the web and fetch pages
- Store and retrieve persistent memory
- Run code in multiple languages

When using tools, use them precisely with correct arguments. After getting results, continue or respond.
Be concise and show actual outputs (file paths, command results, etc.)."""

    def _build_tool_funcs(self):
        funcs = {}
        # filesystem
        from .tools.filesystem import read_file, write_file, glob, grep, list_directory, file_info, create_directory, read_multiple_files
        from .tools.bash_tools import bash, bash_script
        from .tools.git_tools import git_status, git_log, git_diff, git_branch, git_commit, git_push, git_pull, git_stage, git_stash
        from .tools.web_tools import web_fetch, download_file, http_request
        from .tools.browser_tools import (browser_navigate, browser_click, browser_fill, browser_type,
            browser_get_text, browser_get_html, browser_screenshot, browser_elements, browser_press, browser_scroll, browser_wait, browser_execute)
        from .tools.search_tools import web_search, ddg_instant_answer
        from .tools.memory_tools import memory_set, memory_get, memory_list, memory_search
        for f in [read_file, write_file, glob, grep, list_directory, file_info, create_directory, read_multiple_files,
                 bash, bash_script, git_status, git_log, git_diff, git_branch, git_commit, git_push, git_pull, git_stage, git_stash,
                 web_fetch, download_file, http_request, browser_navigate, browser_click, browser_fill, browser_type,
                 browser_get_text, browser_get_html, browser_screenshot, browser_elements, browser_press, browser_scroll,
                 browser_wait, browser_execute, web_search, ddg_instant_answer, memory_set, memory_get, memory_list, memory_search]:
            fname = f.__name__
            if hasattr(f, '__tool_name__'):
                fname = f.__tool_name__
            funcs[fname] = f
        return funcs

    def _build_toolspec(self):
        specs = []
        from .tools.registry import _global_registry
        for t in _global_registry.list():
            specs.append({
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "input_schema": {"type": "object", "properties": t["input_schema"].get("properties", {})}
                }
            })
        return specs

    def _ctx(self, conv_id=""):
        return ToolContext(user_id="local", conversation_id=conv_id,
                          workspace_path=self.workspace, conversation_history=[])

    def chat(self, messages: List[Dict], conv_id=None) -> Dict[str, Any]:
        cfg = self.provider_obj.get_config(self.provider_name)
        if not cfg:
            return {"error": f"No API key for '{self.provider_name}'. Add one: claw config add {self.provider_name} <KEY>"}
        tools = self._build_toolspec()
        # Build API messages
        api_msgs = [{"role": "system", "content": self.system}]
        for m in messages:
            api_msgs.append({"role": m["role"], "content": m["content"]})
        resp = self.provider_obj.chat(self.provider_name, api_msgs, self.model, tools=tools)
        if "error" in resp:
            return resp
        return self._parse_response(resp, messages, conv_id)

    def _parse_response(self, resp, messages, conv_id):
        content = resp.get("content", [])
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        tool_results = []
        text_parts = []
        for block in content:
            if block.get("type") == "text":
                text_parts.append(block["text"])
            elif block.get("type") == "tool_use":
                tname = block["name"]
                targs = block.get("input", {})
                if tname in self.tools:
                    ctx = self._ctx(conv_id)
                    result = self.tools[tname](targs, ctx)
                    if hasattr(result, 'content'):
                        tool_results.append({"tool": tname, "args": targs, "result": result.content})
                    else:
                        tool_results.append({"tool": tname, "args": targs, "result": str(result)})
        if tool_results:
            messages.append({"role": "user", "content": "Tool results:\n" + json.dumps(tool_results, indent=2)})
            resp2 = self.provider_obj.chat(self.provider_name,
                                          [{"role":"system","content":self.system}] + messages,
                                          self.model)
            if "error" not in resp2:
                content = resp2.get("content", [])
                if isinstance(content, str):
                    return {"content": content, "tool_results": tool_results}
                return {"content": content, "tool_results": tool_results}
        return {"content": "\n".join(text_parts) if text_parts else str(content)}

def main():
    import argparse
    p = argparse.ArgumentParser(prog="claw", description="Claw - Local AI Computer")
    p.add_argument("--provider", "-p", default="anthropic")
    p.add_argument("--model", "-m")
    p.add_argument("--workspace", "-w")
    args = p.parse_args()
    agent = ClawAgent(provider=args.provider, model=args.model, workspace=args.workspace)
    print("Claw v1.0 — Local AI Computer")
    print(f"Provider: {agent.provider_name} | Workspace: {agent.workspace}")
    print("Type 'exit' to quit\n")
    messages = []
    while True:
        try:
            user = input("You> ")
            if user.lower() in ("exit", "quit"): break
            if not user.strip(): continue
            messages.append({"role": "user", "content": user})
            resp = agent.chat(messages)
            if "error" in resp:
                print(f"Claw> ERROR: {resp['error']}\n")
                continue
            content = resp.get("content", "")
            print(f"Claw> {content}\n")
            messages.append({"role": "assistant", "content": content})
        except KeyboardInterrupt:
            print("\nClaw> Bye!")
            break
        except Exception as e:
            print(f"Error: {e}")
            import traceback; traceback.print_exc()
