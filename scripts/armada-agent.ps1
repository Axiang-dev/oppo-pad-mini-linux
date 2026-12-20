# SPDX-License-Identifier: GPL-2.0-only
param(
    [ValidateSet('Inspect', 'Prepare', 'Plan', 'Install')][string]$Action = 'Inspect',
    [ValidatePattern('^[A-Za-z0-9._:-]+$')][string]$Serial,
    [string]$PackageDirectory,
    [string]$LocalTemplate,
    [string]$AssetsDirectory,
    [string]$RootfsDirectory,
    [string]$OutputDirectory,
    [switch]$BuildFromSource,
    [ValidatePattern('^[0-9a-f]{64}$')][string]$ApprovedPlan
)

$ErrorActionPreference = 'Stop'
if ($ApprovedPlan -and $Action -ne 'Install') {
    throw 'Only Install accepts -ApprovedPlan.'
}
if ($Action -eq 'Install' -and -not $ApprovedPlan) {
    throw 'Run Plan first and get the tablet owner to approve its exact operation.'
}
if ($LocalTemplate -and $Action -in @('Plan', 'Install')) {
    throw 'Plan and Install use the NativeMulti.dtb inside the selected package.'
}
if (($AssetsDirectory -or $RootfsDirectory -or $BuildFromSource) -and $Action -ne 'Prepare') {
    throw 'Only Prepare accepts -AssetsDirectory, -RootfsDirectory or -BuildFromSource.'
}
if (($AssetsDirectory -or $RootfsDirectory) -and ($BuildFromSource -or $LocalTemplate)) {
    throw 'The prebuilt assets supply their own boot template.'
}
if ($OutputDirectory -and -not $RootfsDirectory) {
    throw '-OutputDirectory requires -RootfsDirectory.'
}

$adb = (Get-Command adb.exe -ErrorAction Stop).Source
$python = (Get-Command python.exe -ErrorAction Stop).Source
$deviceLines = & $adb devices
if ($LASTEXITCODE -ne 0) { throw 'Could not list ADB devices.' }
$devices = @(foreach ($line in $deviceLines) {
    if ($line -match '^([A-Za-z0-9._:-]+)\s+(\S+)\s*$') {
        [PSCustomObject]@{ Serial = $Matches[1]; State = $Matches[2] }
    }
})
if (-not $Serial) {
    if ($devices.Count -ne 1) {
        throw 'Connect one tablet, or use -Serial with the tablet selected by its owner.'
    }
    $Serial = $devices[0].Serial
}
$selected = @($devices | Where-Object Serial -CEQ $Serial)
if ($selected.Count -ne 1 -or $selected[0].State -cne 'device') {
    throw 'Boot the selected tablet into ColorOS and allow USB debugging on its screen.'
}

$template = '-'
if ($AssetsDirectory) {
    $AssetsDirectory = (Resolve-Path -LiteralPath $AssetsDirectory).ProviderPath
    $LocalTemplate = Join-Path $AssetsDirectory 'NativeMulti.dtb'
}
if ($Action -in @('Plan', 'Install')) {
    if (-not $PackageDirectory) { throw 'Pass -PackageDirectory from Prepare.' }
    $package = (Resolve-Path -LiteralPath $PackageDirectory).ProviderPath
    $LocalTemplate = Join-Path $package 'NativeMulti.dtb'
}
$probe = @((Join-Path $PSScriptRoot 'collect-opd2515-coloros.py'), '--adb', $adb, '--serial', $Serial, '--inspect-install')
if ($LocalTemplate) {
    $template = (Resolve-Path -LiteralPath $LocalTemplate).ProviderPath
    $probe += @('--local-template', $template)
} elseif (-not $BuildFromSource) {
    $probe += '--release-template'
}
$probeJson = & $python @probe
if ($LASTEXITCODE -ne 0) { throw 'The read-only ColorOS check failed. Review the reported prerequisite.' }
$layout = ($probeJson -join "`n") | ConvertFrom-Json
if ($layout.model -cne 'OPD2515' -or $layout.root_partition -cne '/dev/block/sda17' -or
    $layout.efi_partition -cne '/dev/block/sda16') {
    throw 'The selected tablet does not have the supported layout.'
}

if ($Action -eq 'Inspect') {
    [ordered]@{
        Stage = 'INSPECTED'
        Serial = $Serial
        Device = $layout
        Preparation = 'Windows with a prebuilt rootfs, or an existing verified package'
    } | ConvertTo-Json -Depth 4
    exit 0
}

if ($Action -eq 'Prepare') {
    $repo = Split-Path -Parent $PSScriptRoot
    if (-not $RootfsDirectory) {
        $wsl = (Get-Command wsl.exe -ErrorAction Stop).Source
        $distros = @(& $wsl --list --quiet | ForEach-Object { ($_ -replace "`0", '').Trim() } | Where-Object { $_ })
        if ($LASTEXITCODE -ne 0) { throw 'Could not list WSL distributions.' }
        if ($distros -contains 'Ubuntu-24.04') { $distro = 'Ubuntu-24.04' }
        elseif ($distros -contains 'Ubuntu') { $distro = 'Ubuntu' }
        else { throw 'Pass -RootfsDirectory for prebuilt rootfs installation, or configure Ubuntu 24.04 WSL for local builds.' }
        $uid = (& $wsl -d $distro -- id -u | Out-String).Trim()
        if ($LASTEXITCODE -ne 0 -or $uid -notmatch '^\d+$') { throw 'Could not identify the WSL user.' }
    }
    if ($BuildFromSource) {
        & $wsl -d $distro -u root --cd $repo -- bash scripts/prepare-opd2515-wsl.sh $Serial $adb $uid agent $template
        exit $LASTEXITCODE
    }
    $local = Join-Path $env:LOCALAPPDATA 'OPD2515-Armada'
    $null = New-Item -ItemType Directory -Path $local -Force
    $assetArgs = @()
    if ($AssetsDirectory) {
        $assetArgs += '--verify-only'
    } else {
        $releaseLock = Get-Content -LiteralPath (Join-Path $repo 'armada/opd2515-release-assets.json') -Raw | ConvertFrom-Json
        $AssetsDirectory = Join-Path $local $releaseLock.tag
    }
    & $python (Join-Path $PSScriptRoot 'fetch-opd2515-release-assets.py') $AssetsDirectory @assetArgs
    if ($LASTEXITCODE -ne 0) { throw 'Could not verify the prebuilt release assets.' }
    if ($RootfsDirectory) {
        $RootfsDirectory = (Resolve-Path -LiteralPath $RootfsDirectory).ProviderPath
        $parent = $local
        if ($OutputDirectory) { $parent = (Resolve-Path -LiteralPath $OutputDirectory).ProviderPath }
        $output = Join-Path $parent ('armada-install-' + [guid]::NewGuid().ToString('N'))
        & $python (Join-Path $PSScriptRoot 'prepare-opd2515-cloud-package.py') $RootfsDirectory $AssetsDirectory $output --adb $adb --serial $Serial
        exit $LASTEXITCODE
    }
    $deviceInputs = Join-Path $local ('device-' + [guid]::NewGuid().ToString('N'))
    & $python (Join-Path $PSScriptRoot 'stage-opd2515-installer-inputs.py') $deviceInputs --adb $adb --serial $Serial
    if ($LASTEXITCODE -ne 0) { throw 'Could not prepare the selected tablet firmware.' }
    & $wsl -d $distro -u root --cd $repo -- bash scripts/prepare-opd2515-prebuilt-wsl.sh $AssetsDirectory $deviceInputs $uid
    exit $LASTEXITCODE
}

$installer = Join-Path $PSScriptRoot 'install-opd2515.ps1'
$address = Join-Path $package 'bluetooth-address'
$manifestPath = Join-Path $package 'SHA256SUMS'
$manifest = Get-Content -LiteralPath $manifestPath
$entry = @(foreach ($line in $manifest) {
    if ($line -cmatch '^([a-f0-9]{64})  (NativeArmadaLocal\.efi)$') { $Matches[2] }
})
$rawHash = @(foreach ($line in $manifest) {
    if ($line -cmatch '^([a-f0-9]{64})  armada-root\.ext4$') { $Matches[1] }
})
$compressedHash = (Get-Content -LiteralPath (Join-Path $package 'armada-root.ext4.gz.sha256') -Raw).Trim()
if ($entry.Count -ne 1 -or $rawHash.Count -ne 1 -or
    $compressedHash -cnotmatch '^([a-f0-9]{64})  armada-root\.ext4\.gz$') {
    throw 'The agent workflow requires a complete NativeArmadaLocal installation package.'
}
$compressedHash = $Matches[1]
$partUuid = (Get-Content -LiteralPath (Join-Path $package 'armada-root-partuuid') -Raw).Trim()
if ($partUuid -cne $layout.root_partuuid) { throw 'This package belongs to a different root partition.' }
$manifestHash = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToLowerInvariant()
$binding = @($Serial, $layout.coloros_build, $layout.root_partuuid, $layout.root_capacity_bytes,
    $manifestHash, $compressedHash) -join "`n"
$sha = [Security.Cryptography.SHA256]::Create()
try { $id = ([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($binding))) -replace '-', '').ToLowerInvariant() }
finally { $sha.Dispose() }
$installerArgs = @('-NoProfile', '-File', $installer, '-PackageDirectory', $package,
    '-Serial', $Serial, '-BluetoothAddressFile', $address)
if ($Action -eq 'Plan') {
    & powershell.exe @installerArgs
    if ($LASTEXITCODE -ne 0) { throw 'The package failed installation preflight.' }
    [ordered]@{
        Stage = 'AWAITING_OWNER_APPROVAL'
        PlanId = $id
        Serial = $Serial
        Model = $layout.model
        Package = $package
        RootPartition = $layout.root_partition
        RootPartUuid = $layout.root_partuuid
        RootBytes = 34359738368
        RootImageSha256 = $rawHash[0]
        EfiPartition = $layout.efi_partition
        EfiEntry = 'EFI/Armada/NativeArmadaLocal.efi'
        RootOperation = if ($manifest -cmatch '  opd2515-device-addon\.tar\.gz$') {
            'Overwrite the existing armada-root filesystem and install the selected tablet firmware'
        } else { 'Overwrite the existing armada-root filesystem' }
        EfiOperation = 'Add the verified files in EFI/Armada'
    } | ConvertTo-Json -Depth 4
    exit 0
}

if ($ApprovedPlan -cne $id) {
    throw 'The selected device, partition or package changed. Run Plan again and obtain approval.'
}
& powershell.exe @installerArgs -Write
exit $LASTEXITCODE
