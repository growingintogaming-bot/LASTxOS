# LASTxOS ISO Builder — Paste this into a Kaggle Notebook cell and Run
# Disk needed: ~20GB | Time: 30-60 minutes | Internet required

import subprocess, os, sys

def run(cmd, check=True):
    print(f"$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout: print(r.stdout[-2000:])
    if r.stderr and check: print(f"STDERR: {r.stderr[-500:]}")
    return r.returncode

# Step 1: Install build tools
print("=== Installing build tools ===")
run("apt-get update -qq")
run("apt-get install -y -qq live-build debootstrap squashfs-tools xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin mtools dosfstools rsync p7zip-full curl wget git python3")

# Step 2: Download LASTxOS project
print("=== Downloading LASTxOS project ===")
os.chdir("/kaggle/working")
run("rm -rf LASTxOS")
run("git clone https://github.com/growingintogaming-bot/LASTxOS.git")

# Step 3: Build the ISO
print("=== Building LASTxOS ISO (30-60 min) ===")
os.chdir("/kaggle/working/LASTxOS")
run("chmod +x scripts/*.sh auto/config")
result = run("sh ./scripts/build.sh", check=False)

# Step 4: Check result
if os.path.exists("dist/LASTxOS-1-amd64.iso"):
    size = os.path.getsize("dist/LASTxOS-1-amd64.iso") / (1024*1024)
    print(f"\n{'='*50}")
    print(f"BUILD SUCCESSFUL! ISO size: {size:.0f} MB")
    print(f"{'='*50}")
    print(f"\nFile: dist/LASTxOS-1-amd64.iso")
    print(f"Download it from the Kaggle Output panel.")
else:
    print("\nBuild failed. Check the output above for errors.")
    print("The ISO will be at: /kaggle/working/LASTxOS/dist/LASTxOS-1-amd64.iso")
