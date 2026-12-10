#!/usr/bin/env python3
"""Decrypt a Miftah enc_catalog locally, with no network and no Android device.

Use only on your own subscription data. Inputs:
  --code       activation code (the same one the app used)
  --device-id  the exact device_id shown by the app / sent to the panel
  --catalog    base64 enc_catalog, or @path/to/file containing it

The APK-embedded HMAC secret is derived from the decompiled gj0 arrays.
This tool does not contact the panel and does not use Android Keystore.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_config_test import alxp, decrypt_catalog, encrypt_catalog, load_arrays  # noqa: E402

AB, ABH = load_arrays()
SECRET = alxp(ABH)


def read_catalog(value: str) -> str:
    if value.startswith("@"):
        return open(value[1:], encoding="utf-8").read().strip()
    return value.strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--code")
    p.add_argument("--device-id")
    p.add_argument("--catalog")
    p.add_argument("--json-out")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        code = "XR-LAB0-LAB0-LAB0"
        device = "11111111-2222-3333-4444-555555555555"
        sample = {
            "servers": [
                {
                    "id": "lab-1",
                    "name": "Lab",
                    "config": "vless://11111111-1111-1111-1111-111111111111@example.com:443?security=tls#Lab",
                }
            ],
            "proxies": [],
        }
        blob = encrypt_catalog(sample, SECRET, code, device)
        out = decrypt_catalog(blob, SECRET, code, device)
        assert out["servers"][0]["id"] == "lab-1"
        print("self-test PASS: synthetic enc_catalog decrypted")
        return 0

    if not (args.code and args.device_id and args.catalog):
        p.error("--code, --device-id and --catalog are required (or use --self-test)")

    blob = read_catalog(args.catalog)
    try:
        out = decrypt_catalog(blob, SECRET, args.code, args.device_id)
    except Exception as exc:
        print(f"decrypt failed: {type(exc).__name__}: {exc}")
        print("check: code uppercase, device_id exactly as sent, and enc_catalog not truncated")
        return 1

    text = json.dumps(out, ensure_ascii=False, indent=2)
    print(text)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"written: {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
