#!/usr/bin/env bash
# Build download/second-thumb.zip for the Claude app upload.
# The folder inside must be named exactly "second-thumb" (= the skill name).
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist download/second-thumb.zip && mkdir -p dist/stage/second-thumb download
cp -r SKILL.md LICENSE README.md references scripts samples dist/stage/second-thumb/
find dist/stage -name '__pycache__' -prune -exec rm -rf {} +
(cd dist/stage && zip -qr ../../download/second-thumb.zip second-thumb)
rm -rf dist
echo "built download/second-thumb.zip"
