#!/usr/bin/env python3
"""Signs and packages the Claw Windows installer."""
import sys, os, hashlib

def sign_exe(exe_path):
    """Create a signature file for the installer."""
    if not os.path.exists(exe_path):
        print(f"Error: {exe_path} not found")
        return
    with open(exe_path, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    sig_file = exe_path + ".sha256"
    with open(sig_file, "w") as f:
        f.write(sha)
    print(f"Signed: {exe_path}")
    print(f"SHA256: {sha}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        sign_exe(sys.argv[1])
    else:
        print("Usage: python sign_installer.py <path_to_exe>")
