#!/usr/bin/env python3
import pathlib, re, sys

mf = pathlib.Path(sys.argv[1])
if not mf.is_file():
    sys.exit(0)

text = mf.read_text(encoding="utf-8", errors="replace")
text = re.sub(r"replace\s+[^\n]*[A-Za-z]:\\[^\n]*\n?", "", text)
text = re.sub(r"^\s*[^\n]*[A-Za-z]:\\[^\n]*\n?", "", text, flags=re.M)
mf.write_text(text, encoding="utf-8")
