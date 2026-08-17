# MVP1 Autonomous Drone Simulation Starter

This repository is a practical starter for your MVP1 indoor autonomous drone plan.

## Target Outcome
- Reliable classroom simulation demo in Gazebo + PX4 SITL + ROS2 Jazzy.
- Same mission logic portable to Raspberry Pi 4 later.
- Safety-first behavior: avoid obstacles, fixed-time explore, safe landing.
- Simulation now also reports drone speed in the console and on `/mvp1/speed_mps`.
- Groq-backed LLM automation is available behind a launch flag and reads `GROQ_API_KEY` from the environment.

## What Is Included
- Full manual: `docs/FULL_EXECUTION_MANUAL_V4.md`
- KPI and acceptance gates: `docs/KPI_SCORECARD.md`
- Docker simulation stack scaffold: `docker/docker-compose.sim.yml`
- One-command launch scripts: `scripts/launch_sim.ps1`, `scripts/launch_sim.sh`
- Full-stack one-command scripts: `scripts/launch_full_stack.ps1`, `scripts/launch_full_stack.sh`
- ROS2 package template: `ros2_ws/src/mvp1_autonomy`

## Quick Start (Simulation)
1. Install Docker Desktop and enable WSL2 backend.
2. Open a shell in this repository.
3. Run:
   - PowerShell: `./scripts/launch_sim.ps1`
   - Bash: `bash ./scripts/launch_sim.sh`
4. For the simplest moving-drone demo, use:
   - `ros2 launch mvp1_autonomy mvp1_sim.launch.py`
5. In container shell:
   - `source /opt/ros/jazzy/setup.bash`
   - `cd /workspaces/drone/ros2_ws`
   - `colcon build --symlink-install`
   - `source install/setup.bash`
   - `ros2 launch mvp1_autonomy mvp1_sim.launch.py`

## One-Command Full Stack (PX4 SITL + Gazebo + Autonomy)
1. Run:
   - PowerShell: `./scripts/launch_full_stack.ps1`
   - Bash: `bash ./scripts/launch_full_stack.sh`
2. First run clones PX4 `v1.16.0` automatically.
3. Entry command launched in container:
   - `ros2 launch mvp1_autonomy mvp1_full_stack.launch.py`
4. Default world is `classroom_mvp1` from `sim/worlds/classroom_mvp1.sdf`.

Optional world override:
- `ros2 launch mvp1_autonomy mvp1_full_stack.launch.py gz_world:=empty`

## Groq One-Command Launcher
- PowerShell: `./scripts/launch_groq_full_stack.ps1 -GroqApiKey <your_key>`
- You can also keep the key in `GROQ_API_KEY` and omit the parameter.
- The launcher enables `use_llm_automation:=true` and passes the mission prompt through to the autonomy stack.

## Current Scope
This is MVP1 simulation-first scaffolding focused on successful demonstration. Real hardware integration is intentionally phased.

## Next Upgrade Steps
- Add PX4-MAVROS or microRTPS bridge for offboard command path.
- Replace simulated LiDAR with TF-Luna on Pi 4.
- Validate with Pixhawk hardware-in-loop and then controlled indoor flight.
