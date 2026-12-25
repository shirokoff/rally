#!/bin/zsh
# Tools/gshots.sh : fixed set of beauty shots for judging the picture, with fps
cd "${0:h}/.."; RX=2560 RY=1440 Tools/shots.sh "wait ${W:-22};shot g_menu;demo 0.95;go 400 25;wait 4;log a;shot g1;go 1840 30;wait 4;log b;shot g2;go 2800 28;wait 4;log c;shot g3;go 4700 25;cam 1;wait 4;log d;shot g4;cam 2;go 5300 25;wait 4;log e;shot g5;quit" 12
grep -E "RALLY (a|b|c|d|e) " ~/Library/Logs/ApexRally/ApexRally.log | grep -oE "RALLY [a-e]|fps [0-9]+" | paste -sd' ' -; Tools/.venv/bin/python Tools/sheet.py "$1" g_menu g1 g2 g3 g4 g5
