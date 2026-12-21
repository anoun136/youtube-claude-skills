#!/usr/bin/env bash
# Removes the skills. Add --data to also delete your channel data and login token in ~/.claude/youtube.
set -euo pipefail
rm -rf "$HOME"/.claude/skills/yt "$HOME"/.claude/skills/yt-*
echo "skills removed"
if [[ "${1:-}" == "--data" ]]; then rm -rf "$HOME/.claude/youtube"; echo "data removed"; fi
