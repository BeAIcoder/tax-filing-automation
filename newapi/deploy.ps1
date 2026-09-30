param(
    [switch]$StopOld,
    [switch]$SkipPull,
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$DeployDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$LogFile = Join-Path $DeployDir "deploy_$(Get-Date -Format 'yyyyMMdd_HHmmss').log"

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "[$timestamp] [$Level] $Message"
    Write-Host $line
    Add-Content -Path $LogFile -Value $line
}

function Test-DockerRunning {
    try {
        $null = docker info 2>&1
        if ($LASTEXITCODE -ne 0) { throw "Docker not running" }
        Write-Log "Docker daemon is running"
        return $true
    } catch {
        Write-Log "Docker daemon is NOT running. Please start Docker Desktop." "ERROR"
        return $false
    }
}

function Stop-OldOneApi {
    Write-Log "Checking for existing one-api containers..."
    $oldContainers = @("one-api", "one-api-redis")
    foreach ($name in $oldContainers) {
        $exists = docker ps -a --filter "name=$name" --format "{{.Names}}" 2>$null
        if ($exists) {
            Write-Log "Stopping and removing old container: $name"
            if (-not $DryRun) {
                docker stop $name 2>$null
                docker rm $name 2>$null
            }
        }
    }
    $oldComposeDir = Join-Path (Split-Path -Parent $DeployDir) "oneapi"
    if (Test-Path (Join-Path $oldComposeDir "docker-compose.yml")) {
        Write-Log "Stopping old oneapi docker-compose services..."
        if (-not $DryRun) {
            Push-Location $oldComposeDir
            docker compose down 2>$null
            Pop-Location
        }
    }
    Write-Log "Old one-api containers stopped successfully"
}

function Start-NewApi {
    Write-Log "Starting New API deployment..."
    
    if (-not $SkipPull) {
        Write-Log "Pulling latest images..."
        if (-not $DryRun) {
            docker compose pull 2>&1 | ForEach-Object { Write-Log $_ }
        }
    }
    
    Write-Log "Starting services..."
    if (-not $DryRun) {
        docker compose up -d 2>&1 | ForEach-Object { Write-Log $_ }
    }
    
    Write-Log "Waiting for services to become healthy..."
    $maxWait = 120
    $elapsed = 0
    while ($elapsed -lt $maxWait) {
        if (-not $DryRun) {
            $status = docker compose ps --format "table {{.Name}}\t{{.Status}}" 2>&1
            Write-Log "Current status:`n$status"
            $healthy = $status | Select-String "healthy"
            $running = $status | Select-String "running"
            if (($healthy.Count -ge 2) -and ($running.Count -ge 3)) {
                Write-Log "All services are healthy!"
                return $true
            }
        }
        Start-Sleep -Seconds 10
        $elapsed += 10
    }
    
    Write-Log "Timed out waiting for services to become healthy" "WARN"
    return $false
}

Write-Log "========================================="
Write-Log "New API Production Deployment Script"
Write-Log "========================================="
Write-Log "Deploy directory: $DeployDir"
Write-Log "Dry run: $DryRun"

if (-not (Test-DockerRunning)) {
    exit 1
}

if (-not (Test-Path (Join-Path $DeployDir ".env"))) {
    Write-Log ".env file not found! Copy .env.example to .env and configure it." "ERROR"
    exit 1
}

Set-Location $DeployDir

if ($StopOld) {
    Stop-OldOneApi
}

$success = Start-NewApi

if ($success -or $DryRun) {
    Write-Log "Deployment completed successfully!"
    Write-Log "Access New API at: http://localhost:3000"
    Write-Log "Default login: root / 123456"
    Write-Log "IMPORTANT: Change the default password immediately after first login!"
} else {
    Write-Log "Deployment may have issues. Check logs above." "WARN"
    docker compose ps 2>&1 | ForEach-Object { Write-Log $_ }
    docker compose logs --tail=50 2>&1 | ForEach-Object { Write-Log $_ }
}

Write-Log "Deploy log saved to: $LogFile"
