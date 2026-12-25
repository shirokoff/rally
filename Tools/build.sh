#!/bin/zsh
# Tools/build.sh [Editor|""] : compile the project
cd "${0:h}/.."; U="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.8}"
"$U/Engine/Build/BatchFiles/Mac/Build.sh" ApexRally${1-Editor} Mac Development -project="$PWD/ApexRally.uproject" 2>&1 | grep -E "error|Error|warning: unused|Result|Undefined|referenced from" | head -${2-40}
