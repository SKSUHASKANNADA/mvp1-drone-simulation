$ErrorActionPreference = "Stop"

Write-Host "[MVP1] Starting simulation container..."

Push-Location "$PSScriptRoot/../docker"

docker compose -f docker-compose.sim.yml up -d --build

if (-not $env:DISPLAY) {
	$env:DISPLAY = "host.docker.internal:0.0"
	Write-Host "[MVP1] DISPLAY was not set. Defaulting to $($env:DISPLAY) for GUI forwarding."
}

if ($env:DISPLAY -like "host.docker.internal:*") {
	$x11Ready = Test-NetConnection -ComputerName localhost -Port 6000 -InformationLevel Quiet -WarningAction SilentlyContinue
	if (-not $x11Ready) {
		$vcxSrvPath = "C:\Program Files\VcXsrv\vcxsrv.exe"
		if (Test-Path $vcxSrvPath) {
			Write-Host "[MVP1] Starting VcXsrv for GUI forwarding..."
			Start-Process -FilePath $vcxSrvPath -ArgumentList ':0 -multiwindow -ac -clipboard -silent-dup-error' | Out-Null
			Start-Sleep -Seconds 2
		}
	}
}

Write-Host "[MVP1] Launching Gazebo demo..."
docker exec mvp1-sim bash -lc "pkill -f 'ros2 launch mvp1_autonomy mvp1_sim.launch.py|random_fly_node|gz sim' >/dev/null 2>&1 || true"

# Kill any stale colcon/rosidl build processes that could starve the simulation of CPU.
docker exec mvp1-sim bash -lc "pkill -9 -f 'colcon build' >/dev/null 2>&1 || true; pkill -9 -f 'rosidl_generator' >/dev/null 2>&1 || true; pkill -9 -f 'cmake --build' >/dev/null 2>&1 || true; sleep 1"
Write-Host "[MVP1] Cleared any stale build processes."

docker exec -d `
	-e DISPLAY=$env:DISPLAY `
	-e QT_X11_NO_MITSHM=1 `
	-e LIBGL_ALWAYS_SOFTWARE=1 `
	-e GZ_SIM_RENDER_ENGINE=ogre `
	mvp1-sim bash -lc "cd /workspaces/drone/ros2_ws && source /opt/ros/jazzy/setup.bash && source install/setup.bash && ros2 launch mvp1_autonomy mvp1_sim.launch.py"

Write-Host "[MVP1] Gazebo demo started. Use 'docker logs -f mvp1-sim' to watch it, or 'docker exec -it mvp1-sim bash' to inspect the container."

Pop-Location
