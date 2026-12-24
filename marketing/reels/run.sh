#!/bin/bash
# run.sh <reel script> still 40 120 | anim 1 216 1 | blend out.blend     (WORK holds venv, fonts and frames)
: "${WORK:?set WORK to a folder with venv/ and fonts/}"
n=$(basename "$1" .py); shift
OUT="$WORK/frames/$n" FONTS="$WORK/fonts" "$WORK/venv/bin/python" "$(dirname "$0")/$n.py" "$@" 2>&1 | grep --line-buffered -E "FRAME|Error|error|Trace|File|line|Warn: .*font" 
