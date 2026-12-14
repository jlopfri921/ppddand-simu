# Exercise the packaged launcher in a disposable directory with a Docker test double.
$ErrorActionPreference = 'Stop'
$root = Join-Path ([IO.Path]::GetTempPath()) ("ppdd test " + [guid]::NewGuid().ToString('N'))
$source = Split-Path $PSScriptRoot -Parent
$commands = New-Object 'System.Collections.Generic.List[string]'
$state = @{ misconfigured = $false; offline = $false }
function docker {
    $global:LASTEXITCODE = 0
    $line = $args -join ' '
    $commands.Add($line)
    if ($line -eq 'info' -and $state.offline) { $global:LASTEXITCODE = 1; return }
    if ($line -like '* config --format json') {
        $hostIp = if ($state.misconfigured) { '0.0.0.0' } else { '127.0.0.1' }
        $testConfig = @{
            services = @{
                db = @{environment=@{POSTGRES_PASSWORD=('x' * 64)}}
                gateway = @{environment=@{PPDD_SITE='localhost'};ports=@(@{published=8443;target=443;host_ip=$hostIp})}
                student_gateway = @{environment=@{PPDD_STUDENT_SITE='localhost'};ports=@(@{published=8444;target=443;host_ip='127.0.0.1'})}
            }
        }
        $testConfig | ConvertTo-Json -Depth 8
    }
    if ($line -match 'root.crt (prueba-[a-z_]+\.crt)$') {
        Set-Content -LiteralPath $Matches[1] -Value 'test certificate placeholder'
    }
}
New-Item -ItemType Directory -Path (Join-Path $root 'scripts') -Force | Out-Null
Push-Location $root
try {
    Copy-Item (Join-Path $source 'scripts/Start-Local.ps1') 'scripts/'
    Copy-Item (Join-Path $source '.env.example') '.'
    Set-Content -LiteralPath '.env' -Value 'untouched'
    $original = (Get-FileHash -LiteralPath '.env').Hash
    $entry = Join-Path $root 'scripts/Start-Local.ps1'
    & $entry -Action Preview | Out-Null
    $hash = (Get-FileHash -LiteralPath '.env.preview').Hash
    $project = "ppdd-prueba-" + $hash.Substring(0,12).ToLowerInvariant()
    if ((Get-Content '.env.preview' -Raw) -notmatch 'POSTGRES_PASSWORD=[a-f0-9]{64}') { throw 'Preview configuration missing' }
    & $entry -Action StopPreview | Out-Null
    & $entry -Action Preview | Out-Null
    if ((Get-FileHash -LiteralPath '.env.preview').Hash -ne $hash) { throw 'Preview identity changed' }
    if ((Get-FileHash -LiteralPath '.env').Hash -ne $original) { throw 'Normal installation modified' }
    $composeCalls = @($commands | Where-Object { $_ -like 'compose --env-file*' })
    if (@($composeCalls | Where-Object { $_ -notlike "compose --env-file .env.preview * --project-name $project *" }).Count) { throw 'Wrong Compose project' }
    foreach ($suffix in @(' up --build -d',' exec -e PPDD_SAMPLE_MODE=isolated-local-preview backend python *',' cp scripts/preview.py backend:/tmp/preview.py')) {
        if (@($composeCalls | Where-Object { $_ -like ("*" + $suffix) }).Count -ne 2) { throw "Expected two invocations of $suffix" }
    }
    if (@($composeCalls | Where-Object { $_ -like '* stop' }).Count -ne 1) { throw 'Stop not issued' }
    if ($composeCalls -match ' down ') { throw 'Unexpected removal' }
    foreach ($mode in @('offline','misconfigured')) {
        $commands.Clear()
        $state[$mode] = $true
        $refused = $false
        try { & $entry -Action Preview | Out-Null } catch { $refused = $true }
        if (!$refused -or ($commands -match ' up ')) { throw "Expected refusal for $mode" }
        $state[$mode] = $false
    }
    Write-Host 'Launcher startup, stop, repeat, isolation and failure checks passed'
} finally {
    Pop-Location
    Remove-Item -LiteralPath $root -Recurse -Force
}
