# LASTxOS Builder v11 — Modify original ISO directly (preserves boot)
import subprocess, os, sys

def run(cmd):
    print(f"$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout: print(r.stdout[-1500:])
    if r.returncode != 0: print(f"[exit {r.returncode}]")
    return r.returncode

print("=== LASTxOS Builder v11 ===")

print("\n[1/4] Installing tools...")
run("apt-get update -qq")
run("apt-get install -y squashfs-tools xorriso wget")
for t in ["xorriso","unsquashfs","mksquashfs","wget"]:
    if subprocess.run(f"which {t}", shell=True, capture_output=True).returncode != 0:
        print(f"FATAL: {t}"); sys.exit(1)

print("\n[2/4] Downloading Debian XFCE ISO...")
os.chdir("/kaggle/working")
if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    run("wget -q 'https://cdimage.debian.org/mirror/cdimage/archive/13.0.0-live/amd64/iso-hybrid/debian-live-13.0.0-amd64-xfce.iso' -O debian.iso")
if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    run("wget -q 'https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid/debian-live-13.8.0-amd64-xfce.iso' -O debian.iso")
if not os.path.exists("debian.iso"): print("FATAL: download"); sys.exit(1)
print(f"ISO: {os.path.getsize('debian.iso')/(1024*1024):.0f} MB")

print("\n[3/4] Customizing filesystem...")
if not os.path.exists("rootfs/etc"):
    os.makedirs("rootfs", exist_ok=True)
    # Extract ONLY the squashfs
    os.makedirs("iso_extract", exist_ok=True)
    run("xorriso -osirrox on -indev debian.iso -extract /live/filesystem.squashfs iso_extract/filesystem.squashfs")
    run_progress_cmd = "unsquashfs -f -d rootfs iso_extract/filesystem.squashfs"
    print(f"$ {run_progress_cmd}")
    proc = subprocess.Popen(run_progress_cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout: print(line.rstrip())
    proc.wait()

if not os.path.exists("rootfs/etc"): print("FATAL: extract"); sys.exit(1)

# LASTxOS branding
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

# Repack squashfs
print("Repacking squashfs...")
run("rm -f /tmp/filesystem.squashfs")
print("Compressing (watch progress)...")
proc = subprocess.Popen("mksquashfs rootfs /tmp/filesystem.squashfs -comp gzip -noappend", shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
for line in proc.stdout: print(line.rstrip())
proc.wait()
if not os.path.exists("/tmp/filesystem.squashfs"): print("FATAL: squashfs"); sys.exit(1)

print("\n[4/4] Building ISO (modifying original)...")

# Copy original ISO
os.makedirs("dist", exist_ok=True)
import shutil
shutil.copy("debian.iso", "dist/LASTxOS-1-amd64.iso")

# Replace the squashfs inside the ISO using xorriso overlay
print("Injecting custom filesystem into ISO...")
run("xorriso -dev dist/LASTxOS-1-amd64.iso -rm /live/filesystem.squashfs")
run("xorriso -dev dist/LASTxOS-1-amd64.iso -boot_image any replay -map /tmp/filesystem.squashfs /live/filesystem.squashfs")

# If that doesn't work, try -update
if not os.path.exists("dist/LASTxOS-1-amd64.iso") or os.path.getsize("dist/LASTxOS-1-amd64.iso") < 100000000:
    print("Trying alternative injection...")
    run("cp debian.iso dist/LASTxOS-1-amd64.iso")
    run("xorriso -dev dist/LASTxOS-1-amd64.iso -boot_image any replay -update /tmp/filesystem.squashfs /live/filesystem.squashfs")

if os.path.exists("dist/LASTxOS-1-amd64.iso"):
    size=os.path.getsize("dist/LASTxOS-1-amd64.iso")/(1024*1024)
    print(f"\n{'='*55}")
    print(f"  LASTxOS BUILD SUCCESSFUL — {size:.0f} MB")
    print(f"{'='*55}")
    print(f"  • Debian 13 XFCE desktop")
    print(f"  • LASTxOS Agent + branding")
    print(f"  • Performance tuning (BBR)")
    print(f"  • Boot structure preserved from original")
    print(f"\n  Download from Output panel →")
else:
    print("\nFailed.")
    run("ls -la dist/")
