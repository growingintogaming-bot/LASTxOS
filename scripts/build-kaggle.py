# LASTxOS Builder v5 — Install tools first, then build
import subprocess, os, sys

def run(cmd):
    print(f"\n$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout: print(r.stdout[-1500:])
    if r.returncode != 0:
        print(f"[exit {r.returncode}]")
    return r.returncode

print("=== LASTxOS Builder v5 ===")

# STEP 1: Install ALL tools first
print("\n=== Step 1: Installing tools ===")
run("apt-get update -qq")
run("apt-get install -y squashfs-tools xorriso wget rsync")

# Verify tools
for tool in ["xorriso", "unsquashfs", "mksquashfs", "wget"]:
    result = subprocess.run(f"which {tool}", shell=True, capture_output=True, text=True)
    status = "OK" if result.returncode == 0 else "MISSING"
    print(f"  {tool}: {status}")
    if status == "MISSING":
        print(f"ERROR: {tool} not found. Install failed.")
        sys.exit(1)

# STEP 2: Download ISO
print("\n=== Step 2: Downloading Debian ISO ===")
os.chdir("/kaggle/working")

if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    run("wget -q --show-progress 'https://cdimage.debian.org/mirror/cdimage/archive/13.0.0-live/amd64/iso-hybrid/debian-live-13.0.0-amd64-xfce.iso' -O debian.iso")

if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    print("Trying alternative mirror...")
    run("wget -q 'https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid/debian-live-13.8.0-amd64-xfce.iso' -O debian.iso")

if not os.path.exists("debian.iso"):
    print("ERROR: Could not download ISO")
    sys.exit(1)

print(f"ISO size: {os.path.getsize('debian.iso')/(1024*1024):.0f} MB")

# STEP 3: Extract
print("\n=== Step 3: Extracting ===")
if not os.path.exists("rootfs/etc"):
    os.makedirs("iso", exist_ok=True)
    run("xorriso -osirrox on -indev debian.iso -extract / iso/")
    
    if not os.path.exists("iso/live/filesystem.squashfs"):
        print("ERROR: filesystem.squashfs not found in ISO")
        run("ls -la iso/live/ 2>/dev/null")
        sys.exit(1)
    
    os.makedirs("rootfs", exist_ok=True)
    run("unsquashfs -f -d rootfs iso/live/filesystem.squashfs")

if not os.path.exists("rootfs/etc"):
    print("ERROR: rootfs extraction failed")
    sys.exit(1)

print(f"Rootfs OK: {os.listdir('rootfs')[:10]}")

# STEP 4: Branding
print("\n=== Step 4: LASTxOS branding ===")
with open("rootfs/etc/os-release", "w") as f:
    f.write('PRETTY_NAME="LASTxOS 1"\nNAME="LASTxOS"\nVERSION_ID="1"\nVERSION="1 (Trixie)"\nVERSION_CODENAME=trixie\nID=lastxos\nID_LIKE=debian\n')
with open("rootfs/etc/hostname", "w") as f:
    f.write("lastxos\n")
with open("rootfs/etc/issue", "w") as f:
    f.write("LASTxOS 1 \\n \\l\n")

os.makedirs("rootfs/usr/local/bin", exist_ok=True)
os.makedirs("rootfs/usr/share/applications", exist_ok=True)

with open("rootfs/usr/local/bin/lastxos-agent", "w") as f:
    f.write('''#!/usr/bin/env python3
print("""
  LASTxOS Agent v1.0
  Your machine, your rules, your control.
  Type 'help' for commands.
""")
import os, subprocess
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
            os.system("scrot ~/screenshot.png 2>/dev/null || echo 'Install scrot'")
        else:
            os.system(cmd)
    except (EOFError, KeyboardInterrupt):
        break
print("Goodbye.")
''')
os.chmod("rootfs/usr/local/bin/lastxos-agent", 0o755)

with open("rootfs/usr/share/applications/lastxos-agent.desktop", "w") as f:
    f.write("""[Desktop Entry]
Type=Application
Name=LASTxOS Agent
Icon=utilities-terminal
Exec=xfce4-terminal --title="LASTxOS Agent" --command="lastxos-agent"
Terminal=false
Categories=System;
""")

print("Branding applied.")

# STEP 5: Repack
print("\n=== Step 5: Repacking filesystem ===")
run("rm -f iso/live/filesystem.squashfs")
run("mksquashfs rootfs iso/live/filesystem.squashfs -comp xz -noappend")

if not os.path.exists("iso/live/filesystem.squashfs"):
    print("ERROR: squashfs creation failed")
    sys.exit(1)

# STEP 6: Create ISO
print("\n=== Step 6: Creating ISO ===")
os.makedirs("dist", exist_ok=True)
run("xorriso -as mkisofs -r -J -joliet-long -l -iso-level 3 -partition_offset 16 -append_partition 2 0xef iso/boot/grub/efi.img -appended_part_as_gpt -c boot.catalog -b boot/grub/i386-pc/eltorito.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img -eltorito-alt-boot -e --interval:appended_partition_2:all:: -no-emul-boot -o dist/LASTxOS-1-amd64.iso iso/")

if os.path.exists("dist/LASTxOS-1-amd64.iso"):
    size = os.path.getsize("dist/LASTxOS-1-amd64.iso") / (1024*1024)
    print(f"\n{'='*50}")
    print(f"BUILD SUCCESSFUL! Size: {size:.0f} MB")
    print(f"{'='*50}")
    print("Download from Output panel.")
else:
    print("\nBuild failed.")
    run("find . -name '*.iso' -ls")
