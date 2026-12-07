# Paste this into a NEW Kaggle cell and Run
import os, subprocess, json

print("=== Upload ISO to gofile.io ===\n")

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

    # Get upload server
    print("Getting upload server...")
    result = subprocess.run(
        'curl -s "https://api.gofile.io/servers"',
        shell=True, capture_output=True, text=True, timeout=30
    )

    if result.stdout:
        try:
            data = json.loads(result.stdout)
            server = data["data"]["servers"][0]["name"]
            print(f"Upload server: {server}")

            # Upload file
            print(f"\nUploading {size:.0f} MB to {server}...")
            print("This may take 10-20 minutes...\n")

            result2 = subprocess.run(
                f'curl -F "file=@{iso_path}" "https://{server}.gofile.io/uploadFile"',
                shell=True, capture_output=True, text=True, timeout=3600
            )

            if result2.stdout:
                data2 = json.loads(result2.stdout)
                if data2.get("status") == "ok":
                    download_page = data2["data"]["downloadPage"]
                    file_id = data2["data"]["file"]["id"]
                    print(f"\n{'='*55}")
                    print(f"  UPLOAD SUCCESSFUL!")
                    print(f"{'='*55}")
                    print(f"\n  DOWNLOAD PAGE:")
                    print(f"  {download_page}")
                    print(f"\n  Open this URL in your phone browser.")
                    print(f"  Click the download button.")
                    print(f"{'='*55}")
                else:
                    print(f"Upload failed: {result2.stdout[:200]}")
            else:
                print(f"Upload error: {result2.stderr[:200]}")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print(f"Server lookup failed: {result.stderr[:200]}")
