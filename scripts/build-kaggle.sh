#!/bin/bash
# LASTxOS ISO Builder for Kaggle Notebook
# Paste this entire block into a Kaggle notebook cell and run it.

set -e

echo "=== LASTxOS ISO Builder ==="
echo "Disk space available:"
df -h /

# Install build tools
echo "--- Installing build tools ---"
apt-get update -qq
apt-get install -y -qq live-build debootstrap squashfs-tools xorriso isolinux \
    syslinux-common grub-pc-bin grub-efi-amd64-bin mtools dosfstools \
    rsync p7zip-full curl wget git python3 2>/dev/null

# Download LASTxOS project
echo "--- Downloading LASTxOS project ---"
cd /kaggle/working
rm -rf LASTxOS
git clone https://github.com/growingintogaming-bot/LASTxOS.git
cd LASTxOS

# Build the ISO
echo "--- Building LASTxOS ISO (this takes 30-60 minutes) ---"
chmod +x scripts/*.sh auto/config
sh ./scripts/build.sh

# Check result
if [ -f dist/LASTxOS-1-amd64.iso ]; then
    echo ""
    echo "=== BUILD SUCCESSFUL ==="
    ls -lh dist/
    echo ""
    echo "Download the ISO from the Kaggle output files."
else
    echo "Build failed. Check the logs above."
fi
