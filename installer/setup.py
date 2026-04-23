#!/usr/bin/env python3
"""Claw Windows Installer - generates a runnable .exe with bundled Python."""
import sys, os, subprocess, shutil, zipfile, tempfile

def build_installer():
    print("Building Claw Windows Installer...")
    # Check PyInstaller
    try:
        import PyInstaller
    except ImportError:
        print("Installing PyInstaller...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
    
    # Create spec file
    spec = """
a = ['agent/engine.py', 'agent/provider.py', 'agent/tools/filesystem.py', 'agent/tools/bash_tools.py',
     'agent/tools/git_tools.py', 'agent/tools/web_tools.py', 'agent/tools/browser_tools.py',
     'agent/tools/search_tools.py', 'agent/tools/memory_tools.py', 'agent/tools/registry.py',
     'browser/engine.py', 'storage/db.py', 'storage/__init__.py', 'cli/main.py',
     'agent/__init__.py', 'agent/tools/__init__.py', 'browser/__init__.py']
a.append('agent/tools/registry.py')
hiddenimports = []
pathex = []
specdir = 'installer'
distpath = 'dist'
exe_name = 'Claw'
icon = None
    """
    
    with open("claw/spec", "w") as f:
        f.write(spec)
    
    print("Run: pyinstaller claw.spec --onefile --console --name Claw")
    print("Then use: python installer/sign_installer.py dist/Claw.exe")

if __name__ == "__main__": build_installer()
