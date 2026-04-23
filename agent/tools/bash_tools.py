#!/usr/bin/env python3
"""Bash tools - shell commands."""
import subprocess, os, shlex
from .registry import tool, ToolContext, ToolResult

WORKSPACE = os.environ.get("CLAW_WORKSPACE", os.path.expanduser("~/claw_workspace"))

@tool("bash", "Execute a shell command and return output",
      {"command": {"type": "string", "description": "Shell command to execute"}, "timeout": {"type": "integer", "description": "Max seconds to wait"}},
      {"destructiveHint": False, "idempotentHint": False})
def bash(args, ctx: ToolContext) -> ToolResult:
    cmd = args["command"]
    timeout = args.get("timeout", 30)
    cwd = WORKSPACE
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd, timeout=timeout)
        output = f"[EXIT {result.returncode}]\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
        return ToolResult(success=result.returncode == 0, content=output,
                         metadata={"exit_code": result.returncode})
    except subprocess.TimeoutExpired:
        return ToolResult(success=False, error=f"Command timed out after {timeout}s")
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("bash_script", "Write and execute a multi-line script file",
      {"script": {"type": "string", "description": "Script content"}, "lang": {"type": "string", "description": "bash, python, node, etc."}},
      {"destructiveHint": False})
def bash_script(args, ctx: ToolContext) -> ToolResult:
    script = args["script"]
    lang = args.get("lang", "bash")
    suffix = {"bash": "sh", "python": "py", "node": "js", "ruby": "rb"}.get(lang, "sh")
    import tempfile
    fd, path = tempfile.mkstemp(suffix=suffix)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(script)
        result = subprocess.run(["bash" if lang=="bash" else lang, path],
                               capture_output=True, text=True, timeout=60)
        return ToolResult(success=result.returncode == 0, content=f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}")
    except Exception as e:
        return ToolResult(success=False, error=str(e))
    finally:
        os.unlink(path)
