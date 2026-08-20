#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

FORCE_REBUILD="${MVP1_FORCE_REBUILD:-0}"

cd "${SCRIPT_DIR}/../docker"

if [ "${FORCE_REBUILD}" = "1" ]; then
	echo "[MVP1] MVP1_FORCE_REBUILD=1, rebuilding image and recreating container..."
	docker compose -f docker-compose.sim.yml up -d --build --force-recreate
elif docker ps -a --filter "name=^mvp1-sim$" --format "{{.Names}}" | grep -q '^mvp1-sim$'; then
	echo "[MVP1] Reusing existing mvp1-sim container (fast start)."
	docker start mvp1-sim >/dev/null
else
	echo "[MVP1] Creating mvp1-sim container..."
	docker compose -f docker-compose.sim.yml up -d
fi

# Kill any stale colcon/rosidl build processes that could starve the simulation of CPU.
docker exec mvp1-sim bash -lc "pkill -9 -f 'colcon build' >/dev/null 2>&1 || true; pkill -9 -f 'rosidl_generator' >/dev/null 2>&1 || true; pkill -9 -f 'cmake --build' >/dev/null 2>&1 || true; sleep 1"
echo "[MVP1] Cleared any stale build processes."

docker exec -d mvp1-sim bash -lc "bash /workspaces/drone/scripts/run_full_stack.sh"
echo "[MVP1] Full stack started in background. Use: docker exec -it mvp1-sim bash"
