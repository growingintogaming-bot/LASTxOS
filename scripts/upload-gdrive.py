# Paste this into a NEW Kaggle cell and Run
import os, subprocess

print("=== Upload ISO to Google Drive (FIXED v2) ===\n")

iso_path = "dist/LASTxOS-1-amd64.iso"
if not os.path.exists(iso_path):
    for p in ["/kaggle/working/dist/LASTxOS-1-amd64.iso", "/kaggle/working/LASTxOS-1-amd64.iso"]:
        if os.path.exists(p):
            iso_path = p
            break

if not os.path.exists(iso_path):
    print(f"ISO not found at {iso_path}")
    for f in os.listdir("dist") if os.path.exists("dist") else []:
        print(f"  {f}")
else:
    size = os.path.getsize(iso_path) / (1024*1024)
    print(f"ISO found: {size:.0f} MB")

    # KILL any existing rclone processes (fixes "address already in use")
    print("\n[1/3] Cleaning up old processes...")
    subprocess.run("pkill -f rclone 2>/dev/null || true", shell=True)
    subprocess.run("sleep 2", shell=True)
    print("Old rclone processes killed")

    # Install rclone if needed
    if not subprocess.run("which rclone", shell=True, capture_output=True).stdout:
        print("Installing rclone...")
        subprocess.run("curl -fsSL https://rclone.org/install.sh | bash 2>&1 | tail -2", shell=True)

    # Remove old config
    subprocess.run("rm -f /root/.config/rclone/rclone.conf 2>/dev/null || true", shell=True)

    print("\n[2/3] Google Drive Authorization")
    print("=" * 55)
    print("1. A URL will appear below")
    print("2. Copy it and open in your PHONE browser")
    print("3. Sign in to Google → Click Allow")
    print("4. Copy the code that Google shows you")
    print("5. Paste it back here in Kaggle")
    print("=" * 55)
    print("\nStarting rclone...\n")

    # Use rclone authorize with --auth-no-open-browser
    # This shows the Google URL directly
    result = subprocess.run(
        'rclone authorize "drive" --auth-no-open-browser',
        shell=True, capture_output=True, text=True, timeout=300
    )

    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)

    print("\n[3/3] After pasting the code, run this to upload:")
    print(f"  rclone copy {iso_path} gdrive:/LASTxOS/")
    print(f"\nThen open Google Drive app on your phone.")
