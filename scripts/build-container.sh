#!/bin/sh
set -eu

project_dir=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

if [ -n "${CONTAINER_ENGINE:-}" ]; then
    engine=$CONTAINER_ENGINE
elif command -v podman >/dev/null 2>&1; then
    engine=podman
elif command -v docker >/dev/null 2>&1; then
    engine=docker
else
    printf '%s\n' "Docker or Podman is required for the container build." >&2
    exit 1
fi

host_uid=$(id -u)
host_gid=$(id -g)

"$engine" run --rm --privileged \
    -e "HOST_UID=$host_uid" \
    -e "HOST_GID=$host_gid" \
    -v "$project_dir:/workspace" \
    -w /workspace \
    debian:trixie-slim \
    sh -ec 'apt-get update
apt-get install -y --no-install-recommends live-build debootstrap squashfs-tools xorriso isolinux syslinux-common grub-pc-bin grub-efi-amd64-bin mtools dosfstools ca-certificates
sh ./scripts/build.sh
chown -R "$HOST_UID:$HOST_GID" /workspace/dist'
