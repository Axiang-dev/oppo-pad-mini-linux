# SPDX-License-Identifier: GPL-2.0-only
param(
    [Parameter(Mandatory = $true)][string]$PackageDirectory,
    [Parameter(Mandatory = $true)][ValidatePattern('^[A-Za-z0-9._:-]+$')][string]$Serial,
    [Parameter(Mandatory = $true)][string]$BluetoothAddressFile,
    [switch]$Write
)

$ErrorActionPreference = 'Stop'
Import-Module Microsoft.PowerShell.Utility -ErrorAction Stop
$script:opdAdbPath = (Get-Command adb.exe -ErrorAction Stop).Source
$env:ANDROID_SERIAL = $Serial

function Invoke-OpdTransferCommand([string]$Arguments, [int]$TimeoutSeconds) {
    $settings = New-Object System.Diagnostics.ProcessStartInfo
    $settings.FileName = $script:opdAdbPath
    $settings.Arguments = $Arguments
    $settings.UseShellExecute = $false
    $settings.CreateNoWindow = $true
    $settings.RedirectStandardOutput = $true
    $settings.RedirectStandardError = $true
    $process = [System.Diagnostics.Process]::Start($settings)
    try {
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        if (-not $process.WaitForExit($TimeoutSeconds * 1000)) {
            try { $process.Kill() } catch [System.InvalidOperationException] { }
            return @{ ExitCode = -1; Output = ''; ErrorText = 'ADB client timed out' }
        }
        if (-not $stdout.Wait(3000) -or -not $stderr.Wait(3000)) {
            return @{ ExitCode = -1; Output = ''; ErrorText = 'ADB output did not close' }
        }
        return @{ ExitCode = $process.ExitCode; Output = $stdout.Result.Trim(); ErrorText = $stderr.Result.Trim() }
    } finally { $process.Dispose() }
}

function Get-OpdRemotePartHash([string]$Path) {
    $command = 'shell -T "if test -f ''{0}''; then sha256sum ''{0}''; fi"' -f $Path
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        $result = Invoke-OpdTransferCommand $command 20
        if ($result.ExitCode -eq 0) { return $result.Output.Split(' ')[0] }
        if ($attempt -lt 3) { Start-Sleep -Seconds 2 }
    }
    throw "ADB could not read the staged part checksum. $($result.ErrorText)"
}

$adbState = (adb get-state | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $adbState -ne 'device') { throw 'Boot ColorOS and authorize USB debugging first' }
$expectedAddress = (Get-Content -LiteralPath $BluetoothAddressFile -Raw).Trim()
$deviceAddress = (adb shell -T 'su -c "settings get secure bluetooth_address"' | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $expectedAddress -notmatch '^(?:[0-9A-F]{2}:){5}[0-9A-F]{2}$' -or $deviceAddress -ne $expectedAddress) {
    throw 'The package address does not match the selected OPD2515'
}
$archive = Get-Item -LiteralPath (Join-Path $PackageDirectory 'armada-root.ext4.gz')
$checksumLine = Get-Content -LiteralPath (Join-Path $PackageDirectory 'armada-root.ext4.gz.sha256')
if ($checksumLine -notmatch '^([0-9a-f]{64})  armada-root\.ext4\.gz$') { throw 'Invalid compressed image checksum' }
$compressedHash = $Matches[1]
$manifest = Get-Content -LiteralPath (Join-Path $PackageDirectory 'SHA256SUMS')
$rawChecksumLine = $manifest | Where-Object { $_ -match '  armada-root\.ext4$' }
if ($rawChecksumLine -notmatch '^([0-9a-f]{64})  armada-root\.ext4$') { throw 'Invalid raw image checksum' }
$rawHash = $Matches[1]
$expectedPartUuid = ''
$partUuidPath = Join-Path $PackageDirectory 'armada-root-partuuid'
if (Test-Path -LiteralPath $partUuidPath -PathType Leaf) {
    $expectedPartUuid = (Get-Content -LiteralPath $partUuidPath -Raw).Trim().ToLowerInvariant()
    if ($expectedPartUuid -notmatch '^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$') {
        throw 'Invalid Armada root partition UUID'
    }
    $partUuidHash = (Get-FileHash -LiteralPath $partUuidPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ((Get-Content -LiteralPath (Join-Path $PackageDirectory 'SHA256SUMS')) -notcontains "$partUuidHash  armada-root-partuuid") {
        throw 'Armada root partition UUID file failed its checksum'
    }
} elseif (Test-Path -LiteralPath (Join-Path $PackageDirectory 'NativeGh184Runtime.efi')) {
    throw 'The Runtime package requires its Armada root partition UUID file'
}

$privateNames = @('opd2515-device-addon.tar.gz', 'device-files.sha256')
$privateHashes = @{}
$hasPrivateFiles = @($manifest | Where-Object { $_ -cmatch '  (opd2515-device-addon\.tar\.gz|device-files\.sha256)$' }).Count -gt 0
if ($hasPrivateFiles) {
    if (-not $expectedPartUuid) { throw 'The private firmware package requires a target partition identifier' }
    foreach ($name in $privateNames) {
        $file = Get-Item -LiteralPath (Join-Path $PackageDirectory $name)
        $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($manifest -cnotcontains "$hash  $name") { throw "$name failed its package checksum" }
        $privateHashes[$name] = $hash
    }
    $addressHash = (Get-FileHash -LiteralPath $BluetoothAddressFile -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($manifest -cnotcontains "$addressHash  bluetooth-address") { throw 'The Bluetooth address file failed its package checksum' }
    $privateManifest = Get-Content -LiteralPath (Join-Path $PackageDirectory 'device-files.sha256')
    if ($privateManifest -cnotcontains "$addressHash  etc/opd2515/bluetooth-address") {
        throw 'The private overlay does not contain the selected tablet Bluetooth address'
    }
}

$remoteDirectory = '/data/local/tmp/opd-armada-' + $compressedHash.Substring(0, 16)
if ($hasPrivateFiles) { $remoteDirectory += '-' + $privateHashes[$privateNames[0]].Substring(0, 16) }
$targetCheck = @'
bytes=34359738368
if ! test -b /dev/block/by-name/armada-root || ! test -b /dev/block/by-name/armada-esp; then
    echo 'Expected existing armada-root and armada-esp partitions. Check the layout in ColorOS.' >&2
    exit 1
fi
target=$(readlink -f /dev/block/by-name/armada-root)
esp=$(readlink -f /dev/block/by-name/armada-esp)
printf '%s\n' "$target" "$esp" | grep -Ec '^/dev/block/sd[a-z]+[0-9]+$' | grep -qx 2
test -b "$target"
test -b "$esp"
test "$target" != "$esp"
target_sys="/sys/class/block/${target##*/}"
grep -qx 'PARTNAME=armada-root' "$target_sys/uevent"
expected_partuuid='__OPD_PARTUUID__'
if test -n "$expected_partuuid"; then
    test "$target" = /dev/block/sda17
    grep -qix "PARTUUID=$expected_partuuid" "$target_sys/uevent"
fi
grep -qx 'PARTNAME=armada-esp' "/sys/class/block/${esp##*/}/uevent"
test "$(id -u)" = 0
test "$(getprop ro.product.model)" = OPD2515
test "$(getprop sys.boot_completed)" = 1
capacity=$(blockdev --getsize64 "$target")
printf '%s\n' "$capacity" | awk -v bytes="$bytes" 'BEGIN { ok=0 } /^[0-9]+$/ { ok=($1+0 >= bytes+0) } END { exit !ok }'
device_number=$(cat "$target_sys"/dev)
if awk -v device="$device_number" '$3 == device { found=1 } END { exit !found }' /proc/1/mountinfo /proc/self/mountinfo; then
    echo 'Armada root is mounted' >&2
    exit 1
fi
test -z "$(ls -A "$target_sys"/holders)"
'@
$targetCheck = $targetCheck.Replace('__OPD_PARTUUID__', $expectedPartUuid)

$opdCapacityProbe = @'
set -eu
__OPD_TARGET_CHECK__
awk '$2 == "/data" && $3 != "tmpfs" { found=1 } END { exit !found }' /proc/mounts
df -k /data/local/tmp | awk 'END { print $4 }'
'@
$opdCapacity = $opdCapacityProbe.Replace('__OPD_TARGET_CHECK__', $targetCheck) | adb shell -T 'su -c sh'
if ($LASTEXITCODE -ne 0 -or $opdCapacity -notmatch '^\d+$') {
    throw 'Could not verify root access and disk staging capacity in ColorOS'
}
$opdRequiredKiB = [math]::Ceiling($archive.Length / 1KB) + 1GB / 1KB
if ($hasPrivateFiles) {
    foreach ($name in $privateNames) {
        $opdRequiredKiB += [math]::Ceiling((Get-Item -LiteralPath (Join-Path $PackageDirectory $name)).Length / 1KB)
    }
}
if ([long]$opdCapacity -lt $opdRequiredKiB) {
    throw 'Not enough free storage on /data for the image'
}

if (-not $Write) {
    # Large images often live on a WSL share. Buffer sequential reads across it.
    $localImage = [System.IO.FileStream]::new(
        $archive.FullName, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read,
        [System.IO.FileShare]::Read, 1MB, [System.IO.FileOptions]::SequentialScan)
    try {
        $localHash = (Get-FileHash -InputStream $localImage -Algorithm SHA256).Hash.ToLowerInvariant()
    } finally { $localImage.Dispose() }
    if ($localHash -ne $compressedHash) { throw 'The local compressed root image failed its SHA-256 checksum' }
    Write-Output 'ColorOS, ADB root, staging space, and armada-root passed preflight. No partition was written.'
    exit 0
}

adb shell -T "umask 077; mkdir -p '$remoteDirectory'"
if ($LASTEXITCODE -ne 0) { throw 'Could not create the ColorOS staging directory' }
Write-Output "ADB staging directory $remoteDirectory"

$chunkLength = 128MB
$chunkCount = [int][math]::Ceiling($archive.Length / $chunkLength)
$scratch = [System.IO.Path]::GetTempFileName()
try {
    $source = [System.IO.File]::OpenRead($archive.FullName)
    try {
        $buffer = New-Object byte[] 1MB
        for ($index = 0; $index -lt $chunkCount; $index++) {
            $partName = 'part-{0:D4}' -f $index
            $remotePart = "$remoteDirectory/$partName"
            $length = [math]::Min([long]$chunkLength, $archive.Length - $source.Position)
            $part = [System.IO.File]::Create($scratch)
            try {
                while ($length -gt 0) {
                    $read = $source.Read($buffer, 0, [int][math]::Min($length, $buffer.Length))
                    if ($read -eq 0) { throw 'Unexpected end of compressed image' }
                    $part.Write($buffer, 0, $read)
                    $length -= $read
                }
            } finally { $part.Dispose() }

            $partHash = (Get-FileHash -LiteralPath $scratch -Algorithm SHA256).Hash.ToLowerInvariant()
            if ((Get-OpdRemotePartHash $remotePart) -eq $partHash) { continue }
            $confirmCommand = 'shell -T "if printf ''%s  %s\n'' ''{0}'' ''{1}'' | sha256sum -c - >/dev/null 2>&1; then exit 0; fi; printf ''%s  %s\n'' ''{0}'' ''{1}.incomplete'' | sha256sum -c - && mv -f ''{1}.incomplete'' ''{1}''"' -f $partHash, $remotePart
            for ($attempt = 1; $attempt -le 3; $attempt++) {
                if ($attempt -gt 1 -and (Get-OpdRemotePartHash $remotePart) -eq $partHash) {
                    $confirm = @{ ExitCode = 0 }
                    break
                }
                if ((Get-OpdRemotePartHash "$remotePart.incomplete") -ne $partHash) {
                    $transfer = Invoke-OpdTransferCommand ('push -Z "{0}" "{1}.incomplete"' -f $scratch, $remotePart) 60
                    if ($transfer.ExitCode -ne 0) { Write-Output 'ADB upload interrupted. Checking the device copy.' }
                }
                $confirm = Invoke-OpdTransferCommand $confirmCommand 25
                if ($confirm.ExitCode -eq 0) { break }
                if ($attempt -lt 3) {
                    Write-Output "Retrying verification of $partName. $($confirm.ErrorText)"
                    Start-Sleep -Seconds 2
                }
            }
            if ($confirm.ExitCode -ne 0) {
                throw "A transferred part did not verify. $($confirm.ErrorText)"
            }
            Write-Output ('Verified part {0}/{1}' -f ($index + 1), $chunkCount)
        }
    } finally { $source.Dispose() }
} finally {
    Remove-Item -LiteralPath $scratch
}

$privateChecks = ''
$privateInstall = ''
$privateCleanup = ''
if ($hasPrivateFiles) {
    foreach ($name in $privateNames) {
        $destination = "$remoteDirectory/$name.incomplete"
        $transferred = Invoke-OpdTransferCommand ('push -Z "{0}" "{1}"' -f (Join-Path $PackageDirectory $name), $destination) 120
        if ($transferred.ExitCode -ne 0 -or (Get-OpdRemotePartHash $destination) -cne $privateHashes[$name]) {
            throw "The staged $name could not be verified"
        }
    }
    $privateChecks = @'
printf '%s  %s\n' '__OVERLAY_SHA__' "$staging/opd2515-device-addon.tar.gz.incomplete" \
    '__FILES_SHA__' "$staging/device-files.sha256.incomplete" | sha256sum -c -
gzip -dc "$staging/opd2515-device-addon.tar.gz.incomplete" | tar -tf - >/dev/null
'@
    $privateChecks = $privateChecks.Replace('__OVERLAY_SHA__', $privateHashes[$privateNames[0]]).
        Replace('__FILES_SHA__', $privateHashes[$privateNames[1]])
    $privateInstall = @'
point=$(mktemp -d /data/local/tmp/opd-rootfs-XXXXXXXX)
mounted=0
cleanup_root() {
    if [ "$mounted" = 1 ]; then umount "$point" || return; fi
    rmdir "$point"
}
trap cleanup_root EXIT
mount -t ext4 -o rw,nosuid,nodev,noexec "$target" "$point"
mounted=1
umask 000
gzip -dc "$staging/opd2515-device-addon.tar.gz.incomplete" | tar -xf - --numeric-owner -C "$point"
sync
umount "$point"
mounted=0
e2fsck -fn "$target"
mount -t ext4 -o ro,noload,nosuid,nodev,noexec "$target" "$point"
mounted=1
(
    cd "$point"
    sha256sum -c "$staging/device-files.sha256.incomplete"
    test "$(stat -c '%u:%g:%a' etc/opd2515/bluetooth-address)" = 0:0:600
    test "$(stat -c '%u:%g:%a' var/lib/opd2515/early-firmware)" = 0:0:700
    test "$(stat -c '%u:%g:%a' var/lib/opd2515/speaker-calibration)" = 0:0:700
)
umount "$point"
mounted=0
cleanup_root
trap - EXIT
echo ARMADA_PRIVATE_FIRMWARE_VERIFIED
'@
    $privateCleanup = 'rm -- "$staging/opd2515-device-addon.tar.gz.incomplete" "$staging/device-files.sha256.incomplete"'
}

$remoteScript = @'
set -eu
set -o pipefail
staging=__OPD_STAGING__
__OPD_TARGET_CHECK__
__OPD_PRIVATE_CHECKS__
set -- "$staging"/part-[0-9][0-9][0-9][0-9]
test "$#" -eq __OPD_PART_COUNT__
actual=$(cat "$@" | sha256sum)
test "${actual%% *}" = __OPD_COMPRESSED_SHA__
echo 'Complete compressed image checksum matches'
actual=$(cat "$@" | gzip -dc | sha256sum)
test "${actual%% *}" = __OPD_RAW_SHA__
echo 'Decompressed image checksum matches before writing'

printf 'Writing only %s\n' "$target"
cat "$@" | gzip -dc | dd of="$target" bs=4M conv=notrunc,fsync
printf 'Reading back %s bytes\n' "$bytes"
actual=$(dd if="$target" bs=4M count="$bytes" iflag=count_bytes status=none | sha256sum)
test "${actual%% *}" = __OPD_RAW_SHA__
echo 'Full image readback SHA-256 matches'
e2fsck -fn "$target"
__OPD_PRIVATE_INSTALL__
echo ARMADA_ROOT_INSTALL_VERIFIED
__OPD_PRIVATE_CLEANUP__
for part in "$@"; do rm -f -- "$part.incomplete"; done
rm -- "$@"
rmdir -- "$staging"
'@
$remoteScript = $remoteScript.Replace('__OPD_TARGET_CHECK__', $targetCheck).Replace('__OPD_STAGING__', $remoteDirectory).Replace('__OPD_PART_COUNT__', [string]$chunkCount).Replace('__OPD_COMPRESSED_SHA__', $compressedHash).Replace('__OPD_RAW_SHA__', $rawHash)
$remoteScript = $remoteScript.Replace('__OPD_PRIVATE_CHECKS__', $privateChecks).Replace('__OPD_PRIVATE_INSTALL__', $privateInstall).
    Replace('__OPD_PRIVATE_CLEANUP__', $privateCleanup)
$remoteScript | adb shell -T 'su -c sh'
if ($LASTEXITCODE -ne 0) { throw 'Armada root installation or readback failed. Keep the device in ColorOS for diagnosis.' }
