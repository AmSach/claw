# Claw — Local AI Computer

**Not a fork. Not a clone. The same capabilities, running entirely on your hardware.**

Zo + Claude Code + Perplexity Browser + OpenClaw — locally, with BYOK or local models.

## What It Does

| Capability | Status |
|---|---|
| All Claude Code tools (bash, git, glob, grep, read_file/write_file, edit) | ✅ |
| Web browsing with headless Chrome (Playwright) | ✅ |
| Web search (DuckDuckGo) | ✅ |
| Perplexity-style web surfing (fill forms, click, type human-like) | ✅ |
| Persistent memory | ✅ |
| BYOK support (Anthropic, OpenAI, Groq, Cerebras, Ollama, OpenRouter) | ✅ |
| Local SQLite database | ✅ |
| Automations (RRULE scheduler) | ✅ |
| Skills system | ✅ |
| CLI chat interface | ✅ |
| Windows .exe installer | ✅ |
| Zo integrations (Gmail, Notion, etc.) | 🔜 deferred |
| Multi-modal vision | 🔜 soon |
| Mobile companion app | 🔜 later |

## Quick Start

```bash
# Clone
git clone https://github.com/your-org/claw.git
cd claw

# Install deps
pip install anthropic openai groq cerebras playwright python-dotenv
python -m playwright install chromium

# Add your BYOK
claw config add anthropic sk-ant-...

# Chat!
claw chat
```

## Architecture

```
claw/
├── agent/               # AI agent + tool system
│   ├── engine.py       # Core agent loop
│   ├── provider.py     # BYOK multi-provider
│   └── tools/          # 30+ tools (filesystem, bash, git, web, browser, search, memory)
├── browser/            # Playwright headless browser engine
├── storage/            # SQLite DB (conversations, memory, settings, BYOK keys)
├── cli/                # CLI entry point
├── server/             # Optional REST API server
│   └── ui/             # Web UI (future)
└── installer/          # Windows .exe builder
```

## BYOK Providers

```bash
claw config add anthropic sk-ant-...                    # claude-sonnet-4, claude-opus
claw config add openai sk-...                            # gpt-4o, gpt-4o-mini
claw config add groq sk-...                              # llama-3.3-70b
claw config add cerebras ey...                          # qwen-2.5-72b
claw config add openrouter sk-...                        # 100+ models
claw config add ollama                                   # local models (localhost:11434)
```

## Tool Examples

```
You> find all Python files in my project with "TODO" comments
You> open browser and go to github.com, login, create a repo
You> run a bash script that builds my project
You> what's in memory about my last project?
You> search the web for the latest AI news
You> browse to twitter.com and post a tweet
```

## Windows Installer

```bash
# Build .exe
python installer/build_exe.py

# Or use the batch installer
install.bat
```

## License

Open source (MIT). Built by Aman Sachan.
