#!/bin/zsh
# Tools/cmd.sh -run=... : run a headless editor command
cd "${0:h}/.."; U="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.8}"
"$U/Engine/Binaries/Mac/UnrealEditor-Cmd" "$PWD/ApexRally.uproject" "$@" -unattended -nopause -nosplash -stdout -FullStdOutLogOutput 2>&1
