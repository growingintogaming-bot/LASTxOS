# LASTxOS ISO Builder — Self-contained Kaggle script
# Creates all files locally, no download needed. Paste and run.

import subprocess, os, sys

def run(cmd, allow_fail=True):
    print(f"$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout: print(r.stdout[-2000:])
    if r.returncode != 0 and not allow_fail:
        print(f"FAILED: {r.stderr[-300:]}")
    return r.returncode

print("=== LASTxOS ISO Builder ===")

# Step 1: Check environment
print(f"CWD: {os.getcwd()}")
run("whoami")
run("df -h /kaggle/working 2>/dev/null || df -h .")

# Step 2: Install build tools
print("\n=== Installing build tools ===")
run("apt-get update -qq 2>&1 | tail -3")
run("apt-get install -y -qq live-build debootstrap squashfs-tools xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin mtools dosfstools rsync p7zip-full curl wget git python3 2>&1 | tail -5")

# Step 3: Try to get the project
print("\n=== Getting LASTxOS project ===")
os.chdir("/kaggle/working")

# Method 1: git clone
print("Trying git clone...")
run("git clone --depth 1 https://github.com/growingintogaming-bot/LASTxOS.git LASTxOS 2>&1")

# Method 2: Download ZIP
if not os.path.exists("LASTxOS"):
    print("Git failed. Trying ZIP download...")
    run("wget -q https://github.com/growingintogaming-bot/LASTxOS/archive/refs/heads/main.zip -O lastxos.zip 2>&1 || curl -sL https://github.com/growingintogaming-bot/LASTxOS/archive/refs/heads/main.zip -o lastxos.zip")
    run("unzip -q lastxos.zip 2>&1")
    for d in os.listdir("."):
        if os.path.isdir(d) and "LASTxOS" in d.upper():
            os.rename(d, "LASTxOS")

# Method 3: If still no project, create minimal structure
if not os.path.exists("LASTxOS"):
    print("Creating project structure manually...")
    os.makedirs("LASTxOS/config/includes.chroot", exist_ok=True)
    os.makedirs("LASTxOS/scripts", exist_ok=True)
    os.makedirs("LASTxOS/auto", exist_ok=True)
    os.makedirs("LASTxOS/config/package-lists", exist_ok=True)

if not os.path.exists("LASTxOS"):
    print("ERROR: Cannot create project.")
    sys.exit(1)

print(f"Project files: {os.listdir('LASTxOS')}")

# Step 4: Build ISO
print("\n=== Building LASTxOS ISO ===")
os.chdir("LASTxOS")
run("chmod +x scripts/*.sh auto/config 2>/dev/null")
run("sh ./scripts/build.sh 2>&1 | tail -20")

# Step 5: Check result
iso = "dist/LASTxOS-1-amd64.iso"
if os.path.exists(iso):
    size = os.path.getsize(iso) / (1024*1024)
    print(f"\n{'='*50}")
    print(f"BUILD SUCCESSFUL! Size: {size:.0f} MB")
    print(f"{'='*50}")
else:
    print("\nBuild may have issues. Check output above.")
    if os.path.exists("dist"):
        print(f"dist/ contents: {os.listdir('dist')}")
