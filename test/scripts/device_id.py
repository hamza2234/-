#!/usr/bin/env python3
"""Derive Miftah's device_id_stable from a known Android ID.

z2.alg():
  pref device_id_stable wins
  else raw = android_id + "|" + packageName
  if android_id is blank or 9774d56d682e549c: raw = "fallback:" + UUID
  device_id = SHA-256(raw).hex, formatted 8-4-4-4-12

Knowing android_id is not enough to decrypt a catalog; it only explains the
identifier the panel binds the code to.
"""
import hashlib
import re
import uuid

PACKAGE = "com.example.myempty.xray"


def derive(android_id, package=PACKAGE):
    if not android_id or android_id == "9774d56d682e549c":
        raw = "fallback:" + str(uuid.uuid4())
    else:
        raw = f"{android_id}|{package}"
    h = hashlib.sha256(raw.encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def derive_stable(android_id, pref, package=PACKAGE):
    if pref and pref.strip():
        return pref
    return derive(android_id, package)


def main():
    tests = []
    a = derive("abc123")
    tests.append(("format", bool(re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", a))))
    tests.append(("deterministic", a == derive("abc123")))
    tests.append(("package-bound", a != derive("abc123", "com.other.app")))
    tests.append(("stable pref wins", derive_stable("abc123", "pref-id") == "pref-id"))
    tests.append(("blank android_id uses fallback", derive("") != derive("")))
    tests.append(("9774d56d682e549c uses fallback", derive("9774d56d682e549c") != derive("9774d56d682e549c")))

    print("device_id derivation (local only)")
    print("example abc123 ->", a)
    for name, ok in tests:
        print(("PASS" if ok else "FAIL"), "-", name)
    print(f"\n{sum(1 for _, ok in tests if ok)}/{len(tests)} passed")
    return 0 if all(ok for _, ok in tests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
