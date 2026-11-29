#!/usr/bin/env python3
import pathlib, re, shlex, sys

dl_dir = pathlib.Path(sys.argv[1])
out_path = pathlib.Path(sys.argv[2])
ini_bootargs = sys.argv[3] if len(sys.argv) > 3 else ""


def arg_key(token: str) -> str:
    name = token.split("=", 1)[0].strip()
    return name.lower()


def split_tokens(text: str) -> list[str]:
    cleaned = re.sub(r"[\r\n]+", " ", text).strip()
    if not cleaned:
        return []
    try:
        tokens = shlex.split(cleaned, posix=True)
    except ValueError:
        tokens = re.sub(r"\s+", " ", cleaned).split(" ")
    return [t for t in tokens if t and not re.fullmatch(r"vram=\S+", t, flags=re.IGNORECASE)]


def merge_override(base_tokens: list[str], extra_tokens: list[str]) -> list[str]:
    override_keys = {arg_key(t) for t in extra_tokens}
    merged = [t for t in base_tokens if arg_key(t) not in override_keys]
    seen_extra: set[str] = set()
    for t in extra_tokens:
        k = arg_key(t)
        if k in seen_extra:
            merged = [x for x in merged if arg_key(x) != k]
        seen_extra.add(k)
        merged.append(t)
    return merged


raw_text = ""
for cand in sorted(dl_dir.glob("*bootargs*")):
    if cand.is_file() and cand.stat().st_size > 0:
        raw_text = cand.read_text(encoding="utf-8", errors="replace")
        print(f"Loaded bootargs from release download: {cand}")
        break

if not raw_text:
    raw_text = "console=tty0"
    print("Warning: No bootargs asset found in downloads; using default cmdline")

base_tokens = split_tokens(raw_text)
ini_raw = ini_bootargs.strip()

if not ini_raw:
    final_tokens = base_tokens
elif ini_raw.startswith("+"):
    add_tokens = split_tokens(ini_raw[1:].strip())
    final_tokens = merge_override(base_tokens, add_tokens)
else:
    final_tokens = merge_override([], split_tokens(ini_raw))

line = " ".join(final_tokens).strip()
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(line + "\n", encoding="utf-8")
print(f"Wrote bootargs.txt -> {out_path}: {line}")
