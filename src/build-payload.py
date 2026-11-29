#!/usr/bin/env python3
"""Embed all ps4-multiboot .bin files from assets into bundled-payload.h."""
from pathlib import Path
import argparse, hashlib, json, os, re, sys

p = argparse.ArgumentParser()
p.add_argument("--build", type=Path, required=True)
p.add_argument("--probe-build", type=Path, required=False)
p.add_argument("--probe-linker", type=Path, required=False)
p.add_argument("--assets", type=Path, required=False)
p.add_argument("--mb-bin", type=Path, required=False)
args = p.parse_args()

b = args.build.resolve()
b.mkdir(parents=True, exist_ok=True)


def parse_fw_from_name(filename: str) -> int:
    stem = Path(filename).stem
    m_dot = re.search(r"(?<!\d)(\d{1,2})\.(\d{1,2})(?!\d)", stem)
    if m_dot:
        return int(m_dot.group(1)) * 100 + int(m_dot.group(2))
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


def c_ident(name: str, idx: int) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", Path(name).stem)
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"bin_{cleaned}"
    return f"linux_mb_blob_{idx}_{cleaned}"


def format_array(sym: str, blob: bytes) -> str:
    rows = [",".join(f"0x{v:02x}" for v in blob[i : i + 16]) for i in range(0, len(blob), 16)]
    body = ",\n".join(rows) if rows else ""
    return f"static const unsigned char {sym}[] = {{\n{body}\n}};\n"


def c_escape(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


assets_dir = args.assets or (Path(os.environ["ASSETS_DIR"]) if os.environ.get("ASSETS_DIR") else None)
bin_paths: list[Path] = []

if assets_dir and Path(assets_dir).is_dir():
    bin_paths = [
        p.resolve()
        for p in sorted(Path(assets_dir).glob("*.bin"))
        if p.is_file() and p.stat().st_size > 0 and p.name != "multiboot.bin"
    ]
    if not bin_paths:
        bin_paths = [
            p.resolve()
            for p in sorted(Path(assets_dir).glob("*.bin"))
            if p.is_file() and p.stat().st_size > 0
        ]

if not bin_paths:
    mb_bin_path = args.mb_bin or (Path(os.environ["MB_BIN_SRC"]) if os.environ.get("MB_BIN_SRC") else None)
    if not mb_bin_path or not Path(mb_bin_path).is_file():
        sys.exit("Error: No .bin assets found in --assets/ASSETS_DIR and MB_BIN_SRC is missing")
    bin_paths = [Path(mb_bin_path).resolve()]

entries = []
parts = [
    "#ifndef LINUX_BUNDLED_PAYLOAD_H\n",
    "#define LINUX_BUNDLED_PAYLOAD_H\n",
    "#include <stddef.h>\n\n",
    "typedef struct {\n",
    "  const char *name;\n",
    "  int fw_version;\n",
    "  int is_generic;\n",
    "  const unsigned char *data;\n",
    "  size_t size;\n",
    "} linux_payload_entry_t;\n\n",
]

for idx, bp in enumerate(bin_paths):
    blob = bp.read_bytes()
    if len(blob) == 0:
        sys.exit(f"Error: Multiboot payload binary is empty: {bp}")
    fw_ver = parse_fw_from_name(bp.name)
    is_generic = 1 if fw_ver == 0 else 0
    sym = c_ident(bp.name, idx)
    sha = hashlib.sha256(blob).hexdigest()
    parts.append(format_array(sym, blob))
    parts.append("\n")
    entries.append(
        {
            "name": bp.name,
            "fw_version": fw_ver,
            "is_generic": is_generic,
            "sym": sym,
            "size": len(blob),
            "sha256": sha,
            "path": str(bp),
        }
    )

# Pick generic entry (prefer shortest name among generic entries, else shortest overall)
generic_entries = [e for e in entries if e["is_generic"]]
pool = generic_entries if generic_entries else entries
pool_sorted = sorted(pool, key=lambda e: (len(e["name"]), e["name"].lower()))
default_entry = pool_sorted[0]

parts.append(f'#define LINUX_PAYLOAD_SHA256 "{default_entry["sha256"]}"\n')
parts.append(f"#define LINUX_PAYLOAD_COUNT {len(entries)}U\n\n")
parts.append("static const linux_payload_entry_t linux_payload_entries[] = {\n")
for e in entries:
    parts.append(
        f'  {{ "{c_escape(e["name"])}", {e["fw_version"]}, {e["is_generic"]}, {e["sym"]}, sizeof({e["sym"]}) }},\n'
    )
parts.append("};\n\n")
parts.append(f"static const unsigned char * const linux_bundled_payload = {default_entry['sym']};\n")
parts.append(f"static const size_t linux_bundled_payload_size = sizeof({default_entry['sym']});\n")
parts.append("#endif\n")

(b / "bundled-payload.h").write_text("".join(parts), encoding="utf-8")

boot_inputs_path = b / "boot-inputs.h"
boot_input_checks = boot_inputs_path.read_text(encoding="utf-8").splitlines() if boot_inputs_path.is_file() else []

meta = {
    "count": len(entries),
    "default_payload": default_entry["name"],
    "default_bytes": default_entry["size"],
    "default_sha256": default_entry["sha256"],
    "entries": [
        {
            "name": e["name"],
            "fw_version": e["fw_version"],
            "is_generic": bool(e["is_generic"]),
            "bytes": e["size"],
            "sha256": e["sha256"],
            "raw_source": e["path"],
        }
        for e in entries
    ],
    "execution": "GoldHEN BinLoader, firmware-matched or generic ps4-multiboot .bin delivered to 127.0.0.1:9090",
    "boot_input_checks": boot_input_checks,
    "console_tested": False,
}
(b / "payload-build.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
for e in entries:
    print(
        f"Embedded payload {e['name']}: {e['size']} bytes; fw={e['fw_version']} generic={e['is_generic']} sha256={e['sha256']}"
    )
