#!/usr/bin/env python3
"""Local lab: reproduce Miftah's panel URL/secret derivation and enc_catalog crypto.

No network access. Uses the decompiled gj0.java arrays to derive the same
panel URL and HMAC secret the APK uses, then encrypts/decrypts a synthetic
catalog exactly like z2.ah()/z2.aqvd() do.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

GJ0 = "/workspace/apk-analysis/out/sources/a/gj0.java"


def load_arrays(path=GJ0):
    src = open(path, encoding="utf-8").read()
    ab = re.search(r"int\[\]\s+ab\s*=\s*\{([^}]*)\}", src)
    abh = re.search(r"int\[\]\s+abh\s*=\s*\{([^}]*)\}", src)
    if not ab or not abh:
        raise SystemExit("could not find gj0 arrays")
    parse = lambda m: [int(x.strip()) for x in m.group(1).split(",") if x.strip()]
    return parse(ab), parse(abh)


def alxp(i_arr):
    # gj0.alxp(): hex string decodes to "MIFTAH-CFG-V4|", then package suffix.
    prefix = bytes.fromhex("4d49465441482d4346472d56347c").decode()
    digest = hashlib.sha256((prefix + "com.example.myempty.xray").encode()).digest()
    out = bytearray()
    for i, value in enumerate(i_arr):
        d = digest[i % len(digest)]
        if d >= 128:
            d -= 256
        out.append((value ^ (d & 0x7FFFFFFF)) & 0xFF)
    return out.decode("utf-8")


def derive_key(secret, code, device_id):
    msg = f"{code.strip().upper()}|{device_id.strip().lower()}".encode()
    return hmac.new(secret.encode(), msg, hashlib.sha256).digest()


def encrypt_catalog(obj, secret, code, device_id):
    key = derive_key(secret, code, device_id)
    iv = os.urandom(12)
    ct_tag = AESGCM(key).encrypt(iv, json.dumps(obj, ensure_ascii=False).encode(), None)
    ct, tag = ct_tag[:-16], ct_tag[-16:]
    return base64.b64encode(iv + tag + ct).decode()


def decrypt_catalog(blob, secret, code, device_id):
    data = base64.b64decode(blob)
    iv, tag, ct = data[:12], data[12:28], data[28:]
    key = derive_key(secret, code, device_id)
    return json.loads(AESGCM(key).decrypt(iv, ct + tag, None).decode())


def main():
    ab, abh = load_arrays()
    panel_url = alxp(ab)
    secret = alxp(abh)

    print("[+] panel URL:", panel_url)
    print("[+] secret length:", len(secret))
    print("[+] secret sha256:", hashlib.sha256(secret.encode()).hexdigest()[:16], "...")
    assert panel_url.startswith("https://")
    assert len(secret) >= 32

    code = "XR-TEST-TEST-TEST"
    device_id = "lab-device-0001"
    catalog = {
        "servers": [
            {
                "id": "lab-1",
                "name": "Lab Server",
                "config": "vless://11111111-1111-1111-1111-111111111111@example.com:443"
                          "?encryption=none&security=tls&type=ws&path=%2Fws#Lab",
            }
        ],
        "proxies": [],
        "allowed_server_id": "",
        "udpgw": "",
    }

    blob = encrypt_catalog(catalog, secret, code, device_id)
    print("[+] synthetic enc_catalog (base64):", blob)
    recovered = decrypt_catalog(blob, secret, code, device_id)
    print("[+] decrypted catalog:")
    print(json.dumps(recovered, ensure_ascii=False, indent=2))

    wrong = decrypt_catalog  # keep linter quiet
    try:
        decrypt_catalog(blob, secret, code, "another-device")
    except Exception as exc:
        print("[+] wrong device_id fails:", type(exc).__name__)


if __name__ == "__main__":
    main()
