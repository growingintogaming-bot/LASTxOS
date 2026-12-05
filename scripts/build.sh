#!/bin/sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
    printf '%s\n' "The live-image build must run as root. Use 'sudo make iso' or 'make iso-container'." >&2
    exit 1
fi

if ! command -v lb >/dev/null 2>&1; then
    printf '%s\n' "live-build is not installed. See README.md for the required build environment." >&2
    exit 1
fi

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
build_dir="$project_dir/.build"
output_dir="$project_dir/dist"
image_name="LASTxOS-1-amd64.iso"

case "$build_dir" in
    "$project_dir"/.build) rm -rf "$build_dir" ;;
    *) printf '%s\n' "Refusing to clean unexpected build path: $build_dir" >&2; exit 1 ;;
esac

mkdir -p "$build_dir" "$output_dir"
cp -a "$project_dir/auto" "$project_dir/config" "$build_dir/"

chmod +x "$build_dir/auto/config"
for executable in \
    "$build_dir"/config/hooks/live/*.hook.chroot \
    "$build_dir"/config/hooks/normal/*.hook.chroot \
    "$build_dir"/config/includes.chroot/usr/local/bin/* \
    "$build_dir"/config/includes.chroot/usr/local/sbin/* \
    "$build_dir"/config/includes.chroot/usr/sbin/* \
    "$build_dir"/config/includes.chroot/etc/skel/Desktop/*.desktop; do
    if [ -e "$executable" ]; then
        chmod +x "$executable"
    fi
done

cd "$build_dir"
lb config

# Build in stages so we can recover from known package errors
printf '%s\n' "=== Stage 1: Bootstrap ==="
set +e
lb bootstrap 2>&1 | tee bootstrap.log
set -e

printf '%s\n' "=== Stage 2: Chroot archives ==="
set +e
lb chroot_archives 2>&1 | tee archives.log
set -e

printf '%s\n' "=== Stage 3: Chroot (includes + install + hooks) ==="
set +e
lb chroot 2>&1 | tee chroot.log
chroot_rc=$?
set -e

# Fix dictionaries-common if it failed
if [ $chroot_rc -ne 0 ]; then
    printf '%s\n' "Chroot had errors. Fixing dictionaries-common..."
    if [ -d chroot ]; then
        cat > chroot/usr/sbin/aspell-autobuildhash << 'FIX'
#!/bin/sh
exit 0
FIX
        chmod +x chroot/usr/sbin/aspell-autobuildhash

        cat > chroot/var/lib/dpkg/info/dictionaries-common.postinst << 'FIX'
#!/bin/sh
exit 0
FIX
        chmod +x chroot/var/lib/dpkg/info/dictionaries-common.postinst

        echo "no-triggers" > chroot/var/lib/dpkg/info/dictionaries-common.triggers

        chroot chroot dpkg --configure --pending --no-triggers 2>/dev/null || true
        chroot chroot apt-get -y -f install 2>/dev/null || true
    fi
fi

# Free disk space before ISO creation
printf '%s\n' "=== Cleaning up disk space ==="
rm -rf "$build_dir"/cache/* 2>/dev/null || true
rm -rf "$build_dir"/chroot/var/cache/apt/archives/*.deb 2>/dev/null || true
rm -rf "$build_dir"/chroot/var/lib/apt/lists/* 2>/dev/null || true
rm -rf "$build_dir"/*.log 2>/dev/null || true
rm -rf "$build_dir"/chroot/var/log/*.log 2>/dev/null || true
rm -rf "$build_dir"/chroot/var/tmp/* 2>/dev/null || true
df -h /

printf '%s\n' "=== Stage 4: Binary ISO ==="
set +e
lb binary 2>&1 | tee binary.log
binary_rc=$?
set -e

if [ $binary_rc -ne 0 ]; then
    printf '%s\n' "Binary stage failed. Retrying..."
    set +e
    lb binary 2>&1 | tee -a binary.log
    binary_rc=$?
    set -e
fi

if [ $binary_rc -ne 0 ]; then
    printf '%s\n' "Binary stage failed after retry." >&2
    exit 1
fi

if [ ! -s live-image-amd64.hybrid.iso ]; then
    printf '%s\n' "Build finished without producing the expected ISO." >&2
    exit 1
fi

cp live-image-amd64.hybrid.iso "$output_dir/$image_name"
cd "$output_dir"
sha256sum "$image_name" > SHA256SUMS

printf 'Built %s\n' "$output_dir/$image_name"
printf 'Checksum: %s\n' "$output_dir/SHA256SUMS"
