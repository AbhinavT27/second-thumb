#!/usr/bin/env bash
# Build download/second-thumb.zip for the Claude app upload.
# The folder inside must be named exactly "second-thumb" (= the skill name).
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf dist download/second-thumb.zip && mkdir -p dist/stage/second-thumb download
# runtime: SKILL.md, every script (heat_check, thread, voice, save_card, check_filler,
# validate_output, st_common), the banned-phrase list and the demo samples
cp -r SKILL.md LICENSE README.md references scripts samples dist/stage/second-thumb/
find dist/stage -name '__pycache__' -prune -exec rm -rf {} +
find dist/stage -name '*.pyc' -delete
for f in heat_check thread voice save_card check_filler validate_output st_common; do
  test -f "dist/stage/second-thumb/scripts/$f.py" || { echo "missing scripts/$f.py" >&2; exit 1; }
done
(cd dist/stage && zip -qr ../../download/second-thumb.zip second-thumb)
rm -rf dist
echo "built download/second-thumb.zip"
