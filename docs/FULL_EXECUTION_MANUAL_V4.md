# Autonomous Drone MVP1 Full Execution Manual V4

Technical Startup Playbook Edition | India Optimized | Raspberry Pi 4 Available

## 1. Mission
Build an indoor autonomous drone that explores a classroom for a fixed time, avoids obstacles, and lands safely.

MVP1 priority: reliable demo success over advanced features.

## 2. Final Recommended Architecture
- Laptop: Ubuntu 24.04 + Gazebo Harmonic + PX4 SITL v1.16 + ROS2 Jazzy + RViz2
- Raspberry Pi 4: ROS2 planner, LiDAR processing, mission logic
- Pixhawk 2.4.8 or Pixhawk 6C: PX4 firmware for stabilization
- LiDAR: TF-Luna
- Laptop during demo optional: RViz monitoring

## 3. BOM (India-Oriented)
- F450 frame or 330 mm guarded frame
- Pixhawk 2.4.8 or Pixhawk 6C
- Raspberry Pi 4
- TF-Luna LiDAR
- 2212 motors x4
- 30A ESC x4
- 10x4.5 props + spares
- 3S 5200 mAh LiPo
- 230V compatible balance charger
- RC radio with receiver
- Prop guards

## 4. Phase-by-Phase Execution Plan

### Phase 1: Environment Setup
Deliverables:
- Ubuntu 24.04 dev machine
- ROS2 Jazzy, Gazebo Harmonic, PX4 v1.16, Docker
- One-command stack launch

Checks:
- Stack boot < 90 sec
- Gazebo opens
- PX4 ready
- ROS2 topics visible

Exit criteria:
- Repeatable launch on two consecutive attempts

### Phase 2: Flight Layer Validation
Scenario:
- PX4 SITL + Gazebo x500 model
- Arm -> Takeoff -> Hover 30 sec -> Land

Checks:
- Takeoff < 2 sec
- Hover settle < 5 sec
- Drift < 0.5 m

Exit criteria:
- 10 successful hover cycles

### Phase 3: Sensor Layer
Tasks:
- Enable Gazebo LiDAR + IMU plugins
- ROS2 subscriptions verified

Checks:
- LiDAR 15 Hz
- Callback latency < 20 ms
- No topic stalls

Exit criteria:
- Stable streams for 15 min

### Phase 4: ROS2 Core Nodes
Required nodes:
- planner_node
- obstacle_node
- mission_node
- failsafe_node
- logger_node

Timing targets:
- Planner loop: 10 Hz
- Safety loop: 20 Hz

Checks:
- Missed cycles < 1%
- Parameters load correctly

### Phase 5: Obstacle Avoidance
Behavior:
- If obstacle ahead then stop or turn

Test:
- Sudden wall insertion in Gazebo

Timing target:
- Total reaction < 130 ms

Exit criteria:
- 25 runs, zero collisions

### Phase 6: Exploration Logic
Logic:
- Frontier coverage or simple room sweeps

Mission:
- Explore for 5 min

Checks:
- Coverage > 80%
- Stuck time < 10 sec
- Collisions = 0

### Phase 7: Pi 4 Realism Mode
Method:
- Run in Docker with CPU/RAM constraints

Checks:
- CPU avg < 65%
- CPU peak < 85%
- RAM < 75%

### Phase 8: Pi Transfer
Tasks:
- Ubuntu Server 24.04 on Pi 4
- ROS2 Jazzy install
- Copy same ROS2 workspace

Checks:
- Same nodes launch unchanged
- Timing acceptable

### Phase 9: Pixhawk Bring-up
Tasks:
- Flash PX4 v1.16
- Connect Pi to Pixhawk over USB/UART

Checks:
- Heartbeat stable
- Arm/disarm works
- Telemetry stable

### Phase 10: Real Flight Tests
Sequence:
- Bench test
- No-prop motor test
- Tethered hover
- Low hover
- Move-stop
- Obstacle mission

Exit criteria:
- Stable hover + safe obstacle stop

## 5. Exact Timing KPIs
- LiDAR detect latency < 20 ms
- Decision latency < 40 ms
- Command publish latency < 20 ms
- PX4 response < 50 ms
- Total obstacle reaction < 130 ms
- Average reaction < 100 ms
- Worst reaction < 150 ms

## 6. IMU Critical Guidance
- Use Pixhawk onboard IMU
- Complete accel + gyro calibration
- Soft-mount flight controller
- Replace damaged props immediately

## 7. If Running Behind Schedule
- Remove camera from MVP1
- Use reactive obstacle avoidance instead of full SLAM
- Use known classroom map if needed
- Reduce mission to 3 min
- Cap speed to 0.3 m/s

## 8. Demo Day Playbook
- Fully charged battery
- Known tested room layout
- Safety pilot ready on RC override
- Run short 2-3 min mission
- Keep speed conservative
- Keep recorded simulation backup video

## 9. Success Gate Before Public Demo
- 50 collision-free simulation missions
- 10 successful low-risk real flights
- Failsafe validated
- Battery healthy
- Telemetry stable
- Team roles assigned

## 10. Core Principle
Swap components one by one while preserving planner logic:
- Gazebo sensors -> real sensors
- PX4 SITL -> Pixhawk
- Laptop ROS2 -> Pi ROS2

## Recommended Immediate Action (This Repo)
1. Use the provided Docker stack and scripts to complete Phase 1 and Phase 2.
2. Build and run `mvp1_autonomy` ROS2 nodes to complete Phase 3 and Phase 4.
3. Validate obstacle stop-turn logic in simulation and log timing KPIs from Phase 5.

## Added Simulation Default (Current Workspace)
- Full-stack launch now defaults to a classroom world: `sim/worlds/classroom_mvp1.sdf`.
- Launch command: `ros2 launch mvp1_autonomy mvp1_full_stack.launch.py`
- Optional override: `ros2 launch mvp1_autonomy mvp1_full_stack.launch.py gz_world:=empty`
