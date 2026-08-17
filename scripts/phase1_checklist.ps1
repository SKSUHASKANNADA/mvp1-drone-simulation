$ErrorActionPreference = "Stop"

Write-Host "=== MVP1 Phase 1 Validation ==="

Write-Host "1) Docker status"
docker ps --format "table {{.Names}}`t{{.Status}}"

Write-Host "2) ROS2 topic list (inside container)"
docker exec mvp1-sim bash -lc "source /opt/ros/jazzy/setup.bash && ros2 topic list"

Write-Host "3) PX4/Gazebo quick check placeholder"
Write-Host "Ensure Gazebo UI is visible and PX4 SITL reports ready."

Write-Host "Pass Criteria: stack boot <90 sec, Gazebo open, PX4 ready, ROS2 topics visible."
