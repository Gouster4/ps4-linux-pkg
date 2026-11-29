#!/usr/bin/env python3
import pathlib, re, sys

dl_dir = pathlib.Path(sys.argv[1])
out_path = pathlib.Path(sys.argv[2])
vram = int(sys.argv[3])

raw_text = ""
for cand in sorted(dl_dir.glob("*bootargs*")):
    if cand.is_file() and cand.stat().st_size > 0:
        raw_text = cand.read_text(encoding="utf-8", errors="replace")
        print(f"Loaded bootargs from release download: {cand}")
        break

if not raw_text:
    raw_text = "console=tty0"
    print("Warning: No bootargs asset found in downloads; using default cmdline")

line = re.sub(r"[\r\n]+", " ", raw_text)
line = re.sub(r"\s+", " ", line).strip()

vram_token = f"vram={vram}"
if re.search(r"\bvram=\d+\b", line):
    line = re.sub(r"\bvram=\d+\b", vram_token, line)
else:
    line = f"{line} {vram_token}".strip()

out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(line + "\n", encoding="utf-8")
print(f"Wrote bootargs.txt -> {out_path}: {line}")
