#!/usr/bin/env python3
"""BYOK Provider - supports Anthropic, OpenAI, Groq, Cerebras, Ollama, custom endpoints."""
import os, json, time
from typing import Optional, Dict, Any, List

class BYOKProvider:
    def __init__(self):
        self.providers = {}
        self._load_keys()

    def _load_keys(self):
        from storage.db import get_byok, list_byok
        for p in list_byok():
            self.providers[p] = get_byok(p)

    def reload(self):
        self._load_keys()

    def get_config(self, provider: str) -> Optional[Dict]:
        return self.providers.get(provider)

    def add_key(self, provider: str, api_key: str, models: List[str] = None, base_url: str = None):
        from storage.db import save_byok
        save_byok(provider, api_key, models, base_url)
        self.providers[provider] = {"provider": provider, "api_key": api_key,
                                    "models": models, "base_url": base_url}

    def remove_key(self, provider: str):
        pass  # future

    def chat(self, provider: str, messages: List[Dict], model: str = None,
             max_tokens: int = 4096, temperature: float = 0.7, **kwargs) -> Dict[str, Any]:
        cfg = self.get_config(provider)
        if not cfg or not cfg.get("api_key"):
            return {"error": f"No API key for {provider}"}

        api_key = cfg["api_key"]
        base_url = cfg.get("base_url")

        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

        if provider == "anthropic":
            url = base_url or "https://api.anthropic.com/v1/messages"
            headers["x-api-key"] = api_key
            headers["anthropic-version"] = "2023-06-01"
            body = {"model": model or "claude-sonnet-4-20250514",
                    "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
            body.update(kwargs)
            resp = self._post(url, headers, body)
            return resp

        elif provider == "openai":
            url = f"{base_url or 'https://api.openai.com/v1'}/chat/completions"
            body = {"model": model or "gpt-4o", "messages": messages,
                    "max_tokens": max_tokens, "temperature": temperature}
            body.update(kwargs)
            resp = self._post(url, headers, body)
            return resp

        elif provider in ("groq", "cerebras", "openrouter"):
            url = f"{base_url or self._default_url(provider)}/chat/completions"
            body = {"model": model or self._default_model(provider),
                    "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
            body.update(kwargs)
            resp = self._post(url, headers, body)
            return resp

        elif provider == "ollama":
            url = f"{base_url or 'http://localhost:11434'}/api/chat"
            body = {"model": model or "llama3", "messages": messages, "options": {"temperature": temperature}}
            body.update(kwargs)
            resp = self._post(url, headers, body)
            return resp

        else:
            return {"error": f"Unknown provider: {provider}"}

    def _default_url(self, p):
        return {"groq": "https://api.groq.com/openai/v1",
                "cerebras": "https://api.cerebras.ai/v1",
                "openrouter": "https://openrouter.ai/api/v1"}.get(p, "")

    def _default_model(self, p):
        return {"groq": "llama-3.3-70b-versatile", "cerebras": "qwen-2.5-72b",
                "openrouter": "anthropic/claude-sonnet-4"}.get(p, "")

    def _post(self, url: str, headers: Dict, body: Dict, timeout=60) -> Dict:
        import urllib.request, urllib.error
        try:
            data = json.dumps(body).encode()
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            return {"error": f"HTTP {e.code}: {e.read().decode()}"}
        except Exception as e:
            return {"error": str(e)}

provider = BYOKProvider()
