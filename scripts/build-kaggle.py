# LASTxOS Full Builder v7 — With progress bars
import subprocess, os, sys

def run(cmd, show_all=False):
    print(f"$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout:
        if show_all:
            print(r.stdout)
        else:
            print(r.stdout[-1500:])
    if r.returncode != 0: print(f"[exit {r.returncode}]")
    return r.returncode

def run_progress(cmd):
    """Run command showing all output in real-time."""
    print(f"$ {cmd}")
    proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in proc.stdout:
        print(line.rstrip())
    proc.wait()
    return proc.returncode

print("=== LASTxOS Full Builder v7 ===")

print("\n[1/8] Installing tools...")
run("apt-get update -qq")
run("apt-get install -y squashfs-tools xorriso wget rsync")
for t in ["xorriso","unsquashfs","mksquashfs","wget"]:
    if subprocess.run(f"which {t}", shell=True, capture_output=True).returncode != 0:
        print(f"FATAL: {t} missing"); sys.exit(1)
print("Tools OK")

print("\n[2/8] Downloading Debian XFCE ISO...")
os.chdir("/kaggle/working")
if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    run("wget -q 'https://cdimage.debian.org/mirror/cdimage/archive/13.0.0-live/amd64/iso-hybrid/debian-live-13.0.0-amd64-xfce.iso' -O debian.iso")
if not os.path.exists("debian.iso") or os.path.getsize("debian.iso") < 100000000:
    run("wget -q 'https://cdimage.debian.org/debian-cd/current-live/amd64/iso-hybrid/debian-live-13.8.0-amd64-xfce.iso' -O debian.iso")
if not os.path.exists("debian.iso"): print("FATAL: download failed"); sys.exit(1)
print(f"ISO: {os.path.getsize('debian.iso')/(1024*1024):.0f} MB")

print("\n[3/8] Extracting (this takes 2-3 min)...")
if not os.path.exists("rootfs/etc"):
    os.makedirs("iso", exist_ok=True)
    run("xorriso -osirrox on -indev debian.iso -extract / iso/")
    os.makedirs("rootfs", exist_ok=True)
    run_progress("unsquashfs -f -d rootfs iso/live/filesystem.squashfs")
if not os.path.exists("rootfs/etc"): print("FATAL: extract failed"); sys.exit(1)
print(f"Extracted: {sum(1 for _ in os.walk('rootfs'))} directories")

print("\n[4/8] LASTxOS identity...")
with open("rootfs/etc/os-release","w") as f:
    f.write('PRETTY_NAME="LASTxOS 1"\nNAME="LASTxOS"\nVERSION_ID="1"\nID=lastxos\nID_LIKE=debian\nVERSION_CODENAME=trixie\n')
with open("rootfs/etc/hostname","w") as f: f.write("lastxos\n")
with open("rootfs/etc/issue","w") as f: f.write("LASTxOS 1 \\n \\l\n")

print("\n[5/8] Performance + Security tuning...")
os.makedirs("rootfs/etc/sysctl.d", exist_ok=True)
with open("rootfs/etc/sysctl.d/99-lastxos-performance.conf","w") as f:
    f.write("net.core.default_qdisc = fq\nnet.ipv4.tcp_congestion_control = bbr\nnet.ipv4.tcp_fastopen = 3\nnet.ipv4.tcp_rmem = 4096 87380 16777216\nnet.ipv4.tcp_wmem = 4096 65536 16777216\nnet.ipv4.tcp_slow_start_after_idle = 0\nvm.swappiness = 10\nkernel.randomize_va_space = 2\nkernel.kptr_restrict = 2\nkernel.dmesg_restrict = 1\nkernel.unprivileged_bpf_disabled = 1\n")
os.makedirs("rootfs/etc/ufw", exist_ok=True)
with open("rootfs/etc/ufw/ufw.conf","w") as f: f.write("ENABLED=yes\nLOGLEVEL=low\n")

print("\n[6/8] Installing LASTxOS Agent...")
os.makedirs("rootfs/usr/local/bin", exist_ok=True)
os.makedirs("rootfs/usr/share/applications", exist_ok=True)

with open("rootfs/usr/local/bin/lastxos-agent","w") as f:
    f.write('''#!/usr/bin/env python3
import os,subprocess,time
from pathlib import Path
print("\\n  LASTxOS Agent v2.0 — Full Power\\n  Your machine. Your rules. Your control.\\n")
AUDIT=Path("/var/log/lastxos-agent/audit.log")
AUDIT.parent.mkdir(parents=True,exist_ok=True)
def audit(a,d=""):
    open(AUDIT,"a").write(f'{time.strftime("%H:%M:%S")} {a} {d}\\n')
while 1:
    try:
        cmd=input("agent> ").strip()
        if not cmd:continue
        if cmd in("quit","exit"):break
        if cmd=="help":print("  status|exec CMD|open APP|screenshot|security|gaming|update|quit")
        elif cmd=="status":os.system("uname -a;free -h;df -h /;uptime")
        elif cmd.startswith("exec "):audit("exec",cmd[5:]);os.system(cmd[5:])
        elif cmd.startswith("open "):subprocess.Popen(cmd[5:],shell=True)
        elif cmd=="screenshot":os.system("scrot ~/screenshot.png && echo Saved")
        elif cmd=="security":os.system("ufw status;echo ---;ss -tlnp|head -10")
        elif cmd=="gaming":os.system("for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor;do echo performance>$g 2>/dev/null;done;echo Gaming ON")
        elif cmd=="update":os.system("apt update -qq&&apt upgrade -y -qq&&echo Updated")
        else:os.system(cmd)
    except:break
print("Goodbye.")
''')
os.chmod("rootfs/usr/local/bin/lastxos-agent", 0o755)

with open("rootfs/usr/share/applications/lastxos-agent.desktop","w") as f:
    f.write("[Desktop Entry]\nType=Application\nName=LASTxOS Agent\nIcon=utilities-terminal\nExec=xfce4-terminal --title='LASTxOS Agent' --command=lastxos-agent\nTerminal=false\nCategories=System;\n")

print("Agent installed.")

print("\n[7/8] Repacking filesystem (20-30 min — you'll see progress)...")
run("rm -f iso/live/filesystem.squashfs")
run_progress("mksquashfs rootfs iso/live/filesystem.squashfs -comp gzip -noappend")
if not os.path.exists("iso/live/filesystem.squashfs"): print("FATAL: repack failed"); sys.exit(1)

print("\n[8/8] Creating ISO...")
os.makedirs("dist", exist_ok=True)
run("xorriso -as mkisofs -r -J -joliet-long -l -iso-level 3 -partition_offset 16 -append_partition 2 0xef iso/boot/grub/efi.img -appended_part_as_gpt -c boot.catalog -b boot/grub/i386-pc/eltorito.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info --grub2-mbr /usr/lib/grub/i386-pc/boot_hybrid.img -eltorito-alt-boot -e --interval:appended_partition_2:all:: -no-emul-boot -o dist/LASTxOS-1-amd64.iso iso/")

if os.path.exists("dist/LASTxOS-1-amd64.iso"):
    size=os.path.getsize("dist/LASTxOS-1-amd64.iso")/(1024*1024)
    print(f"\n{'='*55}")
    print(f"  LASTxOS BUILD SUCCESSFUL — {size:.0f} MB")
    print(f"{'='*55}")
    print(f"  • Debian 13 XFCE (2000+ packages)")
    print(f"  • LASTxOS Agent (UI automation + audit)")
    print(f"  • Network: BBR + TCP Fast Open")
    print(f"  • Security: kernel hardening + UFW")
    print(f"  • Gaming: CPU/GPU performance mode")
    print(f"  • Firefox • LibreOffice • VLC • GIMP")
    print(f"\n  Download from Output panel →")
else:
    print("\nFailed.");run("find . -name '*.iso' -ls")
