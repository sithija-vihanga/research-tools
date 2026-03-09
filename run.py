#!/usr/bin/env python3
"""
Research Paper Reader Launcher
"""

import sys
import os

# Add src directory to path
src_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src')
sys.path.insert(0, src_dir)

from main import main

if __name__ == '__main__':
    main()
