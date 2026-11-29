#!/usr/bin/env python3
import pathlib, shlex, sys

cfg_path = pathlib.Path(sys.argv[1])
mb_boot_parent = sys.argv[2]
mb_home_dir = sys.argv[3]

kv = {}
for raw_line in cfg_path.read_text(encoding="utf-8", errors="replace").splitlines():
    line = raw_line.strip()
    if not line or line.startswith(("#", ";", "[")):
        continue
    if "=" not in line:
        continue
    key, val = line.split("=", 1)
    key = key.strip().lower()
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        val = val[1:-1]
    if key and key not in kv:
        kv[key] = val

raw_id = kv.get("id", "")
app_name = kv.get("name", "")
content_id = kv.get("content_id", "")
bootargs = kv.get("bootargs", "")

if not raw_id:
    sys.exit(f"Error: id is missing in {cfg_path}")
if not app_name:
    sys.exit(f"Error: name is missing in {cfg_path}")

if len(raw_id) == 36:
    content_id = raw_id
    after_dash = raw_id.split("-", 1)[1]
    title_seg = after_dash.split("_", 1)[0]
    app_id = title_seg[:9]
else:
    app_id = raw_id
    if not content_id:
        content_id = f"IV0000-{app_id}_00-PS4LINUXMB000000"

if len(app_id) != 9:
    sys.exit(f"Error: Derived PS4 TITLE_ID must be 9 characters (got '{app_id}' from '{raw_id}')")

if len(content_id) != 36:
    sys.exit(f"Error: PS4 CONTENT_ID must be 36 characters (got '{content_id}', len={len(content_id)})")

pkg_install_dir = f"/user/app/{app_id}"

for k, v in [
    ("APP_ID", app_id),
    ("CONTENT_ID", content_id),
    ("APP_NAME", app_name),
    ("BOOTARGS", bootargs),
    ("PKG_INSTALL_DIR", pkg_install_dir),
    ("MB_BOOT_PARENT", mb_boot_parent),
    ("MB_HOME_DIR", mb_home_dir),
]:
    print(f"{k}={shlex.quote(v)}")

print(
    f"echo {shlex.quote(f'Config: id={app_id}, content_id={content_id}, name={app_name}, pkg_dir={pkg_install_dir}, boot_parent={mb_boot_parent}, home_dir={mb_home_dir}')}"
)
