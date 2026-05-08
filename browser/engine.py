#!/usr/bin/env python3
"""Browser Engine - Playwright-based headless browser for web interaction."""
import os, json, time
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

@dataclass
class BrowserConfig:
    headless: bool = True
    viewport_width: int = 1280
    viewport_height: int = 800
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    screenshot_dir: str = os.path.expanduser("~/.claw/screenshots")

class BrowserEngine:
    def __init__(self, config: BrowserConfig = None):
        self.config = config or BrowserConfig()
        self.playwright = None
        self.browser = None
        self.sessions: Dict[str, Any] = {}
        self._initialized = False

    def init(self):
        if self._initialized:
            return
        try:
            from playwright.sync_api import sync_playwright
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(headless=self.config.headless)
            os.makedirs(self.config.screenshot_dir, exist_ok=True)
            self._initialized = True
        except Exception as e:
            raise RuntimeError(f"Failed to init browser: {e}")

    def close(self):
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        self._initialized = False

    def new_session(self, session_id: str = None) -> "BrowserSession":
        self.init()
        sid = session_id or f"session_{int(time.time()*1000)}"
        ctx = self.browser.new_context(
            viewport={"width": self.config.viewport_width, "height": self.config.viewport_height},
            user_agent=self.config.user_agent
        )
        page = ctx.new_page()
        self.sessions[sid] = {"context": ctx, "page": page, "history": []}
        return BrowserSession(sid, self)

    def get_session(self, sid: str) -> Optional["BrowserSession"]:
        if sid in self.sessions:
            return BrowserSession(sid, self)
        return None

    def close_session(self, sid: str):
        if sid in self.sessions:
            self.sessions[sid]["context"].close()
            del self.sessions[sid]

class BrowserSession:
    def __init__(self, id: str, engine: BrowserEngine):
        self.id = id
        self.engine = engine
        self._page = None

    @property
    def page(self):
        s = self.engine.sessions.get(self.id)
        return s["page"] if s else None

    def goto(self, url: str, wait_until: str = "domcontentloaded") -> Dict[str, Any]:
        try:
            self.page.goto(url, wait_until=wait_until, timeout=15000)
            title = self.page.title()
            url = self.page.url
            return {"success": True, "url": url, "title": title}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def click(self, selector: str, timeout: int = 5000) -> Dict[str, Any]:
        try:
            self.page.wait_for_selector(selector, timeout=timeout)
            self.page.click(selector)
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": f"Click failed: {e}"}

    def fill(self, selector: str, value: str) -> Dict[str, Any]:
        try:
            self.page.wait_for_selector(selector, timeout=5000)
            self.page.fill(selector, value)
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": f"Fill failed: {e}"}

    def type_text(self, selector: str, text: str, delay: int = 50) -> Dict[str, Any]:
        try:
            self.page.wait_for_selector(selector, timeout=5000)
            self.page.click(selector)
            self.page.keyboard.type(text, delay=delay)
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def press(self, key: str) -> Dict[str, Any]:
        try:
            self.page.keyboard.press(key)
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_text(self, selector: str = "body") -> str:
        try:
            return self.page.text_content(selector) or ""
        except Exception:
            return ""

    def get_html(self, selector: str = None) -> str:
        try:
            if selector:
                return self.page.inner_html(selector) or ""
            return self.page.content()
        except Exception:
            return ""

    def screenshot(self, path: str = None) -> str:
        os.makedirs(self.engine.config.screenshot_dir, exist_ok=True)
        p = path or os.path.join(self.engine.config.screenshot_dir, f"{self.id}_{int(time.time())}.png")
        self.page.screenshot(path=p)
        return p

    def scroll(self, direction: str = "down", amount: int = 500) -> Dict[str, Any]:
        try:
            if direction == "down":
                self.page.mouse.wheel(0, amount)
            elif direction == "up":
                self.page.mouse.wheel(0, -amount)
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def wait(self, seconds: float = 1):
        time.sleep(seconds)

    def execute_js(self, script: str):
        return self.page.evaluate(script)

    def get_accessibility_tree(self) -> List[Dict]:
        snapshot = self.page.accessibility.snapshot()
        return snapshot or {}

    def get_all_elements(self) -> List[Dict]:
        tree = []
        try:
            elements = self.page.query_selector_all("a, button, input, select, textarea, [onclick], [role]")
            for el in elements:
                try:
                    tree.append({
                        "tag": el.evaluate("el => el.tagName"),
                        "text": (el.text_content() or "").strip()[:100],
                        "type": el.get_attribute("type") or "",
                        "placeholder": el.get_attribute("placeholder") or "",
                        "aria_label": el.get_attribute("aria-label") or "",
                        "href": el.get_attribute("href") or "",
                    })
                except Exception:
                    pass
        except Exception:
            pass
        return tree

_engine = None
def get_engine() -> BrowserEngine:
    global _engine
    if _engine is None:
        _engine = BrowserEngine()
    return _engine
