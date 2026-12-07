# Paste this into a NEW Kaggle cell and Run
import os

print("=== Checking Files ===\n")

# Check all possible locations
locations = [
    "/kaggle/working",
    "/kaggle/working/dist",
    "/kaggle/working/split_iso",
    "/kaggle/output",
    "/kaggle/output/dist",
    "/kaggle/output/split_iso",
]

for loc in locations:
    if os.path.exists(loc):
        files = os.listdir(loc)
        print(f"{loc}/")
        for f in files[:10]:
            full = os.path.join(loc, f)
            if os.path.isfile(full):
                size = os.path.getsize(full) / (1024*1024)
                print(f"  {f} ({size:.0f} MB)")
            else:
                print(f"  {f}/")
    else:
        print(f"{loc}/ (does not exist)")
    print()

# Check if files are in the right place for Kaggle output
print("=== Kaggle Output Check ===")
print("Files in /kaggle/working are visible in the Output panel.")
print("Files must be in /kaggle/working to be downloadable.")
print()

# Create output directory if needed
os.makedirs("/kaggle/output", exist_ok=True)

# Copy files to output
import shutil
if os.path.exists("split_iso"):
    print("Copying split_iso to /kaggle/output/...")
    if os.path.exists("/kaggle/output/split_iso"):
        shutil.rmtree("/kaggle/output/split_iso")
    shutil.copytree("split_iso", "/kaggle/output/split_iso")
    print("Copied! Check Output panel now.")
elif os.path.exists("dist/LASTxOS-1-amd64.iso"):
    print("Copying ISO to /kaggle/output/...")
    shutil.copy("dist/LASTxOS-1-amd64.iso", "/kaggle/output/LASTxOS-1-amd64.iso")
    print("Copied! Check Output panel now.")
else:
    print("No files found to copy.")
