# Paste this into a NEW Kaggle cell and Run
import os, subprocess

print("=== Upload ISO to Google Drive (Fixed) ===\n")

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
    subprocess.run("curl -fsSL https://rclone.org/install.sh | bash 2>&1 | tail -2", shell=True)

    # Use rclone config with proper OAuth flow
    print("\n[2/3] Google Drive Setup")
    print("=" * 55)
    print("IMPORTANT: The previous URL (127.0.0.1) won't work")
    print("from your phone. Use this method instead:")
    print("=" * 55)
    print()
    print("Run this command in a NEW cell:")
    print()
    print("  rclone config create gdrive drive")
    print()
    print("It will show a URL like:")
    print("  https://accounts.google.com/o/oauth2/...")
    print()
    print("1. Open that URL in your PHONE browser")
    print("2. Sign in to Google")
    print("3. Click Allow")
    print("4. Copy the code")
    print("5. Paste it back in Kaggle")
    print()

    # Run the config command
    print("Starting Google Drive authorization...")
    print("(A URL will appear - open it in your phone browser)\n")

    # Use config create which gives a proper OAuth URL
    subprocess.run("rclone config create gdrive drive", shell=True, timeout=300)

    print("\n[3/3] After authorization, upload with:")
    print(f"  rclone copy {iso_path} gdrive:/LASTxOS/")
    print("\nThen download from Google Drive app on your phone.")
