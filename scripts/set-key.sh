#!/usr/bin/env bash
# Puts the API key from the clipboard into .env as LLM_API_KEY, without printing it.
# Usage (from the project root): copy the key, then run  scripts/set-key.sh
# Creates .env from .env.example if it does not exist yet, and makes it readable by you only.
set -euo pipefail
cd "$(dirname "$0")/.."

read_clipboard() {
  if command -v wl-paste >/dev/null 2>&1; then wl-paste --no-newline
  elif command -v xclip >/dev/null 2>&1; then xclip -selection clipboard -o
  elif command -v xsel >/dev/null 2>&1; then xsel --clipboard --output
  elif command -v pbpaste >/dev/null 2>&1; then pbpaste
  else echo "No clipboard tool found (wl-paste, xclip, xsel or pbpaste)." >&2; exit 1
  fi
}

key="$(read_clipboard | tr -d '[:space:]')"
if [ -z "$key" ]; then
  echo "The clipboard is empty. Copy the API key first." >&2
  exit 1
fi

[ -f .env ] || cp .env.example .env
tmp="$(mktemp)"
# Keep every line except an old LLM_API_KEY, then add the new one.
grep -v '^LLM_API_KEY=' .env > "$tmp" || true
printf 'LLM_API_KEY=%s\n' "$key" >> "$tmp"
mv "$tmp" .env
chmod 600 .env
echo "LLM_API_KEY set in .env (${#key} characters). Restart the backend to use it."
