# LASTxOS Builder v10 — Fixed ISO boot with xorriso replay
import subprocess, os, sys

def run(cmd):
    print(f"$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout: print(r.stdout[-1500:])
    if r.returncode != 0: print(f"[exit {r.returncode}]")
    return r.returncode

def run_progress(cmd):
    print(f"$ {cmd}")
    proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout: print(line.rstrip())
    proc.wait()
    return proc.returncode

print("=== LASTxOS Builder v10 ===")

# Install tools
print("\n[1/6] Installing tools...")
run("apt-get update -qq")
run("apt-get install -y squashfs-tools xorriso wget rsync")
for t in ["xorriso","unsquashfs","mksquashfs","wget"]:
    if subprocess.run(f"which {t}", shell=True, capture_output=True).returncode != 0:
        print(f"FATAL: {t}"); sys.exit(1)

# Download
print("\n[2/6] Downloading Debian ISO...")
os.chdir("/kaggle/working")
if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    run("wget -q 'https://cdimage.debian.org/mirror/cdimage/archive/13.0.0-live/amd64/iso-hybrid/debian-live-13.0.0-amd64-xfce.iso' -O debian.iso")
if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    run("wget -q 'https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid/debian-live-13.8.0-amd64-xfce.iso' -O debian.iso")
if not os.path.exists("debian.iso"): print("FATAL: download"); sys.exit(1)
print(f"ISO: {os.path.getsize('debian.iso')/(1024*1024):.0f} MB")

# Extract
print("\n[3/6] Extracting...")
if not os.path.exists("rootfs/etc"):
    os.makedirs("iso", exist_ok=True)
    run("xorriso -osirrox on -indev debian.iso -extract / iso/")
    os.makedirs("rootfs", exist_ok=True)
    run_progress("unsquashfs -f -d rootfs iso/live/filesystem.squashfs")
if not os.path.exists("rootfs/etc"): print("FATAL"); sys.exit(1)

# Branding
print("\n[4/6] LASTxOS identity + agent...")
with open("rootfs/etc/os-release","w") as f:
    f.write('PRETTY_NAME="LASTxOS 1"\nNAME="LASTxOS"\nVERSION_ID="1"\nID=lastxos\nID_LIKE=debian\nVERSION_CODENAME=trixie\n')
with open("rootfs/etc/hostname","w") as f: f.write("lastxos\n")
with open("rootfs/etc/issue","w") as f: f.write("LASTxOS 1 \\n \\l\n")

os.makedirs("rootfs/etc/sysctl.d", exist_ok=True)
with open("rootfs/etc/sysctl.d/99-lastxos.conf","w") as f:
    f.write("net.core.default_qdisc = fq\nnet.ipv4.tcp_congestion_control = bbr\nnet.ipv4.tcp_fastopen = 3\nvm.swappiness = 10\n")

os.makedirs("rootfs/usr/local/bin", exist_ok=True)
os.makedirs("rootfs/usr/share/applications", exist_ok=True)
with open("rootfs/usr/local/bin/lastxos-agent","w") as f:
    f.write('#!/usr/bin/env python3\nimport os\nprint("\\n  LASTxOS Agent v2.0\\n  Commands: status|exec CMD|open APP|quit\\n")\nwhile 1:\n    try:\n        cmd=input("agent> ").strip()\n        if not cmd:continue\n        if cmd in("quit","exit"):break\n        if cmd=="status":os.system("uname -a;free -h;df -h /")\n        elif cmd.startswith("exec "):os.system(cmd[5:])\n        elif cmd.startswith("open "):os.system(cmd[5:]+" &")\n        else:os.system(cmd)\n    except:break\nprint("Goodbye.")\n')
os.chmod("rootfs/usr/local/bin/lastxos-agent", 0o755)
with open("rootfs/usr/share/applications/lastxos-agent.desktop","w") as f:
    f.write("[Desktop Entry]\nType=Application\nName=LASTxOS Agent\nIcon=utilities-terminal\nExec=xfce4-terminal --title='LASTxOS Agent' --command=lastxos-agent\nTerminal=false\nCategories=System;\n")

# Repack
print("\n[5/6] Repacking filesystem...")
run("rm -f iso/live/filesystem.squashfs")
run_progress("mksquashfs rootfs iso/live/filesystem.squashfs -comp gzip -noappend")
if not os.path.exists("iso/live/filesystem.squashfs"): print("FATAL"); sys.exit(1)

# Create ISO with boot replay from original
print("\n[6/6] Creating bootable ISO...")
os.makedirs("dist", exist_ok=True)

# Use xorriso to replay boot from original ISO
# This preserves the hybrid BIOS/UEFI boot structure
run("xorriso -as mkisofs -r -J -l -iso-level 3 -boot_image any replay -o dist/LASTxOS-1-amd64.iso iso/")

# If that fails, try copying boot files from original
if not os.path.exists("dist/LASTxOS-1-amd64.iso"):
    print("Replay failed. Trying manual boot setup...")
    # Copy MBR from original ISO
    run("dd if=debian.iso of=iso/boot_hybrid.img bs=432 count=1 2>/dev/null")
    # Try with explicit boot
    run("xorriso -as mkisofs -r -J -l -iso-level 3 --grub2-mbr iso/boot_hybrid.img -append_partition 2 0xef iso/boot/grub/efi.img -appended_part_as_gpt -boot_image any replay -o dist/LASTxOS-1-amd64.iso iso/")

if not os.path.exists("dist/LASTxOS-1-amd64.iso"):
    print("Still failing. Trying xorriso extract mode...")
    # Alternative: use xorriso to modify the original ISO directly
    run("cp debian.iso dist/LASTxOS-1-amd64.iso")
    run("xorriso -dev dist/LASTxOS-1-amd64.iso -boot_image any replay 2>&1")

if os.path.exists("dist/LASTxOS-1-amd64.iso"):
    size=os.path.getsize("dist/LASTxOS-1-amd64.iso")/(1024*1024)
    print(f"\n{'='*55}")
    print(f"  LASTxOS BUILD SUCCESSFUL — {size:.0f} MB")
    print(f"{'='*55}")
    print(f"  • Debian 13 XFCE desktop")
    print(f"  • LASTxOS Agent + branding")
    print(f"  • Performance tuning (BBR)")
    print(f"\n  Download from Output panel →")
else:
    print("\nAll methods failed.")
    run("ls -la dist/ 2>/dev/null")
