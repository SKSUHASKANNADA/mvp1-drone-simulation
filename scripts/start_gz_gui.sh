#!/usr/bin/env bash
set -euo pipefail

set +u
source /opt/ros/jazzy/setup.bash
set -u

GUI_CONFIG=$(find /root/.gz/sim -path '*/gui.config' -print -quit 2>/dev/null)
if [ -n "${GUI_CONFIG}" ] && grep -q '<engine>ogre2</engine>' "${GUI_CONFIG}"; then
  sed -i 's/<engine>ogre2<\/engine>/<engine>ogre<\/engine>/' "${GUI_CONFIG}"
fi

for _ in $(seq 1 30); do
  if pgrep -af '^.*px4 -s .*rcS' >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

exec gz sim -g
