#!/usr/bin/env python3
"""Open the winter-cut editor: editor.py [VIDEO|FOLDER] [--port N] [--no-browser]"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works under python3 -I
from winter_cut.server import main

main()
