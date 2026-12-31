#!/bin/sh
# Makes the model for the page again, from the Python code in office/. Needs Blender 5.1 on a Mac, takes a few minutes.
set -e
cd "$(dirname "$0")/.."
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
work="$(mktemp -d)"
"$blender" -b --factory-startup -P ../office/web.py -- "$work" "${SAMPLES:-384}"
mkdir -p src/model
node scripts/pack.mjs "$work/raw.glb" src/model/office.glb
cp "$work/light-0.webp" "$work/light-1.webp" "$work/shadow.webp" "$work/office.json" src/model/
rm -r "$work"
