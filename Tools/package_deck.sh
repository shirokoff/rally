#!/bin/bash
# Tools/package_deck.sh [engine folder] : on a Linux PC, builds the native Linux version for the Steam Deck. Result: Dist/SteamDeck/Linux
cd "$(dirname "$0")/.." || exit 1; U="${1:-${UE_ROOT:-$HOME/UnrealEngine}}"
[ "$(uname)" = Linux ] || { echo "This needs a Linux PC: Unreal can't build for Linux on a Mac."; exit 1; }
[ -x "$U/Engine/Build/BatchFiles/RunUAT.sh" ] || { echo "Unreal Engine 5.8 not found in $U; pass its folder as the first argument."; exit 1; }
"$U/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PWD/ApexRally.uproject" -platform=Linux -clientconfig=Shipping -build -cook -stage -pak -archive -archivedirectory="$PWD/Dist/SteamDeck" -unattended -nop4 -utf8output && echo "Done: $PWD/Dist/SteamDeck/Linux"
