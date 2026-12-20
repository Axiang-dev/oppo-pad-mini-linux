# SPDX-License-Identifier: GPL-2.0-only
param([switch]$PrepareFromSource)

$ErrorActionPreference = 'Stop'
$adb = (Get-Command adb.exe -ErrorAction Stop).Source
$devices = @(& $adb devices | ForEach-Object {
    if ($_ -match '^([A-Za-z0-9._:-]+)\s+device\s*$') { $Matches[1] }
})
if ($LASTEXITCODE -ne 0 -or $devices.Count -ne 1) {
    throw 'Connect exactly one OPD2515 in ColorOS and allow USB debugging.'
}

function Read-LocalPath([string]$Prompt) {
    $value = (Read-Host $Prompt).Trim().Trim('"')
    return (Resolve-Path -LiteralPath $value).Path
}

if (-not $PrepareFromSource) {
    $package = Read-LocalPath 'Folder containing the downloaded rootfs parts or an existing Armada installation package'
    if (Test-Path -LiteralPath (Join-Path $package 'armada-root.ext4.sha256') -PathType Leaf) {
        $agentPath = Join-Path $PSScriptRoot 'armada-agent.ps1'
        $agent = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $agentPath, '-Serial', $devices[0])
        $prepared = $null
        & powershell.exe @agent -Action Prepare -RootfsDirectory $package -OutputDirectory $package | ForEach-Object {
            Write-Output $_
            if ($_ -match '^OPD2515_PACKAGE_READY=(.+)$') { $prepared = $Matches[1].Trim() }
        }
        if ($LASTEXITCODE -ne 0 -or -not $prepared) { throw 'The downloaded rootfs or device firmware did not verify.' }

        $planId = $null
        & powershell.exe @agent -Action Plan -PackageDirectory $prepared | ForEach-Object {
            Write-Output $_
            if ($_ -cmatch '^\s*"PlanId"\s*:\s*"([a-f0-9]{64})",?\s*$') { $planId = $Matches[1] }
        }
        if ($LASTEXITCODE -ne 0 -or -not $planId) { throw 'Preflight failed. Nothing was flashed.' }
        if ((Read-Host 'Type INSTALL to approve this plan') -cne 'INSTALL') {
            Write-Output 'Installation canceled. Keep the prepared package to resume later.'
            exit 0
        }
        & powershell.exe @agent -Action Install -PackageDirectory $prepared -ApprovedPlan $planId
        exit $LASTEXITCODE
    }
} else {
    $wsl = (Get-Command wsl.exe -ErrorAction Stop).Source
    $distros = @(& $wsl --list --quiet | ForEach-Object { ($_ -replace "`0", '').Trim() } | Where-Object { $_ })
    if ($LASTEXITCODE -ne 0) { throw 'Could not list WSL distributions.' }
    if ($distros -contains 'Ubuntu-24.04') { $distro = 'Ubuntu-24.04' }
    elseif ($distros -contains 'Ubuntu') { $distro = 'Ubuntu' }
    else { throw 'Install an Ubuntu 24.04 WSL distribution first.' }
    Write-Output "The installer will use $distro, install missing build tools and assemble a private package in WSL. Allow room for several dozen GiB of downloads and build files."
    if ((Read-Host 'Type PREPARE to run the read-only device check and build') -cne 'PREPARE') {
        Write-Output 'Preparation canceled.'
        exit 0
    }
    $repo = Split-Path -Parent $PSScriptRoot
    $uid = (& $wsl -d $distro -- id -u | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $uid -notmatch '^\d+$') { throw 'Could not identify the default WSL user.' }
    $package = $null
    & $wsl -d $distro -u root --cd $repo -- bash scripts/prepare-opd2515-wsl.sh $devices[0] $adb $uid |
        ForEach-Object {
            if ($_ -match '^OPD2515_PACKAGE_READY=(.+)$') { $package = $Matches[1].Trim() }
            else { Write-Output $_ }
        }
    if ($LASTEXITCODE -ne 0 -or -not $package) { throw 'Package preparation failed before flashing.' }
    $package = (Resolve-Path -LiteralPath $package).Path
}
$address = Join-Path $package 'bluetooth-address'
if (-not (Test-Path -LiteralPath $address -PathType Leaf)) {
    $address = Read-LocalPath 'Path to the bluetooth-address file collected from this tablet'
}
$installer = Join-Path $PSScriptRoot 'install-opd2515.ps1'
$installerArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $installer,
    '-PackageDirectory', $package, '-Serial', $devices[0], '-BluetoothAddressFile', $address)
& powershell.exe @installerArgs
if ($LASTEXITCODE -ne 0) { throw 'Preflight failed. Nothing was flashed.' }

Write-Output 'Installing overwrites the armada-root filesystem and adds the matching EFI pair.'
if ((Read-Host 'Type INSTALL to continue') -cne 'INSTALL') {
    Write-Output 'Installation canceled.'
    exit 0
}
& powershell.exe @installerArgs -Write
exit $LASTEXITCODE
