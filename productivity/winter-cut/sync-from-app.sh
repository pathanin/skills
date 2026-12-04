#!/bin/sh
# Refresh the bundled engine + editor from the winter-cut app repo (the source of truth).
# Usage: ./sync-from-app.sh [APP_DIR]   (default ~/Documents/code/winter-cut)
set -eu
APP="${1:-$HOME/Documents/code/winter-cut}"
HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="$HERE/scripts/winter_cut"
[ -f "$APP/winter_cut/engine.py" ] || { echo "no winter_cut/engine.py in $APP" >&2; exit 1; }
rm -rf "$DEST"
mkdir -p "$DEST/static"
cp "$APP"/winter_cut/__init__.py "$APP"/winter_cut/__main__.py "$APP"/winter_cut/engine.py "$APP"/winter_cut/server.py "$DEST/"
cp "$APP"/winter_cut/static/index.html "$APP"/winter_cut/static/local-stream.js "$APP"/winter_cut/static/ui-sdk.css "$APP"/winter_cut/static/ui-sdk.js "$DEST/static/"
echo "synced from $APP @ $(git -C "$APP" rev-parse --short HEAD 2>/dev/null || echo '?')" | tee "$DEST/SYNCED_FROM"
