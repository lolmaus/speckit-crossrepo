#!/usr/bin/env bash
# Adapted from Joao Victor's speckit-multirepo installer. See LICENSE.multirepo.
set -euo pipefail

if [[ $# != 2 || ( $1 != central && $1 != member ) ]]; then
  echo "Usage: install.sh central|member <project-dir>" >&2
  exit 1
fi
role=$1
src=$(cd "$(dirname "$0")" && pwd -P)
project=$(cd "$2" && pwd -P)
if [[ ! -d "$project/.specify" || "$project" == "$src" ]]; then
  echo "Expected a separate Spec Kit project with a .specify directory." >&2
  exit 1
fi

export SPECIFY_BIN="${SPECIFY_BIN:-specify}"
command -v "$SPECIFY_BIN" >/dev/null || { echo "Cannot find $SPECIFY_BIN." >&2; exit 1; }
pin=$(cd "$project" && python3 "$src/scripts/python/check.py" --before-install "$role")

# Export the exact commit. Local edits and build caches must never enter the install.
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
repo=${CROSSREPO_UPSTREAM:-}
if [[ -z "$repo" ]]; then
  repo="$tmp/repo"
  git init -q "$repo"
  git -C "$repo" fetch --quiet --depth=1 --no-tags https://github.com/joaopaschuino/speckit-multirepo.git "$pin"
fi
upstream="$tmp/multirepo"
mkdir "$upstream"
git --no-replace-objects -C "$repo" archive "$pin" | tar -xf - -C "$upstream"

cd "$project"
if [[ $role == member ]]; then
  "$upstream/install.sh" member "$project" --dev
  cmp "$upstream/commands/speckit.multirepo.implement.md" \
      .specify/extensions/multirepo/commands/speckit.multirepo.implement.md
  python3 "$src/scripts/python/check.py" --member
  exit 0
fi

"$SPECIFY_BIN" workflow step add multirepo-implement --dev "$upstream/step/multirepo_implement" --force
for workflow in multirepo multirepo-check multirepo-bootstrap; do
  "$SPECIFY_BIN" workflow add "$upstream/workflow/$workflow" --dev
done
"$SPECIFY_BIN" workflow add "$src/workflow/crossrepo" --dev
extension=.specify/extensions/crossrepo
# An archive install already registered the commands. Reinstalling from the
# destination would remove the source and replace the catalog registration.
if [[ ! "$src" -ef "$extension" ]]; then
  "$SPECIFY_BIN" extension add "$src" --dev --force
  for file in install.sh upstream.json extension.yml commands/speckit.crossrepo.{check,prepare,impact,iterate,before-converge,after-converge,review,release,finish,handoff,pickup}.md scripts/python/{check,prepare,iterate,convergence,review,release,finish,handoff}.py workflow/crossrepo/workflow.yml; do
    cmp "$src/$file" "$extension/$file"
  done
fi
python3 "$extension/scripts/python/check.py"
