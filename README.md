# LASTxOS

LASTxOS is a bootable, installable desktop operating system for 64-bit Intel
and AMD PCs. It combines Debian 13 Stable's hardware support with the XFCE 4.20
desktop and a custom dark teal interface.

![LASTxOS logo](assets/logo.svg)

## Version 1 goals

- Boots on modern UEFI PCs and most older BIOS PCs
- Uses Debian's signed shim, GRUB, and kernel for UEFI Secure Boot
- Runs as a live system without changing the computer
- Offers installation from the boot menu
- Includes a branded graphical installer in the live desktop
- Includes Wi-Fi, Bluetooth, printing, firmware updates, and recovery tools
- Includes Firefox, LibreOffice, VLC, GParted, and Flatpak
- Uses a lightweight desktop suitable for both new and modest hardware
- Enables AppArmor, an incoming firewall, and automatic security updates
- Adds a software center, backups, Windows app support, and optional Steam
- Adds a control center and built-in security and hardware diagnostics

## Build an ISO

The build needs about 15 GB of free disk space and an internet connection.

### GitHub Actions (easiest)

1. Create a Git repository containing this directory and push it to GitHub.
2. Open **Actions**, select **Build LASTxOS ISO**, and choose **Run workflow**.
3. Download the `LASTxOS-ISO` artifact after all source, ISO inspection, and
   Secure Boot virtual-machine tests succeed.

### Docker or Podman

```sh
make iso-container
```

The container needs privileged mode because Debian's live-image builder uses
mounts and chroots. The finished ISO and checksum are written to `dist/`.

### Debian or Ubuntu build machine

Install the build dependencies, then run:

```sh
sudo make iso
```

## Test and install

1. Compare the ISO's SHA-256 checksum with `dist/SHA256SUMS`.
2. Write the ISO to an 8 GB or larger USB drive with Rufus, balenaEtcher, or
   GNOME Disks.
3. Back up important files before changing partitions.
4. Boot the USB and choose the live option to test Wi-Fi, audio, graphics,
   keyboard, touchpad, and sleep.
5. Open **Install LASTxOS** from the live desktop when ready.

Windows PCs may require opening the one-time boot menu with F12, F9, Esc, or
another manufacturer-specific key. Secure Boot uses Debian's signed boot chain.
Some firmware calls the required trust setting "Microsoft 3rd Party UEFI CA".

## Check a Windows PC

Run `scripts/hardware-info.ps1` from PowerShell before installation. It creates
`LASTxOS-hardware.txt` with the architecture, firmware mode, processor, memory,
graphics, storage, Wi-Fi, and Secure Boot state.

## Customize

- Packages: `config/package-lists/desktop.list.chroot`
- Live-build options: `auto/config`
- Desktop defaults: `config/includes.chroot/etc/xdg/xfce4/`
- Wallpaper: `config/includes.chroot/usr/share/backgrounds/lastxos/wallpaper.png`
- Welcome page: `config/includes.chroot/usr/share/doc/lastxos/welcome.html`

Run `make check` after changing scripts or configuration.

`make test` runs the local source and policy test suite. The release workflow
also verifies ISO contents and signed EFI binaries, then boots the image under
Secure Boot and requires the graphical target before publishing the artifact.

See `COMPARISON.md` for a current technical comparison with Windows 11 and
mainstream desktop Linux. See `QUALITY.md` for release gates, current test
results, and the target-PC acceptance matrix.

## Base and licensing

LASTxOS is built from Debian 13 GNU/Linux packages. Each included package retains
its own license. The original LASTxOS configuration and branding files are
available under the MIT license in `LICENSE`.
