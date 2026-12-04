# LASTxOS Quality Gates

LASTxOS is not considered delivered merely because an ISO file exists. A
release artifact must pass each automated gate below, then pass the hardware
matrix on the actual target PC.

## Automated release gates

1. Source validation: shell syntax, JSON, XML, SVG, desktop launchers, package
   policy, branding, security defaults, and workflow ordering.
2. Repository validation: every requested package must exist in the current
   Debian 13 amd64 repositories.
3. Configuration validation: Debian 13 live-build must resolve Trixie, amd64,
   hybrid BIOS/UEFI boot, graphical installer, and enforced Secure Boot.
4. ISO inspection: checksum, BIOS and UEFI boot catalogs, signed shim and GRUB,
   LASTxOS identity, required packages, installer branding, and security files.
5. Secure Boot smoke test: OVMF with Microsoft keys must boot the signed chain,
   start the Debian kernel, enable AppArmor and UFW, enable security updates,
   start the display manager, and emit `LASTxOS_SMOKE_READY`.
6. Artifact upload: the workflow uploads the ISO only after all earlier gates
   succeed.

## Current local result

- Eight source and policy tests pass.
- All shell scripts pass `sh -n` validation.
- All XML and SVG configuration parses successfully.
- All 109 requested packages exist in Debian 13's amd64 repositories.
- Debian 13 live-build accepts the configuration and resolves Secure Boot,
  hybrid boot, graphical live installation, and the expected serial test log.
- A full ISO build and QEMU boot cannot run in the current sandbox because it
  blocks user namespaces and provides no Docker, Podman, QEMU, or privileged
  mount capability.

The project is therefore a tested source candidate, not a certified final ISO.
The GitHub workflow contains the blocked build and virtual boot tests and will
refuse to publish an artifact when they fail.

## Target-PC acceptance matrix

The final image must be tested from USB before replacing another OS:

| Area | Required result |
|---|---|
| Boot | UEFI Secure Boot and USB boot succeed |
| Display | Native resolution, brightness, external display, and sleep/wake work |
| Input | Keyboard, touchpad, mouse, audio keys, and suspend key work |
| Network | Wi-Fi, Ethernet, Bluetooth, and VPN work |
| Audio/video | Speakers, microphone, webcam, and hardware video decoding work |
| Storage | Internal drives and existing Windows NTFS volumes are detected |
| Power | Battery state, suspend, resume, lid close, and power profiles work |
| Security | `lastxos-doctor` reports no warnings after installation and updates |
| Recovery | Backup, Timeshift snapshot, live-USB file recovery, and restore are tested |
| Installer | Guided install, encrypted install, reboot, and update all succeed |

## Same-hardware benchmark rules

Windows and LASTxOS must be measured on the same PC, firmware version, power
mode, network, display settings, and application workload. Until that happens,
exact RAM, boot-time, battery, frame-rate, and performance claims are not valid.

LASTxOS is designed to win on:

- No LASTxOS telemetry, advertising identifier, cloud-account requirement, or
  forced online setup
- Lower hardware barriers with no TPM or approved-CPU requirement
- User-controlled software sources and major-version upgrades
- Recovery from a live USB with open diagnostic tools
- Lower idle resource use through XFCE and compressed memory

It cannot guarantee superiority for Adobe Creative Cloud, full Microsoft 365
desktop applications, PC Game Pass, Windows-only kernel anti-cheat, or vendor
utilities because those vendors do not provide equivalent Linux products.
