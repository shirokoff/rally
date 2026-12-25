#!/bin/zsh
# godot/tools/refs.sh [1 2 3 4] : the fixed comparison pictures. One game at a time: two of them compiling shaders together can starve the graphics card
cd "${0:h}/.."; touch /tmp/rally_ref_mark
for g in ${=*:-1 2 3 4}; do s=$(sed -n ${g}p tools/ref_scripts.txt); tools/run1.sh ref$g 60 "$s" 6 | grep -v "RALLY\|^$"; for n in $(echo $s | grep -oE "shot [a-z0-9_]+" | cut -c6-); do [ tools/shots/$n.png -nt /tmp/rally_ref_mark ] || echo "group $g: $n NOT TAKEN"; done; done
