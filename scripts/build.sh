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

# The workspace transport does not preserve executable bits. Restore them in
# the isolated build tree so live-build hooks and installed tools work.
chmod +x "$build_dir/auto/config"
for executable in \
    "$build_dir"/config/hooks/live/*.hook.chroot \
    "$build_dir"/config/includes.chroot/usr/local/bin/* \
    "$build_dir"/config/includes.chroot/usr/local/sbin/* \
    "$build_dir"/config/includes.chroot/etc/skel/Desktop/*.desktop; do
    if [ -e "$executable" ]; then
        chmod +x "$executable"
    fi
done

cd "$build_dir"
lb config
lb build

if [ ! -s live-image-amd64.hybrid.iso ]; then
    printf '%s\n' "live-build finished without producing the expected ISO." >&2
    exit 1
fi

cp live-image-amd64.hybrid.iso "$output_dir/$image_name"
cd "$output_dir"
sha256sum "$image_name" > SHA256SUMS

printf 'Built %s\n' "$output_dir/$image_name"
printf 'Checksum: %s\n' "$output_dir/SHA256SUMS"
