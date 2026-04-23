#!/usr/bin/env python3
"""Filesystem tools."""
import os, re, glob as g, json
from pathlib import Path
from .registry import tool, ToolContext, ToolResult

WORKSPACE = os.environ.get("CLAW_WORKSPACE", os.path.expanduser("~/claw_workspace"))

def _resolve(path: str) -> str:
    p = os.path.expanduser(path)
    if not os.path.isabs(p):
        p = os.path.join(WORKSPACE, path)
    return p

@tool("read_file", "Read file contents, optionally line range",
      {"path": {"type": "string"}, "line_start": {"type": "integer"}, "line_end": {"type": "integer"}},
      {"readOnlyHint": True})
def read_file(args, ctx):
    path = _resolve(args["path"])
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        s = max(0, (args.get("line_start", 1) or 1) - 1)
        e = args.get("line_end", len(lines))
        return ToolResult(success=True, content="".join(lines[s:e]), metadata={"total_lines": len(lines)})
    except FileNotFoundError:
        return ToolResult(success=False, error=f"File not found: {path}")
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("read_multiple_files", "Read multiple files at once",
      {"paths": {"type": "array", "items": {"type": "string"}}},
      {"readOnlyHint": True})
def read_multiple_files(args, ctx):
    results = []
    for p in args.get("paths", []):
        path = _resolve(p)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                results.append(f"=== {path} ===\n{f.read()[:2000]}")
        except Exception as e:
            results.append(f"=== {path} === ERROR: {e}")
    return ToolResult(success=True, content="\n\n".join(results))

@tool("write_file", "Write or create a file",
      {"path": {"type": "string"}, "content": {"type": "string"}, "append": {"type": "boolean"}},
      {"destructiveHint": True})
def write_file(args, ctx):
    path = _resolve(args["path"])
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    mode = "a" if args.get("append") else "w"
    try:
        with open(path, mode, encoding="utf-8") as f:
            f.write(args["content"])
        return ToolResult(success=True, content=f"Wrote {len(args['content'])} chars to {path}")
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("create_directory", "Create directory and parents",
      {"path": {"type": "string"}})
def create_directory(args, ctx):
    try:
        os.makedirs(_resolve(args["path"]), exist_ok=True)
        return ToolResult(success=True, content=f"Created: {args['path']}")
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("glob", "Find files matching glob pattern",
      {"pattern": {"type": "string"}, "base": {"type": "string"}},
      {"readOnlyHint": True})
def glob(args, ctx):
    base = _resolve(args.get("base", "."))
    try:
        matches = g.glob(args["pattern"], root=base, recursive=True)
        return ToolResult(success=True, content=json.dumps(matches), metadata={"count": len(matches)})
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("grep", "Search text in files with regex",
      {"pattern": {"type": "string"}, "paths": {"type": "array", "items": {"type": "string"}}, "case_sensitive": {"type": "boolean"}},
      {"readOnlyHint": True})
def grep(args, ctx):
    pat = re.compile(args["pattern"], 0 if args.get("case_sensitive") else re.IGNORECASE)
    results = []
    for fp in args.get("paths", []):
        path = _resolve(fp)
        if not os.path.isfile(path): continue
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                for i, line in enumerate(f, 1):
                    if pat.search(line): results.append(f"{path}:{i}: {line.rstrip()}")
        except Exception as e:
            results.append(f"{path}: ERROR: {e}")
    return ToolResult(success=True, content="\n".join(results), metadata={"matches": len(results)})

@tool("list_directory", "List directory contents",
      {"path": {"type": "string"}, "recursive": {"type": "boolean"}},
      {"readOnlyHint": True})
def list_directory(args, ctx):
    path = _resolve(args["path"])
    try:
        if args.get("recursive"):
            out = []
            for root, dirs, files in os.walk(path):
                for d in dirs: out.append(f"[DIR]  {os.path.relpath(os.path.join(root,d), path)}")
                for f in files: out.append(f"[FILE] {os.path.relpath(os.path.join(root,f), path)}")
            return ToolResult(success=True, content="\n".join(out) or "(empty)")
        return ToolResult(success=True, content="\n".join(os.listdir(path)))
    except Exception as e:
        return ToolResult(success=False, error=str(e))

@tool("file_info", "Get file metadata",
      {"path": {"type": "string"}},
      {"readOnlyHint": True})
def file_info(args, ctx):
    import mimetypes
    path = _resolve(args["path"])
    try:
        s = os.stat(path)
        return ToolResult(success=True, content=json.dumps({
            "size": s.st_size, "created": s.st_ctime, "modified": s.st_mtime,
            "is_dir": os.path.isdir(path), "mime": mimetypes.guess_type(path)[0]
        }))
    except Exception as e:
        return ToolResult(success=False, error=str(e))
