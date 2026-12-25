#!/bin/zsh
# godot/tools/check.sh : import new files and list script errors
cd "${0:h}/.."; G=/Applications/Godot.app/Contents/MacOS/Godot; $G --headless --path . --import > /tmp/rally_imp.log 2>&1; grep -E "ERROR|rror:" /tmp/rally_imp.log | sort | uniq -c | head -${1:-30}; for f in scripts/*.gd; do $G --headless --path . --check-only -s $f 2>&1 | grep -A1 -E "ERROR|error" | sed "s|^|$f: |" | head -8 & done; wait
