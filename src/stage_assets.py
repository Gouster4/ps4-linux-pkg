#!/usr/bin/env python3
import json, pathlib, shutil, subprocess, sys

mode = sys.argv[1]

if mode == "metadata-header":
    for hdr_arg in sys.argv[2:]:
        hdr = pathlib.Path(hdr_arg)
        if hdr.is_file():
            txt = hdr.read_text(encoding="utf-8", errors="replace")
            if "SYSTEM_BYTES" not in txt:
                txt += "\n#ifndef SYSTEM_BYTES\n#define SYSTEM_BYTES 0ULL\n#endif\n"
            hdr.write_text(txt, encoding="utf-8")

elif mode == "boot-inputs":
    path = pathlib.Path(sys.argv[2])
    mb_dir, pkg_dir = sys.argv[3], sys.argv[4]
    if path.is_file():
        txt = path.read_text(encoding="utf-8")
        txt = (
            txt.replace("@LINUX_BOOT_DIR@", mb_dir)
            .replace("@ATV_BOOT_DIR@", mb_dir)
            .replace("@LINUX_CONTROL_PATH@", f"{pkg_dir}/launch-control.bin")
            .replace("@ATV_CONTROL_PATH@", f"{pkg_dir}/launch-control.bin")
            .replace("@LINUX_RESULT_PATH@", f"{pkg_dir}/launch-result.bin")
            .replace("@ATV_RESULT_PATH@", f"{pkg_dir}/launch-result.bin")
        )
        path.write_text(txt, encoding="utf-8")

elif mode == "multiboot-assets":
    assets_dir = pathlib.Path(sys.argv[2])
    dl_dir = pathlib.Path(sys.argv[3])
    vram = sys.argv[4]
    krn_name = sys.argv[5]
    baikal_krn_name = sys.argv[6]
    ini_name = sys.argv[7]
    mesa_tarball = sys.argv[8]
    mb_bin_src = sys.argv[9] if len(sys.argv) > 9 else ""
    fetched_raw = sys.argv[10] if len(sys.argv) > 10 else ""

    assets_dir.mkdir(parents=True, exist_ok=True)
    staged = []

    # Keep linux.elf as a 0-byte asset entry; raw multiboot .bin is embedded directly
    # and also staged into assets/multiboot.bin for inclusion in the PKG.
    (assets_dir / "linux.elf").write_bytes(b"")
    staged.append("linux.elf")

    mb_out = assets_dir / "multiboot.bin"
    if mb_out.exists():
        mb_out.unlink()
    if mb_bin_src and pathlib.Path(mb_bin_src).is_file():
        shutil.copy2(pathlib.Path(mb_bin_src), mb_out)
        staged.append("multiboot.bin")
        print(
            f"Staged multiboot payload asset: {mb_bin_src} -> {mb_out} ({mb_out.stat().st_size} bytes)",
            file=sys.stderr,
        )
    else:
        raise FileNotFoundError(f"Multiboot payload binary missing: {mb_bin_src}")

    (assets_dir / "data-gib.txt").write_text("32\n", encoding="utf-8")
    staged.append("data-gib.txt")

    (assets_dir / "vram.txt").write_text(f"{vram}\n", encoding="utf-8")
    staged.append("vram.txt")

    if (assets_dir / "bootargs.txt").is_file():
        staged.append("bootargs.txt")

    baikal_out = assets_dir / "bzImage-baikal"
    if baikal_out.exists():
        baikal_out.unlink()

    krn_out = assets_dir / "bzImage"
    if krn_out.exists():
        krn_out.unlink()
    krn_src = dl_dir / krn_name if krn_name else None
    if krn_src and krn_src.is_file():
        shutil.copy2(krn_src, krn_out)
        staged.append("bzImage")

    has_baikal = "0"
    baikal_src = dl_dir / baikal_krn_name if baikal_krn_name else None
    if baikal_src and baikal_src.is_file():
        shutil.copy2(baikal_src, baikal_out)
        staged.append("bzImage-baikal")
        has_baikal = "1"
        print(f"Staged dedicated Baikal kernel: {baikal_krn_name}", file=sys.stderr)
    else:
        print(
            "No separate Baikal kernel asset found; omitting bzImage-baikal and patching build scripts",
            file=sys.stderr,
        )

    old_xz = assets_dir / "initramfs.cpio.xz"
    if old_xz.exists():
        old_xz.unlink()

    ini_out = assets_dir / "initramfs.cpio.gz"
    if ini_out.exists():
        ini_out.unlink()
    ini_src = dl_dir / ini_name if ini_name else None
    if ini_src and ini_src.is_file():
        ftype = subprocess.check_output(["file", "-b", str(ini_src)], text=True, stderr=subprocess.DEVNULL).lower()
        if "gzip" in ftype or ini_src.suffix == ".gz":
            shutil.copy2(ini_src, ini_out)
        else:
            with ini_src.open("rb") as f_in, ini_out.open("wb") as f_out:
                subprocess.run(["gzip", "-9", "-c"], stdin=f_in, stdout=f_out, check=True)
        staged.append("initramfs.cpio.gz")

    mesa_out = assets_dir / "ps4-mesa.tar.xz"
    if mesa_out.exists():
        mesa_out.unlink()
    mesa_src = pathlib.Path(mesa_tarball) if mesa_tarball else None
    if mesa_src and mesa_src.is_file():
        shutil.copy2(mesa_src, mesa_out)
        staged.append("ps4-mesa.tar.xz")
        print(f"Staged ps4-mesa.tar.xz ({mesa_out.stat().st_size} bytes)", file=sys.stderr)
    else:
        print("No ps4-mesa.tar.xz found in release downloads or MESA_TARBALL; omitting from manifest", file=sys.stderr)

    fetched_list = [line.strip() for line in fetched_raw.splitlines() if line.strip()]
    manifest = {
        "fetched_release_assets": fetched_list,
        "staged_assets": staged,
    }
    (assets_dir / "staged-assets.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"HAS_BAIKAL_KERNEL={has_baikal}")
