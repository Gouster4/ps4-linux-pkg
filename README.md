# PS4 Linux Multiboot (`LNUX00001`)

Install a ready-to-launch PS4 Linux Multiboot PKG directly on your jailbroken PlayStation 4. Instead of manually uploading core boot files and firmware-specific payload binaries over FTP first, the PKG sets up the multiboot boot files and optional 3D Mesa bundle for you so you can jump straight to adding your Linux distros.

## What This PKG Does For You

- **Skips manual boot-file copying:** Core multiboot assets (`bzImage`, `initramfs.cpio.gz`, `bootargs.txt`, and payload binaries) are already packaged and handled by the installer—no need to manually push the base boot files to `/data/linux/boot/` (or `/user/linux/boot`) over FTP before starting.
- **Includes 3D Mesa support:** Stages `ps4-mesa.tar.xz` into `/user/home` when available so compatible distros can enable OpenGL / Vulkan GPU acceleration.
- **Standalone Title ID:** Installs under `LNUX00001` (`Linux`) alongside your existing PS4 apps without touching system software or repartitioning your drive.

## Getting Started

1. **Install the PKG:** Install the built `Linux-PS4.pkg` on your jailbroken PS4 (with GoldHEN enabled) using the PS4 Debug Settings / Package Installer.
2. **Add your Linux distro rootfs:** This PKG handles the multiboot loader and base boot files, **not** your Linux distribution filesystem. Download or prepare an `x86_64` rootfs archive (`.tar.xz`, `.tar.gz`, or `.tar.bz2`) named `<name>-ps4-rootfs.<ext>` (for example, `debian-ps4-rootfs.tar.xz` or `ubuntu-ps4-rootfs.tar.xz`).
3. **Copy the rootfs to the PS4:** Using an FTP client on your PC (set to **Binary** transfer mode) or another transfer method to your PS4's `/user/home/` directory, upload your `<name>-ps4-rootfs.*` archive(s).
4. **Launch & install the distro:** Open **Linux** (`LNUX00001`) from the PS4 home screen to run the multiboot payload, pick your distro from the menu, and install it to internal storage or USB.

## Managing Distros & Graphics

- **Multiple distros:** Place additional `<name>-ps4-rootfs.*` archives in `/user/home/` and they will appear in the multiboot menu.
- **Reinstalling or removing:** Delete the distro's disk image (`<name>-ps4.img`) in `/user/home/` to reinstall, or remove both the `.img` and the rootfs archive to delete it.
- **3D acceleration:** If `ps4-mesa.tar.xz` is present in `/user/home/` on a supported distro (such as one with `glibc` 2.38+), extract it to `/` and enable it with `/opt/ps4-mesa/bin/ps4-mesa-enable`, then reboot.

## Credits & Acknowledgments

Built by adapting the **[android-tv-ps4](https://github.com/odiecay/android-tv-ps4)** PS4 launcher/PKG workflow to boot **[PS4 Multiboot](https://github.com/blue0x1/ps4-multiboot)** by Chokri Hammedi (`blue0x1`), using the **[Strawberry](https://gitlab.com/rmuxnet/linux)** PS4 Linux kernel, **[Mesa](https://mesa3d.org/)**, **[ps4-payload-sdk](https://github.com/Scene-Collective/ps4-payload-sdk)**, **[ps4-libjbc](https://github.com/sleirsgoevy/ps4-libjbc)**, and **[GoldHEN](https://github.com/GoldHEN/GoldHEN)**.

## Info & Donations

* **How it's made:** Built primarily using AI-assisted patching with manual adjustments and testing. It repurposes the AndroidTV for PS4 package by replacing the Android files with PS4 Multiboot and updating the graphics and build scripts.
* **Maintenance:** Automated via GitHub Actions; only major upstream updates may occasionally require patch adjustments.
* **Donations:** Not accepted here. If you'd like to contribute, please support the original developers listed in the **Credits** section—they did the complex foundational work.
