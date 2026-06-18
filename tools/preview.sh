#!/usr/bin/env bash
# Lokale Webansicht zur Kontrolle der abilities.json (Dev-Tool).
#
#   1. Startet einen lokalen Webserver (nur an 127.0.0.1) im Projekt-Root
#   2. Öffnet tools/preview.html im Browser
#
# Die Seite zeigt die lokale Arbeitskopie von app/src/main/assets/abilities.json
# als App-Nachbau (Suche + EN/DE + Liste) — kein APK-Build/Install nötig.
# Beenden mit Strg+C. Optionaler Port als erstes Argument (Standard: 8000).
set -euo pipefail
cd "$(dirname "$0")/.."

PORT="${1:-8000}"
URL="http://127.0.0.1:${PORT}/tools/preview.html"

echo "==> Vorschau unter ${URL}"
echo "==> Beenden mit Strg+C"

# Browser kurz verzögert öffnen, damit der Server schon lauscht.
( sleep 1; xdg-open "${URL}" >/dev/null 2>&1 || true ) &

exec python3 -m http.server "${PORT}" --bind 127.0.0.1
