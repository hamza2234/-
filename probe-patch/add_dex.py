#!/usr/bin/env python3
"""Add a compiled classes.dex as the next classesN.dex in an APK."""
import sys
import zipfile

src, dex, dst = sys.argv[1], sys.argv[2], sys.argv[3]
with zipfile.ZipFile(src) as zin:
    names = set(zin.namelist())
    index = 2
    while f"classes{index}.dex" in names:
        index += 1
    target = f"classes{index}.dex"
    with zipfile.ZipFile(dst, "w") as zout:
        for item in zin.infolist():
            zout.writestr(item, zin.read(item.filename))
        zout.write(dex, target)
    print("added", target)
