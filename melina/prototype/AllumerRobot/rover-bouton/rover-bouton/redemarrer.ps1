$ErrorActionPreference = 'Stop'
$serverPath = Join-Path $PSScriptRoot 'serve.ps1'
$servers = Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" |
    Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($serverPath, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 }
foreach ($server in $servers) {
    if ($server.ProcessId -ne $PID) {
        Stop-Process -Id $server.ProcessId -Force -ErrorAction SilentlyContinue
    }
}
$arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$serverPath`""
Start-Process -FilePath 'powershell.exe' -ArgumentList $arguments -WindowStyle Hidden
Start-Sleep -Seconds 2
Start-Process 'http://127.0.0.1:8765/'
