param(
	[string]$GroqApiKey,
	[string]$MissionPrompt = "Survey the classroom slowly, avoid obstacles, and land safely after 180 seconds."
)

$ErrorActionPreference = "Stop"

function Assert-LastExitCode {
	param([string]$Step)
	if ($LASTEXITCODE -ne 0) {
		throw "$Step failed with exit code $LASTEXITCODE"
	}
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
	Write-Error "Docker CLI not found in PATH. Install Docker Desktop and reopen PowerShell."
}

try {
	docker version | Out-Null
}
catch {
	Write-Error "Docker is installed but not running. Start Docker Desktop and try again."
}

if (-not $env:DISPLAY) {
	$env:DISPLAY = "host.docker.internal:0.0"
	Write-Host "[MVP1] DISPLAY was not set. Defaulting to $($env:DISPLAY) for GUI forwarding."
}

# On Windows, Gazebo GUI needs a local X server (for example VcXsrv) listening on :0 -> TCP 6000.
if ($env:DISPLAY -like "host.docker.internal:*") {
	$x11Ready = Test-NetConnection -ComputerName localhost -Port 6000 -InformationLevel Quiet -WarningAction SilentlyContinue
	if (-not $x11Ready) {
		$vcxSrvPath = "C:\Program Files\VcXsrv\vcxsrv.exe"
		if (Test-Path $vcxSrvPath) {
			Write-Host "[MVP1] Starting VcXsrv for GUI forwarding..."
			Start-Process -FilePath $vcxSrvPath -ArgumentList ':0 -multiwindow -ac -clipboard -silent-dup-error' | Out-Null
			Start-Sleep -Seconds 2
			$x11Ready = Test-NetConnection -ComputerName localhost -Port 6000 -InformationLevel Quiet -WarningAction SilentlyContinue
		}
	}
	if (-not $x11Ready) {
		Write-Warning "No X server detected on localhost:6000. Start VcXsrv/Xming first or Gazebo GUI will not appear."
	}
}

Write-Host "[MVP1] Preparing simulation container..."
Push-Location "$PSScriptRoot/../docker"
$containerExists = docker ps -a --filter "name=^mvp1-sim$" --format "{{.Names}}"
Assert-LastExitCode "docker ps -a"
$forceRebuild = $env:MVP1_FORCE_REBUILD -eq "1"

if ($forceRebuild) {
	Write-Host "[MVP1] MVP1_FORCE_REBUILD=1, rebuilding image and recreating container..."
	docker compose -f docker-compose.sim.yml up -d --build --force-recreate
	Assert-LastExitCode "docker compose up --build --force-recreate"
}
elseif ($null -ne $containerExists -and ($containerExists -join "`n") -match "(?m)^mvp1-sim$") {
	Write-Host "[MVP1] Reusing existing mvp1-sim container (fast start)."
	docker start mvp1-sim | Out-Null
	Assert-LastExitCode "docker start mvp1-sim"
}
else {
	Write-Host "[MVP1] Creating mvp1-sim container..."
	docker compose -f docker-compose.sim.yml up -d
	Assert-LastExitCode "docker compose up"
}
Pop-Location

Write-Host "[MVP1] Starting PX4 SITL + Gazebo + autonomy..."
$isRunning = docker inspect -f "{{.State.Running}}" mvp1-sim 2>$null
Assert-LastExitCode "docker inspect mvp1-sim"

if ($isRunning -ne "true") {
	throw "Container mvp1-sim is not running after compose up. Check: docker logs mvp1-sim"
}

docker exec mvp1-sim bash -lc "pkill -f '/workspaces/drone/scripts/run_full_stack.sh|ros2 launch mvp1_autonomy mvp1_full_stack.launch.py' >/dev/null 2>&1 || true"
if ($LASTEXITCODE -ne 0) {
	Write-Warning "Startup cleanup returned exit code $LASTEXITCODE. Continuing with fresh launch."
}

# Kill any stale colcon/rosidl build processes that could starve the simulation of CPU.
docker exec mvp1-sim bash -lc "pkill -9 -f 'colcon build' >/dev/null 2>&1 || true; pkill -9 -f 'rosidl_generator' >/dev/null 2>&1 || true; pkill -9 -f 'cmake --build' >/dev/null 2>&1 || true; sleep 1"
Write-Host "[MVP1] Cleared any stale build processes."

$dockerExecArgs = @(
	"exec",
	"-d"
)

if ($GroqApiKey -or $env:GROQ_API_KEY) {
	$dockerExecArgs += @("-e", "USE_LLM_AUTOMATION=1")
	if ($GroqApiKey) {
		$dockerExecArgs += @("-e", "GROQ_API_KEY=$GroqApiKey")
	}
	elseif ($env:GROQ_API_KEY) {
		$dockerExecArgs += @("-e", "GROQ_API_KEY=$env:GROQ_API_KEY")
	}
	$dockerExecArgs += @("-e", "LLM_MISSION_PROMPT=$MissionPrompt")
}

docker @dockerExecArgs `
	-e DISPLAY=$env:DISPLAY `
	-e QT_X11_NO_MITSHM=1 `
	-e LIBGL_ALWAYS_SOFTWARE=1 `
	-e PX4_GZ_SIM_RENDER_ENGINE=ogre `
	-e GZ_SIM_RENDER_ENGINE=ogre `
	mvp1-sim bash -lc "bash /workspaces/drone/scripts/run_full_stack.sh"
Assert-LastExitCode "docker exec run_full_stack.sh"

docker exec -d `
	-e DISPLAY=$env:DISPLAY `
	-e QT_X11_NO_MITSHM=1 `
	-e LIBGL_ALWAYS_SOFTWARE=1 `
	-e GZ_SIM_RENDER_ENGINE=ogre `
mvp1-sim bash -lc "nohup bash /workspaces/drone/scripts/start_gz_gui.sh >/tmp/gz_gui.log 2>&1 < /dev/null &"
Assert-LastExitCode "docker exec gz sim -g"

Write-Host "[MVP1] Full stack started in the background. Use 'docker logs -f mvp1-sim' to watch PX4 and autonomy startup."
