param(
    [string]$BaseUrl = "http://localhost:3000"
)

$ErrorActionPreference = "Continue"
$Results = @()

function Add-Result {
    param([string]$Test, [string]$Status, [string]$Detail)
    $Results += [PSCustomObject]@{Test=$Test; Status=$Status; Detail=$Detail}
    $icon = if ($Status -eq "PASS") { "[PASS]" } elseif ($Status -eq "FAIL") { "[FAIL]" } else { "[WARN]" }
    Write-Host "$icon $Test : $Detail"
}

Write-Host "`n=========================================" -ForegroundColor Cyan
Write-Host "New API Deployment Verification Report" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Target: $BaseUrl"
Write-Host "Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`n"

Write-Host "--- Container Status ---" -ForegroundColor Yellow
$containers = @("new-api", "new-api-postgres", "new-api-redis")
foreach ($c in $containers) {
    $status = docker inspect --format='{{.State.Status}}' $c 2>$null
    $health = docker inspect --format='{{.State.Health.Status}}' $c 2>$null
    if ($status -eq "running") {
        Add-Result "Container: $c" "PASS" "Status: running, Health: $health"
    } else {
        Add-Result "Container: $c" "FAIL" "Status: $status, Health: $health"
    }
}

Write-Host "`n--- Network Connectivity ---" -ForegroundColor Yellow
$portListen = netstat -ano | Select-String ":3000 " | Select-String "LISTENING"
if ($portListen) {
    Add-Result "Port 3000 listening" "PASS" "Port is open and listening"
} else {
    Add-Result "Port 3000 listening" "FAIL" "Port is not listening"
}

Write-Host "`n--- API Health Check ---" -ForegroundColor Yellow
try {
    $response = Invoke-WebRequest -Uri "$BaseUrl/api/status" -UseBasicParsing -TimeoutSec 10
    $body = $response.Content | ConvertFrom-Json
    if ($body.success -eq $true) {
        Add-Result "API /api/status" "PASS" "HTTP $($response.StatusCode), success=true"
    } else {
        Add-Result "API /api/status" "FAIL" "HTTP $($response.StatusCode), success=$($body.success)"
    }
} catch {
    Add-Result "API /api/status" "FAIL" "Request failed: $($_.Exception.Message)"
}

Write-Host "`n--- API Response Time ---" -ForegroundColor Yellow
$times = @()
for ($i = 0; $i -lt 3; $i++) {
    try {
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        $null = Invoke-WebRequest -Uri "$BaseUrl/api/status" -UseBasicParsing -TimeoutSec 10
        $sw.Stop()
        $times += $sw.ElapsedMilliseconds
    } catch {
        $times += -1
    }
}
$validTimes = $times | Where-Object { $_ -gt 0 }
if ($validTimes.Count -gt 0) {
    $avg = [math]::Round(($validTimes | Measure-Object -Average).Average)
    Add-Result "API Response Time" "PASS" "Avg: ${avg}ms (samples: $($validTimes -join ', ')ms)"
} else {
    Add-Result "API Response Time" "FAIL" "All requests failed"
}

Write-Host "`n--- Frontend Access ---" -ForegroundColor Yellow
try {
    $fe = Invoke-WebRequest -Uri $BaseUrl -UseBasicParsing -TimeoutSec 15
    if ($fe.StatusCode -eq 200) {
        Add-Result "Frontend page" "PASS" "HTTP $($fe.StatusCode), content length: $($fe.Content.Length)"
    } else {
        Add-Result "Frontend page" "FAIL" "HTTP $($fe.StatusCode)"
    }
} catch {
    Add-Result "Frontend page" "FAIL" "Request failed: $($_.Exception.Message)"
}

Write-Host "`n--- Application Logs ---" -ForegroundColor Yellow
$logErrors = docker logs new-api --tail=100 2>&1 | Select-String -Pattern "error|panic|fatal" -CaseSensitive:$false
if ($logErrors.Count -eq 0) {
    Add-Result "Log error check" "PASS" "No error/panic/fatal entries in recent logs"
} else {
    Add-Result "Log error check" "WARN" "Found $($logErrors.Count) error-like entries in recent logs"
}

Write-Host "`n--- Resource Usage ---" -ForegroundColor Yellow
$stats = docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}" new-api new-api-postgres new-api-redis 2>&1
Write-Host $stats

Write-Host "`n=========================================" -ForegroundColor Cyan
$passCount = ($Results | Where-Object { $_.Status -eq "PASS" }).Count
$failCount = ($Results | Where-Object { $_.Status -eq "FAIL" }).Count
$warnCount = ($Results | Where-Object { $_.Status -eq "WARN" }).Count
Write-Host "Summary: PASS=$passCount, FAIL=$failCount, WARN=$warnCount" -ForegroundColor $(if ($failCount -gt 0) {"Red"} elseif ($warnCount -gt 0) {"Yellow"} else {"Green"})
Write-Host "=========================================`n" -ForegroundColor Cyan

$Results | Format-Table -AutoSize | Out-String | Write-Host
