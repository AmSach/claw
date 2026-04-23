#!/usr/bin/env python3
"""Git tools."""
import subprocess, os
from .registry import tool, ToolContext, ToolResult

WORKSPACE = os.environ.get("CLAW_WORKSPACE", os.path.expanduser("~/claw_workspace"))

def _git(args, ctx, subcmd):
    try:
        result = subprocess.run(["git"] + subcmd, capture_output=True, text=True, cwd=WORKSPACE, timeout=30)
        return ToolResult(success=result.returncode == 0, content=result.stdout + result.stderr,
                         metadata={"exit": result.returncode})
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("git_status", "Show git working tree status", {}, {"readOnlyHint": True})
def git_status(args, ctx): return _git(args, ctx, ["status", "-u"])

@tool("git_log", "Show recent commit history",
      {"count": {"type": "integer", "description": "Number of commits"}},
      {"readOnlyHint": True})
def git_log(args, ctx): return _git(args, ctx, ["log", f"-{args.get('count', 10)}", "--oneline"])

@tool("git_diff", "Show uncommitted changes",
      {"file": {"type": "string"}},
      {"readOnlyHint": True})
def git_diff(args, ctx):
    f = ["--", args["file"]] if args.get("file") else []
    return _git(args, ctx, ["diff"] + f)

@tool("git_branch", "List all branches", {}, {"readOnlyHint": True})
def git_branch(args, ctx): return _git(args, ctx, ["branch", "-a"])

@tool("git_commit", "Commit staged changes with message",
      {"message": {"type": "string"}},
      {"destructiveHint": False})
def git_commit(args, ctx): return _git(args, ctx, ["commit", "-m", args["message"]])

@tool("git_push", "Push commits to remote",
      {"remote": {"type": "string"}, "branch": {"type": "string"}},
      {"destructiveHint": False})
def git_push(args, ctx):
    remote = args.get("remote", "origin")
    branch = args.get("branch", "")
    return _git(args, ctx, ["push", remote] + ([branch] if branch else []))

@tool("git_pull", "Pull from remote", {}, {"destructiveHint": False})
def git_pull(args, ctx): return _git(args, ctx, ["pull"])

@tool("git_stage", "Stage files for commit",
      {"files": {"type": "array", "items": {"type": "string"}, "description": "Files to stage"}},
      {"destructiveHint": False})
def git_stage(args, ctx): return _git(args, ctx, ["add"] + args.get("files", ["."]))

@tool("git_stash", "Stash or unstash changes",
      {"action": {"type": "string", "enum": ["push", "pop", "list", "drop"]}},
      {"destructiveHint": False})
def git_stash(args, ctx):
    action = args.get("action", "push")
    return _git(args, ctx, ["stash"] + (["pop"] if action == "pop" else ["push"] if action == "push" else []))
