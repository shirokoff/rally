#!/bin/zsh
# tools/build_mac.sh path/to/macos.zip : makes ../Dist/Godot/Apex Rally.app for Apple silicon. macos.zip is the Mac part of Godot's official export templates.
set -e; cd "${0:h}/.."; T=${1:?give the path of macos.zip}; G=/Applications/Godot.app/Contents/MacOS/Godot; W=$(mktemp -d); A="../Dist/Godot/Apex Rally.app"
mkdir -p packed; $G --headless --path . -s tools/pack.gd 2>&1 | grep -E "^packed|ERROR"
$G --headless --path . --export-pack macOS $W/game.pck > $W/log 2>&1 || { tail -5 $W/log; exit 1; }
unzip -q "$T" -d $W; rm -rf "$A"; mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"; C=$W/macos_template.app/Contents
cp $C/MacOS/godot_macos_release.arm64 "$A/Contents/MacOS/Apex Rally"; chmod +x "$A/Contents/MacOS/Apex Rally"; cp $C/Resources/icon.icns "$A/Contents/Resources/"; mv $W/game.pck "$A/Contents/Resources/Apex Rally.pck"
cat > "$A/Contents/Info.plist" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>Apex Rally</string><key>CFBundleName</key><string>Apex Rally</string><key>CFBundleIconFile</key><string>icon.icns</string>
<key>CFBundleIdentifier</key><string>com.apexrally.godot</string><key>CFBundlePackageType</key><string>APPL</string><key>CFBundleShortVersionString</key><string>0.1</string><key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>11.0</string><key>NSHighResolutionCapable</key><true/><key>LSApplicationCategoryType</key><string>public.app-category.games</string><key>GCSupportsGameMode</key><true/>
</dict></plist>
P
codesign --force --deep -s - "$A"; rm -rf packed $W; du -sm "$A"
