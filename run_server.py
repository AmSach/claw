#!/usr/bin/env python3
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from server.app import create_app
app = create_app()
port = int(os.environ.get("CLAW_PORT", 3131))
print(f"Claw server: http://localhost:{port}")
app.run(host="0.0.0.0", port=port, debug=False)
