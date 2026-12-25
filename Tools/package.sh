#!/bin/zsh
# Tools/package.sh [Shipping|Development] [out dir] : build the standalone app (Shipping, into Dist/Shipping/ApexRally.app, unless told otherwise)
cd "${0:h}/.."; U="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.8}"; C="${1:-Shipping}"; O="${2:-Dist/Shipping}"
"$U/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PWD/ApexRally.uproject" -platform=Mac -clientconfig=$C -build -cook -stage -pak -unattended -nop4 -utf8output > /tmp/rally_uat.log 2>&1 || { grep -E "rror:" /tmp/rally_uat.log | head; exit 1; }
# UAT's own archive step leaves the content out of the bundle on this setup, so take the staged app (its name carries the configuration for Shipping)
A="ApexRally"; [[ $C != Development ]] && A="ApexRally-Mac-$C"; [[ -d Saved/StagedBuilds/Mac/$A.app ]] || { echo "no staged $A.app:"; ls Saved/StagedBuilds/Mac; exit 1; }
mkdir -p "$O" && rm -rf "$O/ApexRally.app" && ditto "Saved/StagedBuilds/Mac/$A.app" "$O/ApexRally.app" || exit 1
# half of a Shipping program is names for debuggers
[[ $C == Shipping ]] && { strip -x "$O/ApexRally.app/Contents/MacOS/"ApexRally* 2>/dev/null; codesign --force -s - "$O/ApexRally.app" 2>/dev/null; codesign -v "$O/ApexRally.app" || echo "signature problem"; }
du -sh "$O/ApexRally.app"
