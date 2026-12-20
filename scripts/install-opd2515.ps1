# SPDX-License-Identifier: GPL-2.0-only
param(
    [Parameter(Mandatory = $true)][string]$PackageDirectory,
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Za-z0-9._:-]+$')][string]$Serial,
    [Parameter(Mandatory = $true)][string]$BluetoothAddressFile,
    [switch]$Write
)

$ErrorActionPreference = 'Stop'
Import-Module Microsoft.PowerShell.Utility -ErrorAction Stop
$adb = (Get-Command adb.exe -ErrorAction Stop).Source
$package = (Resolve-Path -LiteralPath $PackageDirectory).ProviderPath
$address = (Resolve-Path -LiteralPath $BluetoothAddressFile).ProviderPath
$rootInstaller = Join-Path $PSScriptRoot 'install-opd2515-rootfs.ps1'
$manifest = Get-Content -LiteralPath (Join-Path $package 'SHA256SUMS')
$entries = @(foreach ($line in $manifest) {
    if ($line -cmatch '^[a-f0-9]{64}  (Native[A-Za-z0-9]{1,32})\.efi$') { $Matches[1] }
})
if ($entries.Count -ne 1 -or $entries[0] -eq 'NativeGh184') {
    throw 'Expected a single independent EFI entry in the package'
}
$entry = $entries[0]
$efiFiles = @()
$installLayout = 'existing'

function Get-VerifiedHash([string]$Name) {
    $hash = (Get-FileHash -LiteralPath (Join-Path $package $Name) -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($manifest -notcontains "$hash  $Name") { throw "$Name failed its package checksum" }
    return $hash
}

$dtbHash = Get-VerifiedHash 'NativeMulti.dtb'
if ($entry -ceq 'NativeArmadaLocal') {
    $efiFiles += 'NativeMulti.dtb'
    $installLayout = 'portable'
}
$null = Get-VerifiedHash 'armada-root-partuuid'
$partUuid = (Get-Content -LiteralPath (Join-Path $package 'armada-root-partuuid') -Raw).Trim().ToLowerInvariant()
if ($partUuid -notmatch '^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$') {
    throw 'Invalid armada-root partition identifier'
}

if ($entry -cin @('NativeArmadaCfg', 'NativeArmadaFw', 'NativeArmadaRadio', 'NativeArmadaLocal')) {
    $configName = 'ArmadaRoot.cfg'
    $configBytes = [IO.File]::ReadAllBytes((Join-Path $package $configName))
    $config = [Text.Encoding]::ASCII.GetString($configBytes)
    $uuidPattern = '[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}'
    if ($configBytes.Length -ne 115 -or
        $config -cnotmatch "^OPD2515_ARMADA_ROOT_V1`nPARTUUID=($uuidPattern)`nROOTUUID=($uuidPattern)`n\z" -or
        $Matches[1] -cne $partUuid) {
        throw 'ArmadaRoot.cfg does not identify the selected Armada partition'
    }
    $filesystemUuid = $Matches[2] -replace '-', ''
    $rootFile = [IO.File]::OpenRead((Join-Path $package 'armada-root.ext4.gz'))
    try {
        $decoder = [IO.Compression.GZipStream]::new($rootFile, [IO.Compression.CompressionMode]::Decompress)
        $reader = [IO.BinaryReader]::new($decoder)
        try { $superblock = $reader.ReadBytes(2048) }
        finally { $reader.Dispose() }
    } finally { $rootFile.Dispose() }
    if ($superblock.Length -ne 2048 -or $superblock[1080] -ne 0x53 -or $superblock[1081] -ne 0xEF -or
        [Text.Encoding]::ASCII.GetString($superblock, 1144, 16).TrimEnd([char]0) -cne 'armada-root' -or
        ([BitConverter]::ToString($superblock, 1128, 16) -replace '-', '').ToLowerInvariant() -cne $filesystemUuid) {
        throw 'ArmadaRoot.cfg does not match the packaged Armada root filesystem'
    }
    $efiFiles += $configName
}
if ($entry -cin @('NativeArmadaRadio', 'NativeArmadaLocal')) {
    $efiFiles += @('NativeRadio.dtb', 'Radio-qupv3fw.elf', 'Radio-ornbcscal10.b11',
        'Radio-ornbcscal10.bin', 'Radio-ornbtfw10.tlv', 'Radio-ornnv10.bin')
}
$efiFiles += @("$entry.img", "$entry.efi")
$espChecksums = @(foreach ($file in $efiFiles) {
    "$(Get-VerifiedHash $file)  $file"
}) -join "`n"

$espScript = @'
set -eu
test "$(id -u)" = 0
test "$(getprop ro.product.model)" = OPD2515
test "$(getprop sys.boot_completed)" = 1
esp=$(readlink -f /dev/block/by-name/armada-esp)
root=$(readlink -f /dev/block/by-name/armada-root)
test "$root" = /dev/block/sda17
test "$esp" = /dev/block/sda16
test -b "$esp"
test -b "$root"
grep -qx PARTNAME=armada-esp /sys/class/block/sda16/uevent
grep -qx PARTNAME=armada-root /sys/class/block/sda17/uevent
grep -qix 'PARTUUID=__PARTUUID__' /sys/class/block/sda17/uevent
test "$(blockdev --getsize64 "$esp")" = 536870912
device=$(cat /sys/class/block/sda16/dev)
if awk -v device="$device" '$3==device {found=1} END {exit !found}' /proc/1/mountinfo /proc/self/mountinfo; then
    echo 'Armada EFI partition is already mounted' >&2
    exit 1
fi
point=$(mktemp -d /data/local/tmp/opd-esp-XXXXXXXX)
mounted=0
cleanup() {
    cd /
    if [ "$mounted" = 1 ]; then umount "$point" || return; fi
    rmdir "$point"
}
trap cleanup EXIT
mount -t vfat -o ro,nosuid,nodev,noexec "$esp" "$point"
mounted=1
armada="$point/EFI/Armada"
test -d "$point/EFI"
if [ '__LAYOUT__' = existing ]; then
    (
        cd "$armada"
        printf '%s  %s\n' '__DTB_SHA__' NativeMulti.dtb | sha256sum -c -
        test -s NativeGh184.efi
        test -s NativeGh184.img
    )
fi
check_existing() {
    if [ -e "$1" ]; then
        printf '%s  %s\n' "$2" "$1" | sha256sum -c - || return 1
    fi
    test ! -e "$1.opd-pending"
}
checksums='__ESP_CHECKSUMS__'
files='__ESP_FILES__'
check_existing_set() {
    printf '%s\n' "$checksums" | while read -r checksum file; do
        check_existing "$file" "$checksum" || return 1
    done
}
verify_set() {
    printf '%s\n' "$checksums" | sha256sum -c -
}
if [ -d "$armada" ]; then
    (cd "$armada"; check_existing_set)
else
    test ! -e "$armada"
fi
test "$(df -k "$point" | awk 'END {print $4}')" -gt 96000
if [ '__MODE__' = check ]; then
    echo ARMADA_ESP_PREFLIGHT_VERIFIED
    exit 0
fi
stage='__STAGE__'
(
    cd "$stage"
    verify_set
)
cd /
umount "$point"
mounted=0
mount -t vfat -o rw,nosuid,nodev,noexec "$esp" "$point"
mounted=1
if [ '__LAYOUT__' = portable ]; then mkdir -p "$armada"; fi
cd "$armada"
check_existing_set
for file in $files; do
    if [ ! -e "$file" ]; then
        cp "$stage/$file" "$file.opd-pending"
        test "$(sha256sum < "$file.opd-pending")" = "$(sha256sum < "$stage/$file")"
        mv -n "$file.opd-pending" "$file"
        test ! -e "$file.opd-pending"
    fi
done
sync
cd /
umount "$point"
mounted=0
mount -t vfat -o ro,nosuid,nodev,noexec "$esp" "$point"
mounted=1
cd "$point/EFI/Armada"
verify_set
cd /
umount "$point"
mounted=0
for file in $files; do rm "$stage/$file"; done
rmdir "$stage"
echo ARMADA_ESP_INSTALL_VERIFIED
'@
$espScript = $espScript.Replace('__PARTUUID__', $partUuid).Replace('__DTB_SHA__', $dtbHash).Replace('__LAYOUT__', $installLayout).
    Replace('__ESP_CHECKSUMS__', $espChecksums).Replace('__ESP_FILES__', ($efiFiles -join ' '))

function Invoke-EspStep([string]$Mode, [string]$StagingDirectory, [string]$Marker) {
    $result = $espScript.Replace('__MODE__', $Mode).Replace('__STAGE__', $StagingDirectory) |
        & $adb -s $Serial shell -T 'su -c sh'
    $status = $LASTEXITCODE
    $result | Write-Output
    if ($status -ne 0 -or $result -notcontains $Marker) { throw "Armada EFI step failed: $Mode" }
}

function Invoke-RootStep([bool]$WriteImage) {
    $argsForRoot = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $rootInstaller, '-PackageDirectory', $package,
        '-Serial', $Serial, '-BluetoothAddressFile', $address)
    if ($WriteImage) { $argsForRoot += '-Write' }
    & powershell.exe @argsForRoot
    if ($LASTEXITCODE -ne 0) { throw 'Armada root partition step failed' }
}

Invoke-RootStep $false
Invoke-EspStep 'check' '' 'ARMADA_ESP_PREFLIGHT_VERIFIED'
if (-not $Write) {
    Write-Output 'Checks passed. Run again with -Write to install the verified root image and EFI pair.'
    exit 0
}

$stage = (& $adb -s $Serial shell -T 'mktemp -d /data/local/tmp/opd-runtime-XXXXXXXX' | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $stage -notmatch '^/data/local/tmp/opd-runtime-[A-Za-z0-9]{8}$') {
    throw 'Could not create ColorOS EFI staging directory'
}
foreach ($file in $efiFiles) {
    & $adb -s $Serial push -Z (Join-Path $package $file) "$stage/$file"
    if ($LASTEXITCODE -ne 0) { throw "Could not transfer $file" }
}
Invoke-RootStep $true
Invoke-EspStep 'install' $stage 'ARMADA_ESP_INSTALL_VERIFIED'
Write-Output "Installation verified. Reboot using EFI/Armada/$entry.efi in BDS."
