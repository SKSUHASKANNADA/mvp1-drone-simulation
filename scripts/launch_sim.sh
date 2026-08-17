#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

cd "${SCRIPT_DIR}/../docker"
docker compose -f docker-compose.sim.yml up -d --build

docker exec mvp1-sim bash -lc "pkill -f 'ros2 launch mvp1_autonomy mvp1_sim.launch.py|random_fly_node|gz sim' >/dev/null 2>&1 || true"

echo "[MVP1] Container started. Enter with:"
echo "docker exec -it mvp1-sim bash"
