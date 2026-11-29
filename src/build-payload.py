#!/usr/bin/env python3
"""Embed the raw ps4-multiboot .bin directly into bundled-payload.h for BinLoader delivery."""
from pathlib import Path
import argparse, hashlib, json, os, sys

p = argparse.ArgumentParser()
p.add_argument("--build", type=Path, required=True)
p.add_argument("--probe-build", type=Path, required=False)
p.add_argument("--probe-linker", type=Path, required=False)
p.add_argument("--mb-bin", type=Path, required=False)
args = p.parse_args()

b = args.build.resolve()
b.mkdir(parents=True, exist_ok=True)

mb_bin_path = args.mb_bin or (Path(os.environ["MB_BIN_SRC"]) if os.environ.get("MB_BIN_SRC") else None)
if not mb_bin_path or not Path(mb_bin_path).is_file():
    sys.exit("Error: MB_BIN_SRC (--mb-bin or MB_BIN_SRC env) is missing or not a file")

mb_bin_path = Path(mb_bin_path).resolve()
blob = mb_bin_path.read_bytes()
if len(blob) == 0:
    sys.exit(f"Error: Multiboot payload binary is empty: {mb_bin_path}")

sha = hashlib.sha256(blob).hexdigest()
rows = [",".join(f"0x{v:02x}" for v in blob[i : i + 16]) for i in range(0, len(blob), 16)]

header_text = (
    f'#define LINUX_PAYLOAD_SHA256 "{sha}"\n'
    f"static const unsigned char linux_bundled_payload[] = {{\n"
    + ",\n".join(rows)
    + "\n};\n"
)
(b / "bundled-payload.h").write_text(header_text, encoding="utf-8")

boot_inputs_path = b / "boot-inputs.h"
boot_input_checks = boot_inputs_path.read_text(encoding="utf-8").splitlines() if boot_inputs_path.is_file() else []

meta = {
    "bytes": len(blob),
    "sha256": sha,
    "raw_source": str(mb_bin_path),
    "execution": "GoldHEN BinLoader, direct raw ps4-multiboot .bin delivered to 127.0.0.1:9090",
    "boot_input_checks": boot_input_checks,
    "console_tested": False,
}
(b / "payload-build.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
print(f"Embedded direct ps4-multiboot payload from {mb_bin_path.name}: {len(blob)} bytes; {sha}")
