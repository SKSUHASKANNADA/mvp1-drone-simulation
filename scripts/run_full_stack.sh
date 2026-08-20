#!/usr/bin/env bash
set -euo pipefail

PX4_DIR="/workspaces/drone/PX4-Autopilot"
WS_DIR="/workspaces/drone/ros2_ws"

# Default fast path: reuse existing build artifacts unless explicitly forced.
FORCE_BUILD="${MVP1_FORCE_BUILD:-0}"

# Kill any stale colcon/rosidl build processes that could starve the simulation of CPU.
pkill -9 -f 'colcon build' >/dev/null 2>&1 || true
pkill -9 -f 'rosidl_generator' >/dev/null 2>&1 || true
pkill -9 -f 'cmake --build' >/dev/null 2>&1 || true
sleep 1
echo "[MVP1] Cleared any stale build processes."

ROS2_LAUNCH_ARGS=()
if [ "${USE_LLM_AUTOMATION:-0}" = "1" ]; then
  ROS2_LAUNCH_ARGS+=(use_llm_automation:=true)
  if [ -n "${LLM_MISSION_PROMPT:-}" ]; then
    ROS2_LAUNCH_ARGS+=("llm_mission_prompt:=${LLM_MISSION_PROMPT}")
  fi
fi

set +u
source /opt/ros/jazzy/setup.bash
set -u

if [ ! -d "${PX4_DIR}" ]; then
  echo "[MVP1] PX4 not found. Cloning PX4 v1.16.0..."
  git clone --branch v1.16.0 --recursive https://github.com/PX4/PX4-Autopilot.git "${PX4_DIR}"
fi

if [ ! -d "${WS_DIR}/src/px4_msgs" ]; then
  echo "[MVP1] px4_msgs not found. Cloning..."
  git clone https://github.com/PX4/px4_msgs.git "${WS_DIR}/src/px4_msgs"
fi

cd "${WS_DIR}"

if [ "${FORCE_BUILD}" = "1" ] || [ ! -f "${WS_DIR}/install/setup.bash" ] || [ ! -x "${WS_DIR}/install/mvp1_autonomy/lib/mvp1_autonomy/mission_node" ]; then
  echo "[MVP1] Building ROS2 packages..."
  colcon build --symlink-install --packages-select px4_msgs mvp1_autonomy
else
  echo "[MVP1] Reusing existing ROS2 build artifacts (fast start)."
fi

set +u
source install/setup.bash
set -u

echo "[MVP1] Starting Micro-XRCE-DDS-Agent in background..."
MicroXRCEAgent udp4 -p 8888 &
XRCE_PID=$!

echo "[MVP1] Launching PX4 SITL + Gazebo Harmonic + autonomy..."
ros2 launch mvp1_autonomy mvp1_full_stack.launch.py "${ROS2_LAUNCH_ARGS[@]}"

kill $XRCE_PID
