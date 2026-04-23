#!/usr/bin/env python3
"""Claw CLI - main command line interface."""
import sys, os, argparse, json
from storage.db import init_db, save_byok, list_byok, get_byok, create_conversation, list_conversations, get_messages
from storage.db import set_setting, get_setting, save_automation, list_automations, set_memory, get_memory, list_memory
from agent.engine import ClawAgent

def cmd_config(args):
    if args.sub == "add":
        save_byok(args.provider, args.key, args.models.split(",") if args.models else None, args.base_url)
        print(f"Added {args.provider} API key")
    elif args.sub == "list":
        for p in list_byok(): print(f"  {p}")
    elif args.sub == "remove":
        print("Use: claw config edit (future)")

def cmd_chat(args):
    from agent.provider import provider as p
    p.reload()
    agent = ClawAgent(provider=args.provider, model=args.model, workspace=args.workspace)
    print(f"Claw v1.0 | Provider: {agent.provider_name} | Model: {agent.model or 'default'}")
    messages = []
    while True:
        try:
            user = input("\nYou> ").strip()
            if not user: continue
            if user.lower() in ("exit", "quit", "q"): break
            if user == "/new":
                messages = []; print("New conversation."); continue
            if user.startswith("/"):
                parts = user.split(" ", 1)
                if parts[0] == "/s":
                    messages.append({"role": "user", "content": parts[1]})
                    resp = agent.chat(messages)
                    if "error" in resp: print(f"ERROR: {resp['error']}")
                    else: print(f"\n{resp.get('content','')}")
                continue
            messages.append({"role": "user", "content": user})
            resp = agent.chat(messages)
            if "error" in resp:
                print(f"ERROR: {resp['error']}"); continue
            content = resp.get("content", "")
            if isinstance(content, list):
                for b in content:
                    if b.get("type") == "text": print(f"\nClaw> {b['text']}")
            else: print(f"\nClaw> {content}")
            messages.append({"role": "assistant", "content": str(content)})
        except KeyboardInterrupt: print("\n"); break
        except Exception as e: print(f"Error: {e}")

def cmd_memory(args):
    if args.sub == "set": set_memory(args.key, args.value); print(f"Set {args.key}")
    elif args.sub == "get": print(get_memory(args.key) or "(not found)")
    elif args.sub == "list":
        for e in list_memory(): print(f"  {e['key']}: {e['value'][:50]}")

def cmd_conversations(args):
    for c in list_conversations(): print(f"  {c['id'][:8]}... | {c['title']} | {c['updated_at']}")

def cmd_automation(args):
    if args.sub == "add":
        aid = save_automation(args.name, args.instruction, args.rrule)
        print(f"Automation saved: {aid[:8]}...")

def main():
    init_db()
    parser = argparse.ArgumentParser(prog="claw", description="Claw - Local AI Computer")
    sub = parser.add_subparsers()
    p = sub.add_parser("config", help="Manage API keys"); p.add_argument("sub", nargs="?", default="list")
    p.add_argument("--provider", "-p"); p.add_argument("--key", "-k"); p.add_argument("--models"); p.add_argument("--base-url")
    p.set_defaults(func=cmd_config)
    c = sub.add_parser("chat", help="Start chat session"); c.add_argument("--provider", "-p", default="anthropic")
    c.add_argument("--model", "-m"); c.add_argument("--workspace", "-w"); c.set_defaults(func=cmd_chat)
    m = sub.add_parser("memory", help="Manage memory"); m.add_argument("sub", nargs="?", default="list")
    m.add_argument("--key"); m.add_argument("--value"); m.set_defaults(func=cmd_memory)
    lc = sub.add_parser("conversations", help="List conversations"); lc.set_defaults(func=cmd_conversations)
    a = sub.add_parser("automation", help="Manage automations"); a.add_argument("sub", nargs="?", default="list")
    a.add_argument("--name"); a.add_argument("--instruction"); a.add_argument("--rrule"); a.set_defaults(func=cmd_automation)
    args = parser.parse_args()
    if hasattr(args, "func"): args.func(args)
    else: parser.print_help()

if __name__ == "__main__": main()
