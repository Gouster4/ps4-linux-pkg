#!/usr/bin/env python3
import json, pathlib, shlex, sys

rels = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
rels = rels if isinstance(rels, list) else []
vram = sys.argv[2]

base_u = base_n = ""
v1402_u = v1402_n = ""
krn_u = krn_n = ""
baikal_krn_u = baikal_krn_n = ""
ini_u = ini_n = ""
bargs_u = bargs_n = ""
mesa_u = mesa_n = ""
fetched_names = []

def record_asset(name, url):
    if name and url and name not in fetched_names:
        fetched_names.append(name)

for r in rels:
    for a in (r.get("assets") or []):
        name = a.get("name", "")
        url = a.get("browser_download_url", "")
        low = name.lower()
        if not name or not url:
            continue
        if name.endswith(".bin"):
            if ("14.02" in name or "1402" in name) and not v1402_u:
                v1402_u, v1402_n = url, name
                record_asset(name, url)
            elif (f"-{vram}mb" in name or "2048mb" in name or name.startswith("linux-")) and not base_u:
                base_u, base_n = url, name
                record_asset(name, url)
        elif ("mesa" in low) and name.endswith(".tar.xz") and not mesa_u:
            mesa_u, mesa_n = url, name
            record_asset(name, url)
        elif ("baikal" in low) and ("bzimage" in low or "vmlinuz" in low or "kernel" in low) and not baikal_krn_u:
            baikal_krn_u, baikal_krn_n = url, name
            record_asset(name, url)
        elif ("bzimage" in low or "vmlinuz" in low) and not krn_u:
            krn_u, krn_n = url, name
            record_asset(name, url)
        elif ("initramfs" in low) and not ini_u:
            ini_u, ini_n = url, name
            record_asset(name, url)
        elif ("bootargs" in low) and not bargs_u:
            bargs_u, bargs_n = url, name
            record_asset(name, url)

for k, v in [
    ("MB_LDR_NAME", base_n),
    ("MB_LDR_URL", base_u),
    ("MB_1402_NAME", v1402_n),
    ("MB_1402_URL", v1402_u),
    ("MB_KRN_NAME", krn_n),
    ("MB_KRN_URL", krn_u),
    ("MB_BAIKAL_KRN_NAME", baikal_krn_n),
    ("MB_BAIKAL_KRN_URL", baikal_krn_u),
    ("MB_INI_NAME", ini_n),
    ("MB_INI_URL", ini_u),
    ("MB_BARGS_NAME", bargs_n),
    ("MB_BARGS_URL", bargs_u),
    ("MB_MESA_NAME", mesa_n),
    ("MB_MESA_URL", mesa_u),
    ("MB_FETCHED_ASSETS", "\n".join(fetched_names)),
]:
    print(f"{k}={shlex.quote(v)}")
