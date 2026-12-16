#!/bin/sh
set -eu
root=$(git rev-parse --show-toplevel)
hooks=$(git rev-parse --git-path hooks)
case "$hooks" in /*) ;; *) hooks="$root/$hooks" ;; esac
if [ "$(git config --get core.hooksPath || true)" ]; then
  echo "core.hooksPath is configured; integrate scripts/skill-sync-hook there manually." >&2
  exit 1
fi
mkdir -p "$hooks"
for hook in pre-commit post-checkout post-merge; do
  path="$hooks/$hook"
  if [ -L "$path" ] && [ "$(readlink "$path")" = "$root/scripts/skill-sync-hook" ]; then
    continue
  fi
  if [ -e "$path" ] || [ -L "$path" ]; then
    echo "Existing hook left untouched: $path" >&2
    exit 1
  fi
done
for hook in pre-commit post-checkout post-merge; do
  path="$hooks/$hook"
  if [ ! -L "$path" ]; then
    ln -s "$root/scripts/skill-sync-hook" "$path"
  fi
done
