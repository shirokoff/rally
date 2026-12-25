#!/bin/zsh
# Tools/shots.sh "script" : drive the game with a RallyScript, screenshots land in Saved/Shots
"${0:h}/play.sh" -windowed -ResX=${RX:-1600} -ResY=${RY:-900} -unattended -RallyScript="$1" -log > /tmp/rally_run.log 2>&1; grep -E "RALLY |Rally:|Error: |Fatal|Assert|Ensure" /tmp/rally_run.log | grep -vE "LogInit|LogAudio" | cut -c1-240 | sort | uniq -c | sort -rn | head -${2:-25}
