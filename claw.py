#!/usr/bin/env python3
"""Claw entry point."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    from cli.main import main
    main()
