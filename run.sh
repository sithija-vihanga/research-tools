#!/bin/bash
# Research Paper Reader Launcher
# Sets up Qt environment and launches the application

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Find Python and PyQt5 paths
PYTHON_PATH=$(which python)
PYQT5_PATH=$(python -c "import PyQt5; print(PyQt5.__path__[0])" 2>/dev/null)

if [ -n "$PYQT5_PATH" ]; then
    export QT_PLUGIN_PATH="$PYQT5_PATH/Qt5/plugins"
    export LD_LIBRARY_PATH="$PYQT5_PATH/Qt5/lib:$LD_LIBRARY_PATH"
fi

# Set display if not set
if [ -z "$DISPLAY" ]; then
    export DISPLAY=:0
fi

# Launch the application
python run.py "$@"
