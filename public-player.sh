#!/bin/bash
set -eu
cd "$(dirname "$0")"
out=build/public
app="$out/Eevee Friends.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
for arch in arm64 x86_64; do
  xcrun swiftc -sdk "${SDKROOT:-$(xcrun --show-sdk-path)}" -O -module-cache-path "$out/cache" -target "${arch}-apple-macos12.0" Sources/*.swift -o "$out/$arch"
done
lipo -create "$out/arm64" "$out/x86_64" -output "$app/Contents/MacOS/EeveeFriends"
python3 - "$app" <<'PY'
import sys, plistlib, pathlib
path = pathlib.Path(sys.argv[1])/'Contents/Info.plist'
path.write_bytes(plistlib.dumps(dict(CFBundleExecutable='EeveeFriends',CFBundleIdentifier='local.eeveefriends.player',CFBundleName='Eevee Friends',CFBundlePackageType='APPL',CFBundleVersion='2',CFBundleShortVersionString='1.1',LSMinimumSystemVersion='12.0',LSUIElement=True)))
PY
ditto Starter "$app/Contents/Resources"
codesign --force --sign - "$app"
ditto -c -k --keepParent "$app" "$out/Eevee-Friends-macOS.zip"
