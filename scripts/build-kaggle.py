# LASTxOS ISO Builder — Kaggle Notebook
# Paste this ENTIRE block into one cell and click Run.

import subprocess, os, sys

def run(cmd, allow_fail=False):
    print(f"\n$ {cmd}")
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.stdout:
        print(r.stdout[-3000:])
    if r.returncode != 0 and not allow_fail:
        print(f"FAILED (exit {r.returncode})")
        if r.stderr:
            print(f"Error: {r.stderr[-500:]}")
    return r.returncode

# Check working directory
print(f"Working directory: {os.getcwd()}")
print(f"Files here: {os.listdir('.')}")

# Step 1: Install git if missing
print("\n=== Step 1: Install tools ===")
run("apt-get update -qq", allow_fail=True)
run("apt-get install -y -qq git curl wget python3", allow_fail=True)

# Verify git
run("git --version")

# Step 2: Clone the project
print("\n=== Step 2: Download LASTxOS project ===")
os.chdir("/kaggle/working")
print(f"Now in: {os.getcwd()}")
print(f"Files: {os.listdir('.')}")

# Try multiple clone methods
result = run("git clone https://github.com/growingintogaming-bot/LASTxOS.git LASTxOS 2>&1", allow_fail=True)

if not os.path.exists("LASTxOS"):
    print("Git clone failed. Trying direct download...")
    run("curl -L -o lastxos.zip https://github.com/growingintogaming-bot/LASTxOS/archive/refs/heads/main.zip", allow_fail=True)
    run("unzip -q lastxos.zip", allow_fail=True)
    # Rename folder
    for d in os.listdir("."):
        if "LASTxOS" in d and os.path.isdir(d):
            os.rename(d, "LASTxOS")

if not os.path.exists("LASTxOS"):
    print("ERROR: Could not download LASTxOS project.")
    print("Files in working dir:", os.listdir("."))
    sys.exit(1)

print(f"SUCCESS: LASTxOS directory created")
print(f"Contents: {os.listdir('LASTxOS')}")

# Step 3: Build the ISO
print("\n=== Step 3: Building LASTxOS ISO (30-60 min) ===")
os.chdir("LASTxOS")
run("chmod +x scripts/*.sh auto/config 2>/dev/null", allow_fail=True)

# First install build tools
run("apt-get install -y -qq live-build debootstrap squashfs-tools xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin mtools dosfstools rsync p7zip-full", allow_fail=True)

# Build
run("sh ./scripts/build.sh", allow_fail=True)

# Check result
iso_path = "dist/LASTxOS-1-amd64.iso"
if os.path.exists(iso_path):
    size = os.path.getsize(iso_path) / (1024*1024)
    print(f"\n{'='*50}")
    print(f"BUILD SUCCESSFUL!")
    print(f"ISO: {iso_path}")
    print(f"Size: {size:.0f} MB")
    print(f"{'='*50}")
    print(f"\nDownload from the Output panel on the right.")
else:
    print(f"\nISO not found at {iso_path}")
    print(f"Files in dist/: {os.listdir('dist') if os.path.exists('dist') else 'no dist folder'}")
    print(f"Files in current dir: {os.listdir('.')}")
