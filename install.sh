#!/usr/bin/env bash
# Installs (or updates) the yt-* skills into ~/.claude/skills. Your data in ~/.claude/youtube is never touched.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
mkdir -p "$DEST"
for d in "$HERE"/skills/yt "$HERE"/skills/yt-*; do
  name="$(basename "$d")"
  rm -rf "$DEST/$name"
  cp -R "$d" "$DEST/$name"
  find "$DEST/$name" -name __pycache__ -prune -exec rm -rf {} +
  echo "installed $name"
done
chmod +x "$DEST"/yt*/*.py
echo
python3 "$DEST/yt-setup/ytapi.py" doctor || true
echo
echo "Done. Open a NEW Claude Code chat and type /yt-setup to finish (profile, voice, YouTube API)."
