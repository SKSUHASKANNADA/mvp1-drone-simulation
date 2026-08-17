param(
	[string]$GroqApiKey,
	[string]$MissionPrompt = "Survey the classroom slowly, avoid obstacles, and land safely after 180 seconds."
)

$ErrorActionPreference = "Stop"

if (-not $GroqApiKey -and -not $env:GROQ_API_KEY) {
	throw "Provide -GroqApiKey or set GROQ_API_KEY in the environment."
}

& "$PSScriptRoot/launch_full_stack.ps1" -GroqApiKey $GroqApiKey -MissionPrompt $MissionPrompt