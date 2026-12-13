# Local synthetic installation only. Run from PowerShell with Docker Desktop.
[CmdletBinding()]
param([ValidateSet("Start","Stop","Status")][string]$Action="Start")
$ErrorActionPreference="Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Invoke-Docker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw "Docker returned exit code $LASTEXITCODE" }
}
Invoke-Docker info | Out-Null
Invoke-Docker compose version | Out-Null
if (-not (Test-Path -LiteralPath ".env")) {
    if ($Action -ne "Start") { throw "No existe .env; no se ha iniciado ninguna instalacion." }
    $bytes=New-Object byte[] 32
    $rng=[System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    $secret=([BitConverter]::ToString($bytes)).Replace("-","").ToLowerInvariant()
    $template=[IO.File]::ReadAllText((Join-Path (Get-Location) ".env.example"))
    $config=$template.Replace("POSTGRES_PASSWORD=replace-with-long-random-secret","POSTGRES_PASSWORD=$secret")
    $file=[IO.File]::Open((Join-Path (Get-Location) ".env"),[IO.FileMode]::CreateNew)
    try {
        $raw=[Text.Encoding]::UTF8.GetBytes($config)
        $file.Write($raw,0,$raw.Length)
    } finally { $file.Dispose() }
    Remove-Variable secret,config,raw,bytes
    Write-Host "Configuracion local creada. No comparta .env."
}
$compose=@("compose","--env-file",".env","-f","compose.yml","-f","compose.https.yml","-f","compose.student.yml")
# Inspect resolved configuration without displaying credentials.
$d=(Invoke-Docker @compose config --format json | Out-String | ConvertFrom-Json).services
$p=$d.db.environment.POSTGRES_PASSWORD
if ($p.Length -lt 32 -or $p -eq "replace-with-long-random-secret") { throw "Configure un secreto propio." }
foreach ($entry in @(@{Name="gateway";Port=8443;Site="PPDD_SITE"},@{Name="student_gateway";Port=8444;Site="PPDD_STUDENT_SITE"})) {
    $s=$d.($entry.Name)
    $ports=@($s.ports)
    if ($ports.Count -ne 1 -or $ports[0].host_ip -ne "127.0.0.1" -or [int]$ports[0].published -ne $entry.Port -or [int]$ports[0].target -ne 443 -or $s.environment.($entry.Site) -ne "localhost") {
        throw "Solo se admite la configuracion local estandar."
    }
}
foreach ($name in @("db","backend","frontend","student_frontend")) {
    if ($d.$name.ports) { throw "Servicio interno con puerto publicado." }
}
Remove-Variable p,d
switch ($Action) {
    "Start" { Invoke-Docker @compose up --build -d }
    "Stop" { Invoke-Docker @compose stop }
}
Invoke-Docker @compose ps
if ($Action -eq "Start") {
    Write-Host "Gestion: https://localhost:8443"
    Write-Host "Alumnado: https://localhost:8444"
    Write-Host "Verifique las CA y configure el administrador segun docs/INSTALLATION.md."
}
