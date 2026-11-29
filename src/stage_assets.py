#!/usr/bin/env python3
import pathlib, shutil, subprocess, sys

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
            txt.replace("@ATV_BOOT_DIR@", mb_dir)
            .replace("@ATV_CONTROL_PATH@", f"{pkg_dir}/launch-control.bin")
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

    assets_dir.mkdir(parents=True, exist_ok=True)
    # Keep linux.elf as a 0-byte asset entry; raw multiboot .bin is embedded directly.
    (assets_dir / "linux.elf").write_bytes(b"")
    (assets_dir / "data-gib.txt").write_text("32\n", encoding="utf-8")
    (assets_dir / "vram.txt").write_text(f"{vram}\n", encoding="utf-8")

    baikal_out = assets_dir / "bzImage-baikal"
    if baikal_out.exists():
        baikal_out.unlink()

    krn_src = dl_dir / krn_name if krn_name else None
    if krn_src and krn_src.is_file():
        shutil.copy2(krn_src, assets_dir / "bzImage")

    has_baikal = "0"
    baikal_src = dl_dir / baikal_krn_name if baikal_krn_name else None
    if baikal_src and baikal_src.is_file():
        shutil.copy2(baikal_src, baikal_out)
        has_baikal = "1"
        print(f"Staged dedicated Baikal kernel: {baikal_krn_name}", file=sys.stderr)
    else:
        print(
            "No separate Baikal kernel asset found; omitting duplicate bzImage-baikal and patching build scripts",
            file=sys.stderr,
        )

    ini_src = dl_dir / ini_name if ini_name else None
    if ini_src and ini_src.is_file():
        ini_out = assets_dir / "initramfs.cpio.xz"
        ftype = subprocess.check_output(["file", "-b", str(ini_src)], text=True, stderr=subprocess.DEVNULL).lower()
        if "xz" in ftype:
            shutil.copy2(ini_src, ini_out)
        else:
            with ini_src.open("rb") as f_in, ini_out.open("wb") as f_out:
                subprocess.run(["xz", "-9", "-c"], stdin=f_in, stdout=f_out, check=True)

    mesa_src = pathlib.Path(mesa_tarball) if mesa_tarball else None
    if mesa_src and mesa_src.is_file():
        mesa_out = assets_dir / "ps4-mesa.tar.xz"
        shutil.copy2(mesa_src, mesa_out)
        print(f"Staged ps4-mesa.tar.xz ({mesa_out.stat().st_size} bytes)", file=sys.stderr)
    else:
        print("Warning: No ps4-mesa.tar.xz found in release downloads or MESA_TARBALL", file=sys.stderr)

    if mb_bin_src and pathlib.Path(mb_bin_src).is_file():
        print(f"Direct multiboot payload source verified: {mb_bin_src} ({pathlib.Path(mb_bin_src).stat().st_size} bytes)", file=sys.stderr)

    print(f"HAS_BAIKAL_KERNEL={has_baikal}")
