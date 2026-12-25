#!/bin/zsh
# Tools/world.sh [tex,mesh,audio,mat,level] : import assets and (re)assemble the level
rm -f "${0:h}/../Content/Maps/RidgeClimb.umap"; export RALLY_STEPS="${1:-tex,mesh,audio,mat,level}"; "${0:h}/cmd.sh" -run=pythonscript -script="${0:a:h}/ue_build.py" -AllowCommandletRendering > /tmp/rally_world.log; grep -E "BUILD |LogPython: Error|rror: |Traceback" /tmp/rally_world.log | sed -E 's/^\[[^]]*\]\[ *[0-9]+\]//' | grep -vE "LogInit|Warning" | cut -c1-260
