#!/bin/zsh
# Tools/play.sh [extra args] : run the game from the editor build (no packaging needed)
cd "${0:h}/.."; U="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.8}"
exec "$U/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$PWD/ApexRally.uproject" -game -nosplash "$@"
