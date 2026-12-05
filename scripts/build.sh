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

# Build the chroot, allowing failures from broken package triggers
set +e
lb build 2>&1 | tee build.log
build_rc=$?
set -e

# If the build failed due to dictionaries-common, fix it and retry the ISO stages
if [ $build_rc -ne 0 ]; then
    printf '%s\n' "Build had errors (known: dictionaries-common trigger). Fixing chroot and rebuilding ISO..."

    # Fix the broken aspell-autobuildhash in the chroot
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

        cat > chroot/var/lib/dpkg/info/dictionaries-common.triggers << 'FIX'
no-triggers
FIX

        # Force configure pending packages
        chroot chroot dpkg --configure --pending --no-triggers 2>/dev/null || true

        # Retry the binary/ISO stages
        set +e
        lb binary 2>&1 | tee -a build.log
        binary_rc=$?
        set -e

        if [ $binary_rc -ne 0 ]; then
            # One more attempt with lb binary
            set +e
            lb binary 2>&1 | tee -a build.log
            binary_rc=$?
            set -e
        fi

        if [ $binary_rc -ne 0 ]; then
            printf '%s\n' "Binary stage still failed. Check build.log for details." >&2
            exit 1
        fi
    else
        printf '%s\n' "No chroot found. Build failed before chroot creation." >&2
        exit 1
    fi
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
