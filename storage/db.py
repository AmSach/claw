#!/usr/bin/env python3
"""Claw Core Storage Layer - SQLite with full workspace support."""
import sqlite3, json, time, uuid, os
from pathlib import Path
from typing import Optional, Any, List, Dict

DB_PATH = os.path.expanduser("~/.claw/claw.db")

def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY, title TEXT DEFAULT 'New Chat',
            created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL,
            role TEXT NOT NULL, content TEXT NOT NULL,
            tool_calls TEXT, tool_results TEXT, model TEXT,
            created_at INTEGER NOT NULL,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        );
        CREATE TABLE IF NOT EXISTS agent_memory (
            id TEXT PRIMARY KEY, key TEXT UNIQUE NOT NULL,
            value TEXT NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS workspace_files (
            id TEXT PRIMARY KEY, path TEXT UNIQUE NOT NULL,
            content TEXT, encoding TEXT DEFAULT 'utf-8',
            created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS automations (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, instruction TEXT NOT NULL,
            rrule TEXT NOT NULL, enabled INTEGER DEFAULT 1,
            last_run INTEGER, next_run INTEGER, created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS byok_keys (
            provider TEXT PRIMARY KEY, api_key TEXT NOT NULL,
            models TEXT, base_url TEXT, created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS skills (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT,
            enabled INTEGER DEFAULT 1, source TEXT, created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at INTEGER NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id);
    """)
    conn.commit()
    return conn

def now(): return int(time.time() * 1000)

# Conversation ops
def create_conversation(title="New Chat") -> str:
    conn = get_db()
    cid = str(uuid.uuid4())
    conn.execute("INSERT INTO conversations (id,title,created_at,updated_at) VALUES (?,?,?,?)",
                 (cid, title, now(), now()))
    conn.commit()
    return cid

def list_conversations(limit=50) -> List[Dict]:
    conn = get_db()
    return [dict(r) for r in conn.execute(
        "SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?", (limit,)).fetchall()]

def get_conversation(cid: str) -> Optional[Dict]:
    conn = get_db()
    return dict(conn.execute("SELECT * FROM conversations WHERE id=?", (cid,)).fetchone())

# Message ops
def save_message(conv_id: str, role: str, content: str,
                 tool_calls=None, tool_results=None, model=None) -> str:
    conn = get_db()
    mid = str(uuid.uuid4())
    conn.execute("""INSERT INTO messages (id,conversation_id,role,content,tool_calls,tool_results,model,created_at)
                     VALUES (?,?,?,?,?,?,?,?)""",
                 (mid, conv_id, role, content,
                  json.dumps(tool_calls) if tool_calls else None,
                  json.dumps(tool_results) if tool_results else None,
                  model, now()))
    conn.execute("UPDATE conversations SET updated_at=? WHERE id=?", (now(), conv_id))
    conn.commit()
    return mid

def get_messages(conv_id: str, limit=100) -> List[Dict]:
    conn = get_db()
    return [dict(r) for r in conn.execute(
        "SELECT * FROM messages WHERE conversation_id=? ORDER BY created_at ASC LIMIT ?",
        (conv_id, limit)).fetchall()]

# Memory ops
def set_memory(key: str, value: str):
    conn = get_db()
    conn.execute("""INSERT INTO agent_memory (id,key,value,created_at,updated_at)
                     VALUES (?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
                 (str(uuid.uuid4()), key, value, now(), now()))
    conn.commit()

def get_memory(key: str) -> Optional[str]:
    conn = get_db()
    row = conn.execute("SELECT value FROM agent_memory WHERE key=?", (key,)).fetchone()
    return row["value"] if row else None

def list_memory() -> List[Dict]:
    conn = get_db()
    return [dict(r) for r in conn.execute("SELECT * FROM agent_memory ORDER BY updated_at DESC").fetchall()]

# BYOK ops
def save_byok(provider: str, api_key: str, models=None, base_url=None):
    conn = get_db()
    conn.execute("""INSERT INTO byok_keys (provider,api_key,models,base_url,created_at)
                     VALUES (?,?,?,?,?) ON CONFLICT(provider) DO UPDATE SET api_key=excluded.api_key, models=excluded.models, base_url=excluded.base_url""",
                 (provider, api_key, json.dumps(models) if models else None, base_url, now()))
    conn.commit()

def get_byok(provider: str) -> Optional[Dict]:
    conn = get_db()
    row = conn.execute("SELECT * FROM byok_keys WHERE provider=?", (provider,)).fetchone()
    return dict(row) if row else None

def list_byok() -> List[str]:
    conn = get_db()
    return [r["provider"] for r in conn.execute("SELECT provider FROM byok_keys").fetchall()]

# Settings
def set_setting(key: str, value: str):
    conn = get_db()
    conn.execute("""INSERT INTO settings (key,value,updated_at) VALUES (?,?,?)
                     ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at""",
                 (key, value, now()))
    conn.commit()

def get_setting(key: str, default=None) -> str:
    conn = get_db()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default

# Automation ops
def save_automation(name: str, instruction: str, rrule: str, enabled=1) -> str:
    conn = get_db()
    aid = str(uuid.uuid4())
    conn.execute("""INSERT INTO automations (id,name,instruction,rrule,enabled,created_at)
                     VALUES (?,?,?,?,?,?)""", (aid, name, instruction, rrule, enabled, now()))
    conn.commit()
    return aid

def list_automations() -> List[Dict]:
    conn = get_db()
    return [dict(r) for r in conn.execute("SELECT * FROM automations ORDER BY created_at DESC").fetchall()]

def update_automation_run(aid: str, last_run: int, next_run: int):
    conn = get_db()
    conn.execute("UPDATE automations SET last_run=?, next_run=? WHERE id=?", (last_run, next_run, aid))
    conn.commit()
