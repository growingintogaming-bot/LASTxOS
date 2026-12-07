# Paste this into a NEW Kaggle cell and Run
import os, subprocess, json

print("=== Upload ISO to pixeldrain (large file friendly) ===\n")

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

    # Try pixeldrain (accepts up to 20GB)
    print("\n[1/2] Uploading to pixeldrain.com...")
    print("This may take 10-20 minutes for 6.9 GB...\n")

    result = subprocess.run(
        f'curl -T "{iso_path}" "https://pixeldrain.com/api/file/"',
        shell=True, capture_output=True, text=True, timeout=3600
    )

    if result.stdout:
        try:
            data = json.loads(result.stdout)
            if data.get("success"):
                file_id = data["id"]
                url = f"https://pixeldrain.com/u/{file_id}"
                print(f"\n{'='*55}")
                print(f"  UPLOAD SUCCESSFUL!")
                print(f"{'='*55}")
                print(f"\n  DOWNLOAD URL:")
                print(f"  {url}")
                print(f"\n  Open this URL in your phone browser to download.")
                print(f"{'='*55}")
            else:
                print(f"Upload failed: {result.stdout[:200]}")
        except json.JSONDecodeError:
            print(f"Response: {result.stdout[:200]}")
    else:
        print(f"Upload failed: {result.stderr[:200]}")

    # If pixeldrain fails, try gofile
    if not result.stdout or "success" not in str(result.stdout):
        print("\nTrying gofile.io...")
        result2 = subprocess.run(
            f'curl -F "file=@{iso_path}" "https://store1.gofile.io/uploadFile"',
            shell=True, capture_output=True, text=True, timeout=3600
        )
        if result2.stdout:
            try:
                data2 = json.loads(result2.stdout)
                if data2.get("status") == "ok":
                    url2 = data2["data"]["downloadPage"]
                    print(f"\n  DOWNLOAD URL: {url2}")
            except:
                print(f"Response: {result2.stdout[:200]}")
