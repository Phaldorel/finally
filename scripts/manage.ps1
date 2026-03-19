param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("start", "stop", "restart")]
    [string]$Command,
    [switch]$Build
)

$ContainerName = "finally-app"
$ImageName = "finally"

function Start-Finally {
    if ($Build -or !(docker image inspect $ImageName 2>$null)) {
        Write-Host "Building Docker image..."
        docker build -t $ImageName .
    }

    docker rm -f $ContainerName 2>$null

    Write-Host "Starting FinAlly..."
    docker run -d `
        --name $ContainerName `
        -p 8000:8000 `
        -v finally-data:/app/db `
        --env-file .env `
        $ImageName

    Write-Host "Waiting for app to be ready..."
    for ($i = 1; $i -le 60; $i++) {
        try {
            $response = Invoke-WebRequest -Uri "http://localhost:8000/api/health" -UseBasicParsing -ErrorAction Stop
            if ($response.StatusCode -eq 200) {
                Write-Host "FinAlly is ready at http://localhost:8000"
                Start-Process "http://localhost:8000"
                return
            }
        } catch {}
        Start-Sleep -Seconds 1
    }
    Write-Error "App did not start within 60 seconds"
    exit 1
}

function Stop-Finally {
    Write-Host "Stopping FinAlly..."
    docker rm -f $ContainerName 2>$null
    Write-Host "Stopped. Data volume preserved."
}

switch ($Command) {
    "start" { Start-Finally }
    "stop" { Stop-Finally }
    "restart" { Stop-Finally; Start-Finally }
}
