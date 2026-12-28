#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
ROOT="$PWD"
APP="$ROOT/dist/Jarvis V4.app"
mkdir -p "$ROOT/dist" "$ROOT/.swift-cache"
STAGE="$(mktemp -d "$ROOT/dist/stage.XXXXXX")"
trap 'rm -rf "$STAGE"' EXIT
BUILD="$STAGE/Jarvis V4.app"
mkdir -p "$BUILD/Contents/MacOS" "$BUILD/Contents/Resources/jarvis_v4"
cp jarvis_v4/*.py "$BUILD/Contents/Resources/jarvis_v4/"
if [[ -f config.local.json ]]; then
  cp config.local.json "$BUILD/Contents/Resources/config.defaults.json"
fi
cat > "$BUILD/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Jarvis V4</string>
<key>CFBundleDisplayName</key><string>Jarvis V4</string>
<key>CFBundleIdentifier</key><string>local.jarvis.command.v4</string>
<key>CFBundleExecutable</key><string>JarvisV4</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>4</string>
<key>CFBundleShortVersionString</key><string>4.0</string>
<key>NSMicrophoneUsageDescription</key><string>Jarvis uses explicit local dictation and optional wake-word recognition.</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
/usr/bin/swiftc -module-cache-path "$ROOT/.swift-cache" -O desktop/Native.swift -o "$BUILD/Contents/MacOS/JarvisV4"
/usr/bin/xattr -cr "$BUILD" 2>/dev/null || true

/usr/bin/codesign --force --sign - "$BUILD"
/usr/bin/codesign --verify --verbose "$BUILD"
if [[ -d "$APP" ]]; then mv "$APP" "$STAGE/previous.app"; fi
mv "$BUILD" "$APP"
echo "Built: $APP"
