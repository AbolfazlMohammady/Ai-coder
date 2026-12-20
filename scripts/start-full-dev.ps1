[CmdletBinding()]
param(
    [switch]$SkipGitUpdate,
    [switch]$NoBuild,
    [int]$StartupTimeoutSeconds = 300
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$composeFiles = @("-f", "compose.yaml", "-f", "compose.full-dev.yaml", "--profile", "full-dev")

function Invoke-Git {
    param([string[]]$Arguments)
    & git @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Git command failed (exit $LASTEXITCODE): git $($Arguments -join ' ')"
    }
}

function Invoke-Docker {
    param(
        [string[]]$Arguments,
        [switch]$Quiet
    )

    # Windows PowerShell 5.1 can turn native stderr (including Docker's harmless
    # DOCKER_INSECURE_NO_IPTABLES_RAW warning) into a terminating NativeCommandError
    # when ErrorActionPreference is Stop. Temporarily use Continue only while invoking
    # docker, then rely on its actual exit code for success/failure.
    $previousErrorActionPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = "Continue"
        if ($Quiet) {
            & docker @Arguments *> $null
        }
        else {
            & docker @Arguments 2>&1 | ForEach-Object { Write-Host $_ }
        }
        $dockerExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }

    return $dockerExitCode
}

function Invoke-Compose {
    param([string[]]$Arguments)
    $allArguments = @("compose") + $script:composeFiles + $Arguments
    $composeExitCode = Invoke-Docker -Arguments $allArguments
    if ($composeExitCode -ne 0) {
        throw "Docker Compose failed (exit $composeExitCode): docker compose $($script:composeFiles -join ' ') $($Arguments -join ' ')"
    }
}

function Get-DotEnvValue {
    param([string]$Name, [string]$DefaultValue)
    $match = Select-String -Path ".env" -Pattern ("^" + [regex]::Escape($Name) + "=(.*)$") |
        Select-Object -Last 1
    if ($null -eq $match) { return $DefaultValue }
    return $match.Matches[0].Groups[1].Value.Trim()
}

function Test-HttpEndpoint {
    param([string]$Url)
    try {
        $null = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
        return $true
    }
    catch {
        return $false
    }
}

function Test-ComposeExec {
    param([string[]]$Command)
    $allArguments = @("compose") + $script:composeFiles + @("exec", "-T") + $Command
    return ((Invoke-Docker -Arguments $allArguments -Quiet) -eq 0)
}

Push-Location $repoRoot
try {
    Write-Host "`n=== AI-Coder Full Development Environment ===" -ForegroundColor Cyan

    if (-not (Test-Path ".git")) {
        throw "Run this script from a cloned AI-Coder repository. Git metadata was not found."
    }

    $branch = (& git branch --show-current).Trim()
    if ($LASTEXITCODE -ne 0 -or $branch -ne "main") {
        throw "This workflow is restricted to the main branch. Current branch: '$branch'."
    }

    if (-not $SkipGitUpdate) {
        $workingChanges = & git status --porcelain
        if ($LASTEXITCODE -ne 0) { throw "Could not inspect the Git working tree." }
        if ($workingChanges) {
            throw "Local tracked or untracked changes were found. Nothing was stashed or overwritten. Commit or move those changes yourself, then rerun; use -SkipGitUpdate only when you intentionally want to start the current checkout."
        }

        Write-Host "[1/6] Fetching and fast-forwarding origin/main..."
        Invoke-Git @("fetch", "origin", "main")
        Invoke-Git @("pull", "--ff-only", "origin", "main")
    }
    else {
        Write-Warning "Git update skipped. The current local checkout will be used."
    }

    $head = (& git rev-parse --short HEAD).Trim()
    if ($LASTEXITCODE -ne 0) { throw "Could not read the current Git commit." }
    Write-Host "Using commit: $head" -ForegroundColor Green

    if (-not (Test-Path ".env")) {
        if (-not (Test-Path ".env.example")) {
            throw ".env and .env.example are both missing."
        }
        Write-Host "[2/6] Creating a local .env with generated development passwords..."
        $pgPassword = [guid]::NewGuid().ToString("N")
        $grafanaPassword = [guid]::NewGuid().ToString("N")
        $envContent = Get-Content ".env.example" -Raw
        $envContent = [regex]::Replace($envContent, "(?m)^POSTGRES_PASSWORD=.*$", "POSTGRES_PASSWORD=$pgPassword")
        $envContent = [regex]::Replace(
            $envContent,
            "(?m)^DATABASE_URL=.*$",
            "DATABASE_URL=postgresql+asyncpg://ai_coder:$pgPassword@db:5432/ai_coder"
        )
        $envContent += [Environment]::NewLine + "GRAFANA_ADMIN_PASSWORD=$grafanaPassword" + [Environment]::NewLine
        [System.IO.File]::WriteAllText((Join-Path $repoRoot ".env"), $envContent, [System.Text.UTF8Encoding]::new($false))
        Write-Host "Generated local Grafana password: $grafanaPassword" -ForegroundColor Yellow
        Write-Warning "Keep this password private. It is stored only in the ignored .env file."
    }
    else {
        Write-Host "[2/6] Existing .env found; preserving it."
    }

    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        throw "Docker CLI was not found. Install/start Docker Desktop and retry."
    }
    # Use the same native-command wrapper for Windows PowerShell 5.1 and PowerShell 7.
    $dockerInfoExitCode = Invoke-Docker -Arguments @("info") -Quiet
    if ($dockerInfoExitCode -ne 0) {
        throw "Docker Engine is unavailable (docker info exit code $dockerInfoExitCode). Start Docker Desktop and wait until its engine is running."
    }

    Write-Host "[3/6] Validating the complete Compose configuration..."
    Invoke-Compose @("config", "--quiet")

    Write-Host "[4/6] Recreating the one-shot migration container, then building and starting all services..."
    # Remove only the previous migration container so every startup checks the current Alembic head.
    # This never removes PostgreSQL, Redis, or monitoring volumes.
    Invoke-Compose @("rm", "-f", "migrate")

    # Full-dev is cache-first by default: never contact a registry during startup.
    # If an image is missing, Compose fails clearly instead of downloading unexpectedly.
    $upArguments = @("up", "-d", "--pull", "never")
    if (-not $NoBuild) {
        $upArguments += "--build"
    }
    Invoke-Compose $upArguments

    $webPort = Get-DotEnvValue "WEB_PORT" "8080"
    $apiPort = Get-DotEnvValue "API_PORT" "8000"
    $flowerPort = Get-DotEnvValue "FLOWER_PORT" "5555"
    $prometheusPort = Get-DotEnvValue "PROMETHEUS_PORT" "9090"
    $grafanaPort = Get-DotEnvValue "GRAFANA_PORT" "3000"

    Write-Host "[5/6] Waiting for database, migrations, API, frontend, worker and observability..."
    $deadline = (Get-Date).AddSeconds($StartupTimeoutSeconds)
    $checks = [ordered]@{
        api = $false
        frontend = $false
        redis = $false
        celery_worker = $false
        flower = $false
        prometheus = $false
        grafana = $false
    }

    do {
        $checks.api = Test-HttpEndpoint "http://127.0.0.1:$apiPort/health/ready"
        $checks.frontend = Test-HttpEndpoint "http://127.0.0.1:$webPort/"
        $checks.redis = (Test-ComposeExec @("redis", "redis-cli", "ping"))
        $checks.celery_worker = (Test-ComposeExec @("worker", "celery", "-A", "app.jobs.celery_app:celery_app", "inspect", "ping", "--timeout=2"))
        $checks.flower = Test-HttpEndpoint "http://127.0.0.1:$flowerPort/"
        $checks.prometheus = Test-HttpEndpoint "http://127.0.0.1:$prometheusPort/-/ready"
        $checks.grafana = Test-HttpEndpoint "http://127.0.0.1:$grafanaPort/api/health"

        $pending = @($checks.GetEnumerator() | Where-Object { -not $_.Value })
        if ($pending.Count -eq 0) { break }
        Start-Sleep -Seconds 5
    } while ((Get-Date) -lt $deadline)

    Write-Host "`n[6/6] Service status:"
    Invoke-Compose @("ps", "-a")

    $failedChecks = @($checks.GetEnumerator() | Where-Object { -not $_.Value })
    if ($failedChecks.Count -gt 0) {
        Write-Host "`nThe following readiness checks did not pass: $($failedChecks.Key -join ', ')" -ForegroundColor Red
        Write-Host "`nRecent migration/API/worker logs:" -ForegroundColor Yellow
        $logArguments = @("compose") + $composeFiles + @("logs", "--tail=100", "migrate", "api", "worker", "redis", "flower", "prometheus", "grafana")
        $null = Invoke-Docker -Arguments $logArguments
        throw "Full development startup did not pass every readiness check. Review the logs above; no database volume was deleted."
    }

    Write-Host "`nAI-Coder full development stack is ready." -ForegroundColor Green
    Write-Host "Frontend:   http://localhost:$webPort"
    Write-Host "API docs:   http://localhost:$apiPort/docs"
    Write-Host "Flower:     http://localhost:$flowerPort"
    Write-Host "Prometheus: http://localhost:$prometheusPort"
    Write-Host "Grafana:    http://localhost:$grafanaPort"
    Write-Host "Grafana user: $(Get-DotEnvValue 'GRAFANA_ADMIN_USER' 'admin')"
    Write-Host "Grafana password: $(Get-DotEnvValue 'GRAFANA_ADMIN_PASSWORD' 'local-dev-admin')"
    Write-Host "Inference: deterministic MOCK demo; no model is downloaded or started."
    Write-Host "PostgreSQL data and named volumes were preserved."
}
catch {
    Write-Host ("ERROR: " + $_) -ForegroundColor Red
    exit 1
}
finally {
    Pop-Location
}
