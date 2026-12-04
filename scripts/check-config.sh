#!/bin/sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

for script in \
    "$project_dir/auto/config" \
    "$project_dir"/scripts/*.sh \
    "$project_dir"/config/hooks/live/*.hook.chroot \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-doctor \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-info \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-install-app \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-control-center \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-agent-gui \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-agent-kill \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-hardware-report \
    "$project_dir"/config/includes.chroot/usr/local/sbin/lastxos-update \
    "$project_dir"/config/includes.chroot/usr/local/sbin/lastxos-smoke-check; do
    sh -n "$script"
done

for script in \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-agent \
    "$project_dir"/config/includes.chroot/usr/local/bin/lastxos-security-toolkit; do
    python3 -m py_compile "$script"
done

required_files="
$project_dir/config/package-lists/desktop.list.chroot
$project_dir/config/includes.chroot/etc/os-release
$project_dir/config/includes.chroot/etc/apt/apt.conf.d/20auto-upgrades
$project_dir/config/includes.chroot/etc/apt/apt.conf.d/52lastxos-unattended-upgrades
$project_dir/config/includes.chroot/etc/sysctl.d/99-lastxos-hardening.conf
$project_dir/config/includes.chroot/etc/ufw/ufw.conf
$project_dir/config/includes.chroot/etc/firefox/policies/policies.json
$project_dir/config/includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xsettings.xml
$project_dir/config/includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/xfce4-panel.xml
$project_dir/config/includes.chroot/usr/share/backgrounds/lastxos/wallpaper.png
$project_dir/config/includes.chroot/usr/share/pixmaps/lastxos-logo.svg
$project_dir/config/includes.chroot/usr/local/bin/lastxos-control-center
$project_dir/config/includes.chroot/usr/local/bin/lastxos-doctor
$project_dir/config/includes.chroot/usr/local/bin/lastxos-hardware-report
$project_dir/config/includes.chroot/etc/lastxos/agent-policy.json
$project_dir/config/includes.chroot/usr/local/bin/lastxos-agent
$project_dir/config/includes.chroot/usr/local/bin/lastxos-agent-kill
$project_dir/config/includes.chroot/usr/local/bin/lastxos-agent-gui
$project_dir/config/includes.chroot/usr/local/bin/lastxos-security-toolkit
$project_dir/config/includes.chroot/etc/systemd/system/lastxos-agent.service
$project_dir/config/includes.chroot/usr/share/applications/lastxos-agent.desktop
$project_dir/config/includes.chroot/usr/share/applications/lastxos-security-toolkit.desktop
$project_dir/config/includes.chroot/usr/share/applications/calamares-install-debian.desktop
"

for file in $required_files; do
    if [ ! -s "$file" ]; then
        printf 'Missing required file: %s\n' "$file" >&2
        exit 1
    fi
done

for setting in "--distribution trixie" "--uefi-secure-boot enable"; do
    if ! grep -Fq -- "$setting" "$project_dir/auto/config"; then
        printf 'Missing required live-build setting: %s\n' "$setting" >&2
        exit 1
    fi
done

for package in linux-image-amd64 shim-signed grub-efi-amd64-signed calamares \
    unattended-upgrades apparmor-utils ufw flatpak gnome-software \
    deja-dup wine64 gamemode zram-tools; do
    if ! grep -Fxq -- "$package" "$project_dir/config/package-lists/desktop.list.chroot"; then
        printf 'Missing required package: %s\n' "$package" >&2
        exit 1
    fi
done

if command -v xmllint >/dev/null 2>&1; then
    xmllint --noout \
        "$project_dir/config/includes.chroot/etc/xdg/xfce4/xfconf/xfce-perchannel-xml/"*.xml \
        "$project_dir/config/includes.chroot/usr/share/pixmaps/lastxos-logo.svg" \
        "$project_dir/assets/logo.svg"
fi

printf '%s\n' "LASTxOS configuration checks passed."
