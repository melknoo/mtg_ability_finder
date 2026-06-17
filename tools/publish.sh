#!/usr/bin/env bash
# Publish updated ability data after a new set release.
#
#   1. Refresh the dataset from Scryfall
#   2. Commit and push abilities.json
#
# The installed app picks up the new data automatically on next launch
# (no rebuild / reinstall needed). Run from the project root.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Regenerating abilities.json from Scryfall ..."
python3 tools/generate_abilities.py

if git diff --quiet -- app/src/main/assets/abilities.json; then
  echo "==> No changes in ability data. Nothing to publish."
  exit 0
fi

echo "==> Publishing updated data ..."
git add app/src/main/assets/abilities.json
git commit -m "Update ability data ($(date +%Y-%m-%d))"
git push

echo "==> Done. The app will load the new data on next launch."
