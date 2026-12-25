#!/bin/zsh
# godot/tools/shots.sh "script" [lines] : drive the Godot game with a test script; pictures land in godot/tools/shots
cd "${0:h}/.."; /Applications/Godot.app/Contents/MacOS/Godot --path . --windowed --resolution ${RX:-1600}x${RY:-900} ${=GA} -- "script=$1" > /tmp/rally_godot.log 2>&1; grep -vE "^$|^Godot Engine|^Metal|^Vulkan|^OpenGL" /tmp/rally_godot.log | cut -c1-${CW:-220} | head -${2:-40}
