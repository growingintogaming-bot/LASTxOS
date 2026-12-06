# Paste this into a NEW Kaggle cell and Run
import os, subprocess

print("=== Upload ISO to Cloud (multiple services) ===")

iso_path = "dist/LASTxOS-1-amd64.iso"
if not os.path.exists(iso_path):
    for p in ["/kaggle/working/dist/LASTxOS-1-amd64.iso", "/kaggle/working/LASTxOS-1-amd64.iso"]:
        if os.path.exists(p):
            iso_path = p
            break

if not os.path.exists(iso_path):
    print(f"ISO not found at {iso_path}")
    print("Available files:")
    for f in os.listdir("dist") if os.path.exists("dist") else []:
        print(f"  {f}")
else:
    size = os.path.getsize(iso_path) / (1024*1024)
    print(f"ISO found: {size:.0f} MB")

    # Try multiple upload services
    services = [
        ("pixeldrain.com", f"curl -T {iso_path} https://pixeldrain.com/api/file/LASTxOS-1-amd64.iso 2>/dev/null"),
        ("0x0.st", f"curl -F file=@{iso_path} https://0x0.st 2>/dev/null"),
        ("file.io", f"curl -F file=@{iso_path} https://file.io 2>/dev/null"),
        ("catbox.moe", f"curl -F reqtype=fileupload -F fileToUpload=@{iso_path} https://catbox.moe/user/api.php 2>/dev/null"),
    ]

    for name, cmd in services:
        print(f"\nTrying {name}...")
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=1200)
            if result.stdout and len(result.stdout.strip()) > 5:
                url = result.stdout.strip()
                if "http" in url:
                    print(f"\n{'='*55}")
                    print(f"  SUCCESS! Uploaded to {name}")
                    print(f"  DOWNLOAD URL:")
                    print(f"  {url}")
                    print(f"{'='*55}")
                    break
                else:
                    print(f"  Response: {url[:100]}")
            else:
                print(f"  Failed: {result.stderr[:100] if result.stderr else 'no output'}")
        except Exception as e:
            print(f"  Error: {e}")
    else:
        print("\nAll services failed. Trying Google Drive...")
        print("Install rclone: pip install rclone")
        print("Or use: gdown --fuzzy <google-drive-link>")
