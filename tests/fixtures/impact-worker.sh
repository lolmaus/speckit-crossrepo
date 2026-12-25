#!/bin/sh
# Check the context available to a worker through the upstream command.
set -eu
feature=${SPECIFY_FEATURE_DIRECTORY:?}
central=$(cd "$feature/../.." && pwd)
member=$(basename "$PWD")
bundle="$feature/governance/$member.md"
case "$*" in
  *"tasks/$member.md $bundle"*) ;;
  *) exit 1 ;;
esac
grep -Fq "repo: $member" "$feature/plan.md"
grep -Fq "Keep the old client working." "$bundle"
grep -Fq "Keep the $member tests offline." "$bundle"
if [ "$member" = api ]; then
  grep -Fq "Keep authorization on the handler." "$bundle"
elif grep -Fq "Keep authorization on the handler." "$bundle"; then
  exit 1
fi
for file in AGENTS.md docs/style.md .agents/skills/docs/SKILL.md; do
  grep -Fq "$file" "$feature/plan.md"
  test -s "$central/$file"
done
grep -Fq "before reporting success" AGENTS.md
exec "$(dirname "$0")/fake-agent.sh" "$@"
