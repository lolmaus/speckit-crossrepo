#!/bin/bash
set -eu
case "${PWD##*/}" in
  lib)
    if grep -q 'T005' "$SPECIFY_FEATURE_DIRECTORY/tasks/lib.md"; then
      echo "exports.label = name => name.trim() || 'Guest'" > index.cjs
    else
      echo 'exports.label = name => name.trim()' > index.cjs
    fi ;;
  front) echo "exports.present = name => require('@demo/contract').label(name)" > app.cjs ;;
  back) echo "exports.present = name => ({label: require('@demo/contract').label(name)})" > app.cjs ;;
esac
exec "$(dirname "$0")/fake-agent.sh" "$@"
