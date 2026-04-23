#!/usr/bin/env python3
"""Claw REST API server with web UI."""
import os, json
from typing import List
from storage.db import init_db, create_conversation, list_conversations, get_messages, save_message
from storage.db import save_byok, list_byok, get_byok, get_setting, set_setting, save_automation, list_automations
from storage.db import set_memory, get_memory, list_memory
from agent.engine import ClawAgent

def create_app():
    from flask import Flask, request, jsonify, send_from_directory
    app = Flask(__name__, static_folder="ui/dist", static_url_path="")

    init_db()

    @app.route("/api/health")
    def health(): return jsonify({"status": "ok", "version": "1.0.0"})

    @app.route("/api/conversations", methods=["GET", "POST"])
    def conversations():
        if request.method == "POST":
            cid = create_conversation(request.json.get("title", "New Chat"))
            return jsonify({"id": cid})
        return jsonify(list_conversations())

    @app.route("/api/conversations/<cid>")
    def conv(cid): return jsonify(get_messages(cid))

    @app.route("/api/chat", methods=["POST"])
    def chat():
        data = request.json
        messages = data.get("messages", [])
        provider = data.get("provider", "anthropic")
        model = data.get("model")
        conv_id = data.get("conversation_id")
        agent = ClawAgent(provider=provider, model=model)
        resp = agent.chat(messages, conv_id)
        if conv_id and "error" not in resp:
            content = resp.get("content", "")
            if isinstance(content, list):
                for b in content:
                    if b.get("type") == "text":
                        save_message(conv_id, "assistant", b["text"])
            else:
                save_message(conv_id, "assistant", str(content))
        return jsonify(resp)

    @app.route("/api/tools")
    def tools():
        from agent.tools.registry import get_registry
        return jsonify(get_registry().list())

    @app.route("/api/tools/execute", methods=["POST"])
    def execute_tool():
        from agent.tools.registry import get_registry
        from agent.tools.registry import ToolContext
        data = request.json
        reg = get_registry()
        ctx = ToolContext(workspace_path=os.environ.get("CLAW_WORKSPACE","~/claw_workspace"))
        result = reg.execute(data["name"], data.get("args", {}), ctx)
        return jsonify({"success": result.success, "content": result.content, "error": result.error})

    @app.route("/api/config", methods=["GET", "POST"])
    def config():
        if request.method == "POST":
            cfg = request.json
            save_byok(cfg["provider"], cfg["api_key"], cfg.get("models"), cfg.get("base_url"))
            return jsonify({"success": True})
        return jsonify(list_byok())

    @app.route("/api/memory", methods=["GET", "POST"])
    def memory():
        if request.method == "POST":
            set_memory(request.json["key"], request.json["value"])
            return jsonify({"success": True})
        return jsonify(list_memory())

    @app.route("/api/automations", methods=["GET", "POST"])
    def automations():
        if request.method == "POST":
            d = request.json
            aid = save_automation(d["name"], d["instruction"], d["rrule"])
            return jsonify({"id": aid})
        return jsonify(list_automations())

    @app.route("/api/settings", methods=["GET", "POST"])
    def settings():
        if request.method == "POST":
            set_setting(request.json["key"], request.json["value"])
            return jsonify({"success": True})
        return jsonify({"provider": get_setting("provider", "anthropic"),
                        "workspace": get_setting("workspace", os.path.expanduser("~/claw_workspace"))})

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_ui(path):
        p = os.path.join(app.static_folder, path)
        if os.path.isfile(p): return send_from_directory(app.static_folder, path)
        return send_from_directory(app.static_folder, "index.html")

    return app

if __name__ == "__main__":
    app = create_app()
    port = int(os.environ.get("CLAW_PORT", 3131))
    print(f"Claw server running on http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=False)
