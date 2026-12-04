#!/bin/sh
set -eu

iso=${1:-dist/LASTxOS-1-amd64.iso}
if [ ! -s "$iso" ]; then
    printf 'ISO not found: %s\n' "$iso" >&2
    exit 1
fi

for command in xorriso unsquashfs sbverify sha256sum; do
    if ! command -v "$command" >/dev/null 2>&1; then
        printf 'Required verification tool is missing: %s\n' "$command" >&2
        exit 1
    fi
done

iso=$(readlink -f "$iso")
output_dir=$(dirname "$iso")
checksum_file="$output_dir/SHA256SUMS"
tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT INT TERM

if [ ! -s "$checksum_file" ]; then
    printf 'Checksum file not found: %s\n' "$checksum_file" >&2
    exit 1
fi

(cd "$output_dir" && sha256sum -c SHA256SUMS)

xorriso -indev "$iso" -report_el_torito plain > "$tmp_dir/el-torito.txt" 2>&1
grep -Eqi '0x00|BIOS' "$tmp_dir/el-torito.txt"
grep -Eqi '0xef|EFI' "$tmp_dir/el-torito.txt"

xorriso -osirrox on -indev "$iso" \
    -extract /live/filesystem.squashfs "$tmp_dir/filesystem.squashfs" >/dev/null 2>&1
xorriso -osirrox on -indev "$iso" \
    -extract /live/filesystem.packages "$tmp_dir/filesystem.packages" >/dev/null 2>&1

if ! xorriso -osirrox on -indev "$iso" -extract /EFI "$tmp_dir/EFI" >/dev/null 2>&1; then
    xorriso -osirrox on -indev "$iso" -extract /efi "$tmp_dir/EFI" >/dev/null 2>&1
fi

bootx64=$(find "$tmp_dir/EFI" -type f -iname 'bootx64.efi' -print -quit)
grubx64=$(find "$tmp_dir/EFI" -type f -iname 'grubx64.efi' -print -quit)
if [ -z "$bootx64" ] || [ -z "$grubx64" ]; then
    printf '%s\n' "Signed EFI boot files were not found." >&2
    exit 1
fi

sbverify --list "$bootx64" > "$tmp_dir/bootx64-signatures.txt" 2>&1
sbverify --list "$grubx64" > "$tmp_dir/grubx64-signatures.txt" 2>&1
grep -qi signature "$tmp_dir/bootx64-signatures.txt"
grep -qi signature "$tmp_dir/grubx64-signatures.txt"

unsquashfs -cat "$tmp_dir/filesystem.squashfs" etc/os-release > "$tmp_dir/os-release"
grep -q '^ID=lastxos$' "$tmp_dir/os-release"
grep -q '^VERSION_CODENAME=trixie$' "$tmp_dir/os-release"

for path in \
    etc/sysctl.d/99-lastxos-hardening.conf \
    etc/ufw/ufw.conf \
    etc/calamares/branding/lastxos/branding.desc \
    etc/apparmor.d \
    usr/local/bin/lastxos-control-center \
    usr/local/bin/lastxos-doctor \
    usr/local/sbin/lastxos-update \
    usr/local/sbin/lastxos-smoke-check \
    etc/systemd/system/lastxos-smoke.service; do
    unsquashfs -ls "$tmp_dir/filesystem.squashfs" "$path" | grep -q "$path"
done

if unsquashfs -ls "$tmp_dir/filesystem.squashfs" usr/sbin/sshd 2>/dev/null | grep -q sshd; then
    printf '%s\n' "sshd must not be installed by default." >&2
    exit 1
fi

for package in linux-image-amd64 shim-signed grub-efi-amd64-signed calamares \
    unattended-upgrades apparmor apparmor-utils ufw flatpak gnome-software \
    wine64 gamemode zram-tools; do
    grep -Eq "^${package}[[:space:]]" "$tmp_dir/filesystem.packages"
done

printf '%s\n' "ISO verification passed: checksum, BIOS/UEFI boot, signed EFI chain, identity, security policy, and required packages."
