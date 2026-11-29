#!/usr/bin/env python3
import json, pathlib, re, shlex, sys

rels = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
rels = rels if isinstance(rels, list) else []

tc_u = tc_t = tc_n = ""
for r in rels:
    for a in (r.get("assets") or []):
        name = a.get("name", "")
        if re.match(r"^toolchain-llvm-18(\..*)?\.zip$", name) or (
            name.startswith("toolchain-") and name.endswith(".zip")
        ):
            tc_u, tc_t, tc_n = a.get("browser_download_url", ""), r.get("tag_name", ""), name

smp_u = smp_t = smp_n = ""
for r in rels:
    for a in (r.get("assets") or []):
        name = a.get("name", "")
        if (
            re.match(r"^samples-pkg-llvm-18(\..*)?\.zip$", name)
            or re.match(r"^samples-elf-llvm-18(\..*)?\.zip$", name)
            or (name.startswith("samples-") and name.endswith(".zip"))
        ):
            smp_u, smp_t, smp_n = a.get("browser_download_url", ""), r.get("tag_name", ""), name

for k, v in [
    ("TC_TAG", tc_t),
    ("TC_NAME", tc_n),
    ("TC_URL", tc_u),
    ("SMP_TAG", smp_t),
    ("SMP_NAME", smp_n),
    ("SMP_URL", smp_u),
]:
    print(f"{k}={shlex.quote(v)}")
