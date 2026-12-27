#!/bin/sh
set -eu
cd "$(dirname "$0")"
target="${1:-$HOME/Projects/LidKeep}"
mkdir -p "$(dirname "$target")"
mkdir "$target" || { echo "Choose a new destination to avoid overwriting files." >&2; exit 1; }
cp -R lidkeep.py assets README.md LICENSE tests .github install.sh "$target/"
printf 'Installed in %s\n' "$target"
