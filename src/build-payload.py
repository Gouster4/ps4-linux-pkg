#!/usr/bin/env python3
from pathlib import Path
import argparse
import hashlib
import json
import os


def main() -> None:
    parser = argparse.ArgumentParser()
    for name in ("build", "probe-build", "probe-linker"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--raw-bin", type=Path, default=None)
    args = parser.parse_args()

    build_dir = args.build.resolve()
    build_dir.mkdir(parents=True, exist_ok=True)

    raw_path = args.raw_bin
    if raw_path is None:
        env_bin = os.environ.get("MB_BIN_SRC", "").strip()
        if env_bin:
            raw_path = Path(env_bin)

    assert raw_path is not None and raw_path.is_file() and raw_path.stat().st_size > 0, (
        f"Missing raw multiboot bin: {raw_path}"
    )

    blob = raw_path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    rows = [
        ",".join(f"0x{v:02x}" for v in blob[i : i + 16])
        for i in range(0, len(blob), 16)
    ]

    (build_dir / "bundled-payload.h").write_text(
        f'#define ATV_PAYLOAD_SHA256 "{digest}"\n'
        "static const unsigned char atv_bundled_payload[] = {\n"
        + ",\n".join(rows)
        + "\n};\n",
        encoding="utf-8",
    )

    meta = {
        "bytes": len(blob),
        "sha256": digest,
        "raw_source": str(raw_path),
        "execution": "GoldHEN BinLoader, raw multiboot bin delivered intact",
        "console_tested": False,
    }
    (build_dir / "payload-build.json").write_text(
        json.dumps(meta, indent=2) + "\n",
        encoding="utf-8",
    )
    print("Bundled raw multiboot payload:", len(blob), "bytes;", digest)


if __name__ == "__main__":
    main()
