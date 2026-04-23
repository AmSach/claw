#!/usr/bin/env bun
/**
 * Claw — Local AI Computer
 * Fork of Zo + Claude Code capabilities, running entirely local.
 * 
 * Supports: BYOK (Anthropic/OpenAI/Groq/Cerebras/OpenRouter/custom)
 *           Local models via Ollama
 */

import { Database } from "bun:sqlite";
import { randomUUID } from "node:crypto";
import { readFile, writeFile, mkdir, readdir, stat, rm } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "path";

const DB_PATH = path.join(process.env.HOME ?? "/tmp", ".claw/claw.db");

let _db: Database | null = null;

export function getDb(): Database {
  if (!_db) {
    _db = new Database(DB_PATH);
    initSchema(_db);
  }
  return _db;
}

function initSchema(db: Database) {
  db.run(`CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY, title TEXT, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
  )`);
  db.run(`CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY, conversation_id TEXT NOT NULL, role TEXT NOT NULL,
    content TEXT NOT NULL, tool_calls TEXT, tool_results TEXT, created_at INTEGER NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
  )`);
  db.run(`CREATE TABLE IF NOT EXISTS agent_memory (
    id TEXT PRIMARY KEY, key TEXT NOT NULL UNIQUE, value TEXT NOT NULL,
    created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
  )`);
  db.run(`CREATE TABLE IF NOT EXISTS byok_keys (
    provider TEXT PRIMARY KEY, api_key TEXT NOT NULL, models TEXT, created_at INTEGER NOT NULL
  )`);
  db.run(`CREATE TABLE IF NOT EXISTS automations (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, instruction TEXT NOT NULL,
    rrule TEXT NOT NULL, enabled INTEGER DEFAULT 1, last_run INTEGER, next_run INTEGER, created_at INTEGER NOT NULL
  )`);
  db.run(`CREATE TABLE IF NOT EXISTS skills (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT, enabled INTEGER DEFAULT 1, created_at INTEGER NOT NULL
  )`);
  db.run(`CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY, value TEXT NOT NULL
  )`);
  db.run(`CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id)`);
}

// ── Conversations ────────────────────────────────────────────────────────────────

export function createConversation(id: string, title = "New Chat"): void {
  const now = Date.now();
  getDb().prepare(`INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)`).run(id, title, now, now);
}

export function listConversations(limit = 50) {
  return getDb().prepare(`SELECT * FROM conversations ORDER BY updated_at DESC LIMIT ?`).all(limit);
}

export function getConversation(id: string) {
  return getDb().prepare(`SELECT * FROM conversations WHERE id = ?`).get(id);
}

export function updateConversationTimestamp(id: string) {
  getDb().prepare(`UPDATE conversations SET updated_at = ? WHERE id = ?`).run(Date.now(), id);
}

// ── Messages ───────────────────────────────────────────────────────────────────────

export function saveMessage(msg: {
  id: string; conversation_id: string; role: string; content: string;
  tool_calls?: object[]; tool_results?: object[];
}) {
  const now = Date.now();
  getDb().prepare(`INSERT INTO messages (id, conversation_id, role, content, tool_calls, tool_results, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)`).run(
    msg.id, msg.conversation_id, msg.role, msg.content,
    msg.tool_calls ? JSON.stringify(msg.tool_calls) : null,
    msg.tool_results ? JSON.stringify(msg.tool_results) : null, now
  );
  updateConversationTimestamp(msg.conversation_id);
}

export function getConversationMessages(conversationId: string, limit = 200) {
  return getDb().prepare(`SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC LIMIT ?`).all(conversationId, limit);
}

// ── Memory ───────────────────────────────────────────────────────────────────────

export function setMemory(key: string, value: string): void {
  const db = getDb();
  const now = Date.now();
  const existing = db.prepare(`SELECT id FROM agent_memory WHERE key = ?`).get(key);
  if (existing) {
    db.prepare(`UPDATE agent_memory SET value = ?, updated_at = ? WHERE key = ?`).run(value, now, key);
  } else {
    db.prepare(`INSERT INTO agent_memory (id, key, value, created_at, updated_at) VALUES (?, ?, ?, ?, ?)`).run(randomUUID(), key, value, now, now);
  }
}

export function getMemory(key: string): string | null {
  const row: any = getDb().prepare(`SELECT value FROM agent_memory WHERE key = ?`).get(key);
  return row ? row.value : null;
}

export function listMemory(): { key: string; value: string }[] {
  return getDb().prepare(`SELECT key, value FROM agent_memory ORDER BY updated_at DESC`).all() as any[];
}

// ── BYOK ───────────────────────────────────────────────────────────────────────

export function saveByokKey(provider: string, apiKey: string, models?: string[]): void {
  const db = getDb();
  const existing = db.prepare(`SELECT provider FROM byok_keys WHERE provider = ?`).get(provider);
  if (existing) {
    db.prepare(`UPDATE byok_keys SET api_key = ?, models = ? WHERE provider = ?`).run(apiKey, models ? JSON.stringify(models) : null, provider);
  } else {
    db.prepare(`INSERT INTO byok_keys (provider, api_key, models, created_at) VALUES (?, ?, ?, ?)`).run(provider, apiKey, models ? JSON.stringify(models) : null, Date.now());
  }
}

export function getByokKey(provider: string): { api_key: string; models?: string[] } | null {
  const row: any = getDb().prepare(`SELECT * FROM byok_keys WHERE provider = ?`).get(provider);
  if (!row) return null;
  return { api_key: row.api_key, models: row.models ? JSON.parse(row.models) : undefined };
}

export function listByokProviders(): string[] {
  return getDb().prepare(`SELECT provider FROM byok_keys`).all().map((r: any) => r.provider);
}

export function deleteByokKey(provider: string): void {
  getDb().prepare(`DELETE FROM byok_keys WHERE provider = ?`).run(provider);
}

// ── Automations ────────────────────────────────────────────────────────────────

export function createAutomationEntry(id: string, name: string, instruction: string, rrule: string): void {
  const now = Date.now();
  getDb().prepare(`INSERT INTO automations (id, name, instruction, rrule, enabled, created_at) VALUES (?, ?, ?, ?, 1, ?)`).run(id, name, instruction, rrule, now);
}

export function listAutomations(): any[] {
  return getDb().prepare(`SELECT * FROM automations ORDER BY created_at DESC`).all();
}

export function updateAutomationRun(id: string, lastRun: number, nextRun: number): void {
  getDb().prepare(`UPDATE automations SET last_run = ?, next_run = ? WHERE id = ?`).run(lastRun, nextRun, id);
}

export function setAutomationEnabled(id: string, enabled: boolean): void {
  getDb().prepare(`UPDATE automations SET enabled = ? WHERE id = ?`).run(enabled ? 1 : 0, id);
}

// ── Settings ───────────────────────────────────────────────────────────────────

export function getSetting(key: string, fallback = ""): string {
  const row: any = getDb().prepare(`SELECT value FROM settings WHERE key = ?`).get(key);
  return row ? row.value : fallback;
}

export function setSetting(key: string, value: string): void {
  const db = getDb();
  const existing = db.prepare(`SELECT key FROM settings WHERE key = ?`).get(key);
  if (existing) {
    db.prepare(`UPDATE settings SET value = ? WHERE key = ?`).run(value, key);
  } else {
    db.prepare(`INSERT INTO settings (key, value) VALUES (?, ?)`).run(key, value);
  }
}

// ── Skills ────────────────────────────────────────────────────────────────────

export function listSkills(): any[] {
  return getDb().prepare(`SELECT * FROM skills WHERE enabled = 1`).all();
}

export function saveSkill(id: string, name: string, description: string): void {
  const now = Date.now();
  const existing = getDb().prepare(`SELECT id FROM skills WHERE id = ?`).get(id);
  if (existing) {
    getDb().prepare(`UPDATE skills SET name = ?, description = ? WHERE id = ?`).run(name, description, id);
  } else {
    getDb().prepare(`INSERT INTO skills (id, name, description, enabled, created_at) VALUES (?, ?, ?, 1, ?)`).run(id, name, description, now);
  }
}

// ── Init dirs ─────────────────────────────────────────────────────────────────

export async function ensureDirs() {
  const clawDir = path.join(process.env.HOME ?? "/tmp", ".claw");
  const dirs = [clawDir, path.join(clawDir, "skills"), path.join(clawDir, "workspace")];
  for (const d of dirs) {
    if (!existsSync(d)) await mkdir(d, { recursive: true });
  }
  return clawDir;
}
