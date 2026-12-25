#!/bin/zsh
# Tools/fps.sh ["exec …;" extra script] : average fps on four stretches of the stage at 1440p
cd "${0:h}/.."; s="wait 20;demo 0.95;$1"; for d in 1500 2700 4300 5200; do s+="go $d 28;wait 5;"; for i in 1 2 3 4 5 6; do s+="log s$d;wait 0.5;"; done; done; RX=2560 RY=1440 Tools/shots.sh "${s}quit" 3 > /dev/null
grep -oE "RALLY s[0-9]+ .*fps [0-9]+" ~/Library/Logs/ApexRally/ApexRally.log | awk '{k=$2; s[k]+=$NF; n[k]++} END {for (k in s) printf "%s %.0f fps  ", k, s[k]/n[k]; print ""}'
