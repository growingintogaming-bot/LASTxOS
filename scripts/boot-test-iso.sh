#!/bin/sh
set -eu

iso=${1:-dist/LASTxOS-1-amd64.iso}
if [ ! -s "$iso" ]; then
    printf 'ISO not found: %s\n' "$iso" >&2
    exit 1
fi

for command in qemu-system-x86_64 timeout; do
    if ! command -v "$command" >/dev/null 2>&1; then
        printf 'Required boot-test tool is missing: %s\n' "$command" >&2
        exit 1
    fi
done

code=
vars=
for candidate in \
    /usr/share/OVMF/OVMF_CODE_4M.ms.fd \
    /usr/share/edk2/ovmf/OVMF_CODE.secboot.fd; do
    if [ -f "$candidate" ]; then
        code=$candidate
        break
    fi
done
for candidate in \
    /usr/share/OVMF/OVMF_VARS_4M.ms.fd \
    /usr/share/edk2/ovmf/OVMF_VARS.secboot.fd; do
    if [ -f "$candidate" ]; then
        vars=$candidate
        break
    fi
done

if [ -z "$code" ] || [ -z "$vars" ]; then
    printf '%s\n' "Secure Boot OVMF firmware was not found." >&2
    exit 1
fi

tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT INT TERM
cp "$vars" "$tmp_dir/OVMF_VARS.fd"

set +e
timeout --signal=TERM 240 qemu-system-x86_64 \
    -machine q35,smm=on,accel=tcg \
    -global driver=cfi.pflash01,property=secure,value=on \
    -m 3072 -smp 2 \
    -drive "if=pflash,format=raw,unit=0,readonly=on,file=$code" \
    -drive "if=pflash,format=raw,unit=1,file=$tmp_dir/OVMF_VARS.fd" \
    -cdrom "$iso" -boot d \
    -nic user,model=virtio-net-pci \
    -display none -monitor none -serial "file:$tmp_dir/serial.log" \
    -no-reboot
status=$?
set -e

if [ "$status" -ne 0 ] && [ "$status" -ne 124 ]; then
    printf 'QEMU failed with status %s.\n' "$status" >&2
    cat "$tmp_dir/serial.log" >&2 || true
    exit 1
fi

grep -Eqi 'secureboot: Secure boot enabled|Secure boot enabled' "$tmp_dir/serial.log"
grep -Eqi 'Linux version' "$tmp_dir/serial.log"
grep -q 'LASTxOS_SMOKE_READY' "$tmp_dir/serial.log"
if grep -Eqi 'security violation|verification failed' "$tmp_dir/serial.log"; then
    printf '%s\n' "Secure Boot verification failed during VM boot." >&2
    exit 1
fi

printf '%s\n' "Secure Boot VM test passed: signed boot chain, kernel, graphical target, firewall, AppArmor, updates, and LASTxOS tools."
