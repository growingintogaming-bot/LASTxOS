# Paste this into a NEW Kaggle cell and Run
import os, subprocess, json

print("=== Upload ISO to TeraBox ===\n")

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

    # TeraBox upload via curl
    print("\n[1/2] Uploading to TeraBox...")
    print("This may take 5-10 minutes for 6.9 GB...\n")

    # TeraBox direct upload API
    result = subprocess.run(
        f'curl -X POST "https://terabox.com/api/upload" '
        f'-F "file=@{iso_path}" '
        f'-H "User-Agent: Mozilla/5.0"',
        shell=True, capture_output=True, text=True, timeout=1800
    )

    if result.stdout:
        print(f"Response: {result.stdout[:500]}")
    if result.stderr:
        print(f"Error: {result.stderr[:200]}")

    # If direct upload fails, try splitting
    if not result.stdout or "error" in str(result.stdout).lower():
        print("\nDirect upload failed. Trying split method...")
        os.makedirs("terabox_parts", exist_ok=True)
        subprocess.run(f"split -b 2000M {iso_path} terabox_parts/lastxos-part-", shell=True)
        
        parts = sorted(os.listdir("terabox_parts"))
        print(f"\n{len(parts)} parts created:")
        for p in parts:
            psize = os.path.getsize(os.path.join("terabox_parts", p)) / (1024*1024)
            print(f"  {p} ({psize:.0f} MB)")
        
        print("\nDownload each part from Kaggle Output panel.")
        print("Then combine: cat lastxos-part-* > LASTxOS.iso")
