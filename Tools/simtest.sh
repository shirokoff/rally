#!/bin/zsh
# Tools/simtest.sh : handling benchmark (no rendering)
"${0:h}/cmd.sh" -run=RallySimTest -nullrhi "$@" | grep -E "REST|ACCEL|STAGE|spin at|rror: " | sed 's/.*LogTemp: Display: //' 
