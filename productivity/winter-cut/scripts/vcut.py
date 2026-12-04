#!/usr/bin/env python3
"""Engine CLI (probe / frames / cut / audio) from the bundled winter_cut app. See winter_cut/engine.py."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # works under python3 -I
from winter_cut.engine import main

main()
