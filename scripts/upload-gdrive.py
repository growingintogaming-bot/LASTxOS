# Paste this into a NEW Kaggle cell and Run
import os, subprocess

print("=== Upload ISO to Google Drive ===\n")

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

    # Install rclone
    print("\n[1/3] Installing rclone...")
    subprocess.run("curl -fsSL https://rclone.org/install.sh | bash 2>&1 | tail -3", shell=True)

    # Authorize Google Drive
    print("\n[2/3] Google Drive Authorization")
    print("=" * 55)
    print("STEP 1: A URL will appear below in a few seconds.")
    print("STEP 2: Open it in your PHONE browser.")
    print("STEP 3: Sign in to your Google account.")
    print("STEP 4: Click 'Allow'.")
    print("STEP 5: Copy the code that appears.")
    print("STEP 6: Paste it here in Kaggle.")
    print("=" * 55)
    print("\nWaiting for authorization...\n")

    result = subprocess.run("rclone authorize 'drive'", shell=True, capture_output=True, text=True, timeout=300)

    if result.stdout:
        print(result.stdout[-2000:])
    if result.stderr:
        print(result.stderr[-500:])

    print("\n[3/3] After authorization, run this to upload:")
    print(f"  rclone copy {iso_path} gdrive:/LASTxOS/")
    print(f"\nThen download from Google Drive app on your phone.")
