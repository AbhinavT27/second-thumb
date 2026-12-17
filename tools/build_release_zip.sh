#!/usr/bin/env bash
# Build dist/second-thumb.zip for the Claude app upload.
# The folder inside must be named exactly "second-thumb" (= the skill name).
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist && mkdir -p dist/stage/second-thumb
cp -r SKILL.md LICENSE README.md references scripts samples dist/stage/second-thumb/
find dist/stage -name '__pycache__' -prune -exec rm -rf {} +
(cd dist/stage && zip -qr ../second-thumb.zip second-thumb)
rm -rf dist/stage
echo "built dist/second-thumb.zip"
