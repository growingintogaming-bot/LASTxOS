# LASTxOS Builder v4 — No mounts, no chroot, just customize and repackage
import subprocess, os

def run(cmd):
    print(f"$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout: print(r.stdout[-1500:])
    return r.returncode

print("=== LASTxOS Builder v4 (no-mount) ===")
os.chdir("/kaggle/working")

# Download Debian ISO if needed
if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    print("\n=== Downloading Debian ISO ===")
    run("wget -q 'https://cdimage.debian.org/mirror/cdimage/archive/13.0.0-live/amd64/iso-hybrid/debian-live-13.0.0-amd64-xfce.iso' -O debian.iso")
    if not os.path.exists("debian.iso"):
        run("wget -q 'https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid/debian-live-13.8.0-amd64-xfce.iso' -O debian.iso")

print(f"ISO: {os.path.getsize('debian.iso')/(1024*1024):.0f} MB")

# Extract
if not os.path.exists("rootfs/etc"):
    print("\n=== Extracting ===")
    os.makedirs("iso", exist_ok=True)
    run("xorriso -osirrox on -indev debian.iso -extract / iso/ 2>&1 | tail -1")
    os.makedirs("rootfs", exist_ok=True)
    run("unsquashfs -f -d rootfs iso/live/filesystem.squashfs 2>&1 | tail -1")

# LASTxOS branding (no chroot needed)
print("\n=== Applying LASTxOS branding ===")

with open("rootfs/etc/os-release", "w") as f:
    f.write('PRETTY_NAME="LASTxOS 1"\nNAME="LASTxOS"\nVERSION_ID="1"\nVERSION="1 (Trixie)"\nVERSION_CODENAME=trixie\nID=lastxos\nID_LIKE=debian\nANSI_COLOR="0;38;2;41;211;176"\nLOGO=lastxos-logo\n')

with open("rootfs/etc/hostname", "w") as f:
    f.write("lastxos\n")

with open("rootfs/etc/issue", "w") as f:
    f.write("LASTxOS 1 \\n \\l\n")

# Create LASTxOS agent directory
os.makedirs("rootfs/usr/local/bin", exist_ok=True)
os.makedirs("rootfs/usr/local/share/lastxos", exist_ok=True)

# Write agent script
agent = '''#!/usr/bin/env python3
"""LASTxOS Agent - Your local AI assistant"""
import os, sys, subprocess, json, hashlib
from pathlib import Path

print("""
  LASTxOS Agent v1.0
  Your machine, your rules, your control.

  Commands:
    help       Show commands
    status     System status
    exec CMD   Run a command
    open APP   Launch an app
    screenshot Capture screen
    quit       Exit
""")

while True:
    try:
        cmd = input("agent> ").strip()
        if not cmd: continue
        if cmd == "quit": break
        elif cmd == "help":
            print("  status | exec CMD | open APP | screenshot | quit")
        elif cmd == "status":
            os.system("uname -a; free -h; df -h /")
        elif cmd.startswith("exec "):
            os.system(cmd[5:])
        elif cmd.startswith("open "):
            subprocess.Popen([cmd[5:]], shell=True)
        elif cmd == "screenshot":
            os.system("scrot ~/Pictures/lastxos-screenshot.png 2>/dev/null || echo 'Install scrot'")
        else:
            os.system(cmd)
    except (EOFError, KeyboardInterrupt):
        break
print("Goodbye.")
'''

with open("rootfs/usr/local/bin/lastxos-agent", "w") as f:
    f.write(agent)
os.chmod("rootfs/usr/local/bin/lastxos-agent", 0o755)

# Write desktop launcher
os.makedirs("rootfs/usr/share/applications", exist_ok=True)
with open("rootfs/usr/share/applications/lastxos-agent.desktop", "w") as f:
    f.write("""[Desktop Entry]
Type=Application
Name=LASTxOS Agent
Comment=Your local AI assistant
Icon=utilities-terminal
Exec=xfce4-terminal --title="LASTxOS Agent" --command="lastxos-agent"
Terminal=false
Categories=System;
""")

# Repack squashfs
print("\n=== Repacking filesystem ===")
run("rm -f iso/live/filesystem.squashfs")
run("mksquashfs rootfs iso/live/filesystem.squashfs -comp xz -noappend 2>&1 | tail -1")

# Create ISO
print("\n=== Creating ISO ===")
os.makedirs("dist", exist_ok=True)
run("xorriso -as mkisofs -r -J -joliet-long -l -iso-level 3 -partition_offset 16 -append_partition 2 0xef iso/boot/grub/efi.img -appended_part_as_gpt -c boot.catalog -b boot/grub/i386-pc/eltorito.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img -eltorito-alt-boot -e --interval:appended_partition_2:all:: -no-emul-boot -o dist/LASTxOS-1-amd64.iso iso/ 2>&1 | tail -2")

if os.path.exists("dist/LASTxOS-1-amd64.iso"):
    size = os.path.getsize("dist/LASTxOS-1-amd64.iso") / (1024*1024)
    print(f"\n{'='*50}")
    print(f"BUILD SUCCESSFUL! Size: {size:.0f} MB")
    print(f"{'='*50}")
    print("Download from Output panel.")
else:
    print("\nBuild failed.")
    run("find . -name '*.iso' -ls 2>/dev/null")
