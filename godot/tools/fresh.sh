#!/bin/zsh
# godot/tools/fresh.sh runs limit "script" : repeat a run with every shader really rebuilt; stops at the first stall and keeps a thread sample
cd "${0:h}/.."; F=shaders/frag.gdshaderinc; cp $F /tmp/frag_keep.inc; for i in {1..$1}; do sed "s/IRRADIANCE.rgb \*= open_;/IRRADIANCE.rgb *= open_ * 1.000$RANDOM;/" /tmp/frag_keep.inc > $F; r=$(tools/run1.sh f$i $2 "$3" 14); echo "$r" | cut -c1-140; if echo "$r" | grep -q LIMIT; then grep -nE "Thread_|wait|ence|mutex|ompile|semaphore" /tmp/rally_f$i.sample | cut -c1-170 | head -50; break; fi; done; cp /tmp/frag_keep.inc $F
