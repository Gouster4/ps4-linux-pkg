#!/usr/bin/env python3
import json, pathlib, re, shutil, subprocess, sys

mode = sys.argv[1]


def extract_fw_code(filename: str) -> int:
    stem = pathlib.Path(filename).stem
    # Match dotted version like 14.02 or 12.50
    m_dot = re.search(r"(?<!\d)(\d{1,2})\.(\d{1,2})(?!\d)", stem)
    if m_dot:
        return int(m_dot.group(1)) * 100 + int(m_dot.group(2))
    # Match 4-digit version like 1402 or 1250 not preceded/followed by digits or mb
    for m in re.finditer(r"(?<!\d)(\d{3,4})(?!\d)", stem):
        tok = m.group(1)
        end_idx = m.end()
        tail = stem[end_idx : end_idx + 2].lower()
        if tail == "mb":
            continue
        val = int(tok)
        if 100 <= val <= 9999:
            return val
    return 0


def pick_generic_bin(bin_files: list[pathlib.Path]) -> pathlib.Path | None:
    if not bin_files:
        return None
    generic = [p for p in bin_files if extract_fw_code(p.name) == 0]
    pool = generic if generic else bin_files
    pool.sort(key=lambda p: (len(p.name), p.name.lower()))
    return pool[0]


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
    krn_name = sys.argv[4] if len(sys.argv) > 4 else ""
    baikal_krn_name = sys.argv[5] if len(sys.argv) > 5 else ""
    ini_name = sys.argv[6] if len(sys.argv) > 6 else ""
    mesa_tarball = sys.argv[7] if len(sys.argv) > 7 else ""
    mb_bin_src = sys.argv[8] if len(sys.argv) > 8 else ""
    fetched_raw = sys.argv[9] if len(sys.argv) > 9 else ""

    assets_dir.mkdir(parents=True, exist_ok=True)
    staged = []

    (assets_dir / "linux.elf").write_bytes(b"")
    staged.append("linux.elf")

    vram_file = assets_dir / "vram.txt"
    if vram_file.exists():
        vram_file.unlink()

    # Remove stale staged .bin files before staging current set
    for old_bin in assets_dir.glob("*.bin"):
        old_bin.unlink()

    all_bins = [p for p in sorted(dl_dir.glob("*.bin")) if p.is_file() and p.stat().st_size > 0]
    if mb_bin_src and pathlib.Path(mb_bin_src).is_file() and pathlib.Path(mb_bin_src).stat().st_size > 0:
        src_resolved = pathlib.Path(mb_bin_src).resolve()
        if all(p.resolve() != src_resolved for p in all_bins):
            all_bins.append(pathlib.Path(mb_bin_src))

    if not all_bins:
        raise FileNotFoundError(f"No non-empty multiboot .bin binaries found in {dl_dir} or {mb_bin_src}")

    for bfile in all_bins:
        dst = assets_dir / bfile.name
        shutil.copy2(bfile, dst)
        staged.append(bfile.name)
        print(
            f"Staged multiboot .bin asset: {bfile} -> {dst} ({dst.stat().st_size} bytes, fw_code={extract_fw_code(bfile.name)})",
            file=sys.stderr,
        )

    generic_src = pick_generic_bin(all_bins)
    mb_out = assets_dir / "multiboot.bin"
    if generic_src:
        shutil.copy2(generic_src, mb_out)
        staged.append("multiboot.bin")

    (assets_dir / "data-gib.txt").write_text("32\n", encoding="utf-8")
    staged.append("data-gib.txt")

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
