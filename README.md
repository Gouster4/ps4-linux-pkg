# PS4 Linux Multiboot PKG (`ps4-linux-pkg`)

Installable PlayStation 4 `.pkg` launcher and build pipeline that adapts the `android-tv-ps4` launcher/packager to boot **PS4 Multiboot** payloads and Linux runtime assets (`bzImage`, `initramfs.cpio.gz`, `bootargs.txt`, firmware-specific multiboot `.bin` binaries such as `linux-2048mb.bin` / `linux-2048mb-14.02.bin`, and `ps4-mesa.tar.xz`) instead of an Android TV `userdata` partition image[span_2](start_span)[span_2](end_span)[span_3](start_span)[span_3](end_span).

## Overview

Rather than flashing an Android `system.sfs` / `data.zip` layout onto `/user/app/...`, this project packages a custom PS4 title (configured via `linux.ini`, defaulting to Title ID `LNUX00001` and Content ID `IV0000-LNUX00001_00-PS4LINUXMB000000`) that:

- Replaces Android TV strings, paths, and identifiers with Linux / Multiboot equivalents across the launcher, scripts, and package metadata.
- Bypasses Android partition/sparse-image (`PS4ANDROID13-SPARSE-V015` / `data-gib.txt`) installation steps and skips optional/missing assets (`vram.txt`, or `bzImage-baikal` when no dedicated Baikal kernel is staged).
- Stages `ps4-mesa.tar.xz` into `home_dir` (`/user/home`) when present, and embeds staged multiboot `.bin` payloads and `bootargs.txt` for delivery.
- Patches build scripts for Python environments older than 3.11 (providing a `hashlib.file_digest` fallback shim) and Ubuntu 22.04 Jammy runners where `clang-18` / `lld-18` packages are not available from default apt repositories.

## How It Works

### 1. Configuration (`linux.ini`)
Defines the target package identity and console paths:
- `id` (Title ID, e.g., `LNUX00001`)
- `content_id` (e.g., `IV0000-LNUX00001_00-PS4LINUXMB000000`)
- `name` (displayed title, e.g., `Linux`)
- `pkg_dir` (e.g., `/user/app/LNUX00001`)
- `boot_parent` (e.g., `/data/linux`)
- `home_dir` (e.g., `/user/home`)

### 2. Build & Patch Pipeline (`src/`)
- **`patch_build.py`**:
  - `bypass-checks`: Strips blocking `assert` checks in build helper scripts, sets C standard/buffer limits in `build-payload.py`, and injects the `hashlib.file_digest` fallback into `build-payload.py` and `build-release.py`.
  - `id-and-paths`: Rewrites Title IDs, Content IDs, branding strings, and paths across the workspace.
  - `install-prebuilt`: Adapts `install-prebuilt.c` for multiboot by removing `vram.txt` from required asset checks, skipping Android partition/data steps, and copying `ps4-mesa.tar.xz` into `home_dir`.
  - `boot-stage`: Adapts `boot-stage.c` with firmware detection (`kern.osreldate`) and payload selection/delivery.
- **`patch_release_meta.py`**:
  - Updates `prepare-build.py` and `build-release.py` metadata, expected asset lists (`bzImage`, `initramfs.cpio.gz`, `bootargs.txt`, `linux.elf`, `multiboot.bin`, `ps4-mesa.tar.xz`, and optional `bzImage-baikal`), `build-payload.py` `--assets` arguments, and the `hashlib.file_digest` compatibility shim.

### 3. UI & Branding Graphics
The native 1280×720 Orbis UI combines:
- **Pre-rendered slides** (`slide-0.rgba` through `slide-3.rgba`, `1280 * 720 * 4` bytes each, cycled every 12 seconds), generated via SVG/PNG rendering (`artwork/build-slides.py`) and converted to raw RGBA.
- **Runtime C drawing** (`source/installer-ui.c`), which draws status lines, progress bars, error details, and fallback text using built-in bitmap fonts (`font34` / `font22`).

## Requirements & Compatibility

- **Console & Jailbreak:** Jailbroken PS4 running GoldHEN (supports firmware families targeted by `ps4-payload-sdk` / `PS4 Multiboot`, including 11.00 and 14.0x multiboot binaries)[span_4](start_span)[span_4](end_span).
- **Build Host:** Linux x86-64 (such as GitHub Actions Ubuntu 22.04) with Python 3, Pillow, OpenOrbis PS4 Toolchain (`create-fself`, `create-gp4`, `PkgTool.Core`), and LLVM/Clang/LLD[span_5](start_span)[span_5](end_span).

## Credits

- **[android-tv-ps4](https://github.com/odiecay/android-tv-ps4)** (by odiecay): Original PS4 launcher, UI, and PKG build structure[span_6](start_span)[span_6](end_span).
- **[PS4 Multiboot](https://github.com/blue0x1/ps4-multiboot)** (by Chokri Hammedi / `blue0x1`): Multiboot payload, initramfs boot flow, and Mesa 3D packaging concepts[span_7](start_span)[span_7](end_span).
- **[Strawberry Linux Kernel](https://gitlab.com/rmuxnet/linux)** (by `@7xkq` / `rmuxnet`), **[ps4-libjbc](https://github.com/sleirsgoevy/ps4-libjbc)**, **[ps4-payload-sdk](https://github.com/Scene-Collective/ps4-payload-sdk)**, **[Mesa](https://mesa3d.org/)**, and **[GoldHEN](https://github.com/GoldHEN/GoldHEN)**[span_8](start_span)[span_8](end_span)[span_9](start_span)[span_9](end_span).
