# Paste this into a NEW Kaggle cell and Run
import os, subprocess

print("=== Split ISO and Upload Parts ===")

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
    
    # Split into 500MB parts
    os.makedirs("split_iso", exist_ok=True)
    print("\nSplitting into 500MB parts...")
    subprocess.run(f"split -b 500M {iso_path} split_iso/lastxos-part-", shell=True)
    
    parts = sorted(os.listdir("split_iso"))
    total = sum(os.path.getsize(os.path.join("split_iso", p)) for p in parts) / (1024*1024)
    
    print(f"\n{len(parts)} parts created ({total:.0f} MB total):")
    for p in parts:
        psize = os.path.getsize(os.path.join("split_iso", p)) / (1024*1024)
        print(f"  {p} ({psize:.0f} MB)")
    
    # Upload each part
    print("\n=== Uploading parts to 0x0.st ===")
    urls = []
    for p in parts:
        filepath = f"split_iso/{p}"
        print(f"\nUploading {p}...")
        result = subprocess.run(f"curl -F file=@{filepath} https://0x0.st 2>/dev/null", shell=True, capture_output=True, text=True, timeout=300)
        if result.stdout and "http" in result.stdout:
            url = result.stdout.strip()
            urls.append((p, url))
            print(f"  OK: {url}")
        else:
            print(f"  Failed: {result.stdout[:100] if result.stdout else result.stderr[:100]}")
    
    if urls:
        print(f"\n{'='*55}")
        print(f"  ALL PARTS UPLOADED")
        print(f"{'='*55}")
        print(f"\nDownload URLs:")
        for name, url in urls:
            print(f"  {name}: {url}")
        print(f"\nAfter downloading all parts, combine with:")
        print(f"  Linux/Mac: cat lastxos-part-* > LASTxOS.iso")
        print(f"  Windows:   copy /b lastxos-part-* LASTxOS.iso")
    else:
        print("\nAll uploads failed.")
        print("\nAlternative: Download directly from Kaggle Output panel")
        print("Navigate to: split_iso/")
        print("Download each part individually")
