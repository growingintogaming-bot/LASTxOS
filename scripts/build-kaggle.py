# LASTxOS Builder v3 — Fixed chroot apt sources
import subprocess, os

def run(cmd):
    print(f"$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout: print(r.stdout[-2000:])
    if r.returncode != 0: print(f"exit: {r.returncode}")
    return r.returncode

print("=== LASTxOS Builder v3 ===")
os.chdir("/kaggle/working")

# Install tools
run("apt-get install -y -qq squashfs-tools xorriso rsync wget 2>&1 | tail -2")

# Download Debian 13 XFCE live ISO
if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    print("\n=== Downloading Debian ISO (~3.5GB) ===")
    run("wget -q 'https://cdimage.debian.org/mirror/cdimage/archive/13.0.0-live/amd64/iso-hybrid/debian-live-13.0.0-amd64-xfce.iso' -O debian.iso")

if not os.path.exists("debian.iso"):
    print("Trying alternative...")
    run("wget -q 'https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid/debian-live-13.8.0-amd64-xfce.iso' -O debian.iso")

size = os.path.getsize("debian.iso") / (1024*1024)
print(f"ISO size: {size:.0f} MB")

# Extract
if not os.path.exists("rootfs/etc"):
    print("\n=== Extracting ISO ===")
    os.makedirs("iso", exist_ok=True)
    run("xorriso -osirrox on -indev debian.iso -extract / iso/ 2>&1 | tail -2")
    os.makedirs("rootfs", exist_ok=True)
    run("unsquashfs -f -d rootfs iso/live/filesystem.squashfs 2>&1 | tail -2")

# Fix apt sources in chroot
print("\n=== Fixing apt sources ===")
with open("rootfs/etc/apt/sources.list", "w") as f:
    f.write("""deb https://deb.debian.org/debian trixie main contrib non-free non-free-firmware
deb https://security.debian.org/debian-security trixie-security main contrib non-free non-free-firmware
deb https://deb.debian.org/debian trixie-updates main contrib non-free non-free-firmware
""")

# Remove broken sources
run("rm -f rootfs/etc/apt/sources.list.d/* 2>/dev/null")

# Fix DNS
run("cp /etc/resolv.conf rootfs/etc/ 2>/dev/null")

# Mount filesystems
print("\n=== Mounting filesystems ===")
for d in ["dev", "proc", "sys"]:
    os.makedirs(f"rootfs/{d}", exist_ok=True)
    run(f"mount --bind /{d} rootfs/{d} 2>/dev/null")

# Install packages
print("\n=== Installing extra packages (this takes 10-20 min) ===")
pkgs = "nmap wireshark john hashcat sqlmap nikto aircrack-ng tor htop ncdu aria2 gamemode mangohud gimp inkscape audacity obs-studio thunderbird okular flameshot clipit tesseract-ocr espeak-ng build-essential python3-pip nodejs vim tmux"
run(f'chroot rootfs /bin/bash -c "export DEBIAN_FRONTEND=noninteractive && apt-get update -qq && apt-get install -y -qq {pkgs} && apt-get clean && rm -rf /var/lib/apt/lists/*" 2>&1 | tail -5')

# Unmount
for d in ["dev", "proc", "sys"]:
    run(f"umount rootfs/{d} 2>/dev/null")

# LASTxOS branding
print("\n=== Applying LASTxOS branding ===")
with open("rootfs/etc/os-release", "w") as f:
    f.write('PRETTY_NAME="LASTxOS 1"\nNAME="LASTxOS"\nVERSION_ID="1"\nVERSION="1 (Trixie)"\nVERSION_CODENAME=trixie\nID=lastxos\nID_LIKE=debian\n')
with open("rootfs/etc/hostname", "w") as f:
    f.write("lastxos\n")
with open("rootfs/etc/issue", "w") as f:
    f.write("LASTxOS 1 \\n \\l\n")

# Repack
print("\n=== Repacking filesystem ===")
run("rm -f iso/live/filesystem.squashfs")
run("mksquashfs rootfs iso/live/filesystem.squashfs -comp xz -noappend 2>&1 | tail -2")

# Create ISO
print("\n=== Creating ISO ===")
os.makedirs("dist", exist_ok=True)
run("xorriso -as mkisofs -r -J -joliet-long -l -iso-level 3 -partition_offset 16 -append_partition 2 0xef iso/boot/grub/efi.img -appended_part_as_gpt -c boot.catalog -b boot/grub/i386-pc/eltorito.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img -eltorito-alt-boot -e --interval:appended_partition_2:all:: -no-emul-boot -o dist/LASTxOS-1-amd64.iso iso/ 2>&1 | tail -3")

if os.path.exists("dist/LASTxOS-1-amd64.iso"):
    size = os.path.getsize("dist/LASTxOS-1-amd64.iso") / (1024*1024)
    print(f"\n{'='*50}")
    print(f"BUILD SUCCESSFUL! Size: {size:.0f} MB")
    print(f"{'='*50}")
    print("Download from the Output panel.")
else:
    print("\nBuild failed. Checking...")
    run("ls -la dist/ 2>/dev/null")
    run("find . -name '*.iso' -ls 2>/dev/null")
