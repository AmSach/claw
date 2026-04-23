#!/usr/bin/env python3
"""Build Claw as a standalone Windows executable."""
import PyInstaller.__main__
import os, sys, shutil

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

extra = []
if os.path.exists("browser/__init__.py"): extra.append("browser/__init__.py")
if os.path.exists("browser/engine.py"): extra.append("browser/engine.py")

PyInstaller.__main__.run([
    "--name=Claw",
    "--onefile",
    "--console",
    "--additional-hooks-dir=installer/hooks",
    f"--distpath={os.path.join(os.path.dirname(__file__), 'dist')}",
    f"--workpath={os.path.join(os.path.dirname(__file__), 'build')}",
    "--noconfirm",
    "cli/main.py",
])
print("Build complete!")
