#!/bin/sh
set -eu

base_iso=${1:-base.iso}
output_iso=${2:-dist/LASTxOS-1-amd64.iso}

if [ ! -f "$base_iso" ]; then
    echo "Base ISO not found: $base_iso" >&2
    exit 1
fi

echo "=== Building LASTxOS from Debian base ==="
echo "Base: $base_iso"
echo "Output: $output_iso"

work_dir=$(mktemp -d)
trap 'rm -rf "$work_dir"' EXIT

# Extract base ISO
echo "--- Extracting base ISO ---"
mkdir -p "$work_dir/iso"
xorriso -osirrox on -indev "$base_iso" -extract / "$work_dir/iso" >/dev/null 2>&1

# Extract squashfs
echo "--- Extracting filesystem ---"
mkdir -p "$work_dir/rootfs"
unsquashfs -f -d "$work_dir/rootfs" "$work_dir/iso/live/filesystem.squashfs" >/dev/null 2>&1

# Apply LASTxOS customization
echo "--- Applying LASTxOS customization ---"

# Copy all custom files
project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
if [ -d "$project_dir/config/includes.chroot" ]; then
    cp -a "$project_dir/config/includes.chroot/." "$work_dir/rootfs/"
fi

# Set hostname and OS identity
echo "lastxos" > "$work_dir/rootfs/etc/hostname"
cat > "$work_dir/rootfs/etc/os-release" << 'EOF'
PRETTY_NAME="LASTxOS 1"
NAME="LASTxOS"
VERSION_ID="1"
VERSION="1 (Trixie)"
VERSION_CODENAME=trixie
ID=lastxos
ID_LIKE=debian
ANSI_COLOR="0;38;2;41;211;176"
LOGO=lastxos-logo
EOF

echo "LASTxOS 1 \n \l" > "$work_dir/rootfs/etc/issue"

# Install packages from the list
echo "--- Installing packages ---"
if [ -f "$project_dir/config/package-lists/desktop.list.chroot" ]; then
    # Copy package list to chroot
    cp "$project_dir/config/package-lists/desktop.list.chroot" "$work_dir/rootfs/tmp/"
    
    # Extract package names (skip comments and empty lines)
    pkgs=$(grep -v '^#' "$project_dir/config/package-lists/desktop.list.chroot" | grep -v '^$' | tr '\n' ' ')
    
    # Install packages in the chroot
    chroot "$work_dir/rootfs" /bin/bash -c "
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq
        apt-get install -y -qq --no-install-recommends $pkgs
        apt-get clean
        rm -rf /var/lib/apt/lists/*
    " 2>/dev/null || echo "Package install had warnings (continuing)"
fi

# Set executable permissions
chmod +x "$work_dir"/rootfs/usr/local/bin/* 2>/dev/null || true
chmod +x "$work_dir"/rootfs/usr/local/sbin/* 2>/dev/null || true
chmod +x "$work_dir"/rootfs/usr/sbin/* 2>/dev/null || true

# Enable services
mkdir -p "$work_dir/rootfs/etc/systemd/system/multi-user.target.wants"
for unit in ufw.service apt-daily.timer apt-daily-upgrade.timer zramswap.service auditd.service; do
    src="$work_dir/rootfs/lib/systemd/system/$unit"
    dest="$work_dir/rootfs/etc/systemd/system/multi-user.target.wants/$unit"
    if [ -f "$src" ]; then
        ln -sf "$src" "$dest"
    fi
done

# Build knowledge database
if [ -f "$work_dir/rootfs/usr/local/share/lastxos/knowledge/build-db.py" ]; then
    chroot "$work_dir/rootfs" python3 /usr/local/share/lastxos/knowledge/build-db.py 2>/dev/null || true
fi

# Create agent directories
mkdir -p "$work_dir/rootfs/var/log/lastxos-agent" "$work_dir/rootfs/var/backups/lastxos"
chmod 700 "$work_dir/rootfs/var/log/lastxos-agent" "$work_dir/rootfs/var/backups/lastxos"

# Configure Calamares branding
if [ -d "$work_dir/rootfs/etc/calamares/branding/debian" ]; then
    cp -a "$work_dir/rootfs/etc/calamares/branding/debian" "$work_dir/rootfs/etc/calamares/branding/lastxos"
    cp "$work_dir/rootfs/usr/share/lastxos/calamares/branding.desc" "$work_dir/rootfs/etc/calamares/branding/lastxos/" 2>/dev/null || true
    cp "$work_dir/rootfs/usr/share/pixmaps/lastxos-logo.svg" "$work_dir/rootfs/etc/calamares/branding/lastxos/" 2>/dev/null || true
    sed -i 's/^branding: .*/branding: lastxos/' "$work_dir/rootfs/etc/calamares/settings.conf" 2>/dev/null || true
fi

# Repack squashfs
echo "--- Repacking filesystem ---"
rm -f "$work_dir/iso/live/filesystem.squashfs"
mksquashfs "$work_dir/rootfs" "$work_dir/iso/live/filesystem.squashfs" -comp xz -noappend >/dev/null 2>&1

# Update checksums
echo "--- Updating checksums ---"
cd "$work_dir/iso"
find . -type f ! -name md5sum.txt ! -name SHA256SUMS -exec md5sum {} + > md5sum.txt 2>/dev/null || true
cd - >/dev/null

# Create new ISO
echo "--- Creating ISO ---"
mkdir -p "$(dirname "$output_iso")"
xorriso -as mkisofs \
    -r -J -joliet-long -l \
    -iso-level 3 \
    -partition_offset 16 \
    -append_partition 2 0xef "$work_dir/iso/boot/grub/efi.img" \
    -appended_part_as_gpt \
    -c boot.catalog \
    -b boot/grub/i386-pc/eltorito.img \
    -no-emul-boot -boot-load-size 4 -boot-info-table \
    --grub2-boot-info --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img \
    -eltorito-alt-boot -e --interval:appended_partition_2:all:: -no-emul-boot \
    -o "$output_iso" \
    "$work_dir/iso" >/dev/null 2>&1

# Generate checksum
cd "$(dirname "$output_iso")"
sha256sum "$(basename "$output_iso")" > SHA256SUMS

echo "=== LASTxOS ISO built successfully ==="
echo "Output: $output_iso"
echo "Checksum: $(dirname "$output_iso")/SHA256SUMS"
ls -lh "$output_iso"
