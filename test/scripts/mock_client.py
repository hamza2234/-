#!/usr/bin/env python3
"""Local lab client that mimics z2.aqvd() against the mock panel only.

Safety: refuses any URL that is not localhost. It never contacts the
production panel.
"""
import argparse
import base64
import hashlib
import json
import logging
import os
import sys
import time
import urllib.error
import urllib.request

logging.disable(logging.CRITICAL)

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_config_test import decrypt_catalog, load_arrays, alxp  # noqa: E402

AB, ABH = load_arrays()
SECRET = alxp(ABH)
CERT_DER = None


def apk_cert_der(path="/workspace/apk-analysis/app.apk"):
    cache = "/workspace/apk-analysis/lab/apk_cert.der"
    if os.path.exists(cache):
        return open(cache, "rb").read()
    from androguard.core.apk import APK
    return APK(path).get_certificates_der_v2()[0]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build(device_id, code, fingerprint, cert_der, scheme=2, action="activate"):
    ts = str(int(time.time()))
    nonce = base64.b64encode(os.urandom(18)).decode()
    signer_sha = sha256_hex(cert_der)
    if action == "resume":
        base = f"RESUME:{device_id}"
    else:
        base = f"{code.strip().upper()}"
    if scheme == 2:
        base += f"|{fingerprint}|{signer_sha}"
    else:
        base += f"|{signer_sha}"
    signed = f"POST\n/api.php\n{ts}\n{nonce}\n{sha256_hex(base.encode())}"
    return ts, nonce, signed


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8081/api.php")
    p.add_argument("--code", default="XR-TEST-TEST-TEST")
    p.add_argument("--device-id", default="lab-device-0001")
    p.add_argument("--fingerprint", default=sha256_hex(b"lab-device-0001|fingerprint"))
    p.add_argument("--scheme", type=int, choices=(1, 2), default=2)
    p.add_argument("--action", choices=("activate", "resume"), default="activate")
    p.add_argument("--bad-signature", action="store_true")
    p.add_argument("--replay", action="store_true")
    args = p.parse_args()

    if not (args.url.startswith("http://127.0.0.1:") or args.url.startswith("http://localhost:")):
        raise SystemExit("lab client refuses non-localhost URL")

    cert_der = apk_cert_der()
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_der = key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    ts, nonce, signed = build(args.device_id, args.code, args.fingerprint, cert_der, args.scheme, args.action)
    sig = key.sign(signed.encode(), padding.PKCS1v15(), hashes.SHA256())
    if args.bad_signature:
        sig = bytes([sig[0] ^ 1]) + sig[1:]

    body = {
        "action": args.action,
        "code": "" if args.action == "resume" else args.code,
        "device_id": args.device_id,
        "fingerprint": args.fingerprint,
        "signer_sha256": sha256_hex(cert_der),
        "cert_der": base64.b64encode(cert_der).decode(),
        "public_key": base64.b64encode(pub_der).decode(),
        "device": {
            "fingerprint": args.fingerprint,
            "manufacturer": "Lab",
            "brand": "Lab",
            "model": "Lab",
            "device": "lab",
            "android_id": "lab",
            "rooted": False,
            "emulator": True,
            "hooked": False,
            "vpn": False,
        },
    }
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json",
        "X-Req-Timestamp": ts,
        "X-Req-Nonce": nonce,
        "X-Req-Signature": base64.b64encode(sig).decode(),
    }
    req = urllib.request.Request(args.url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read().decode()
            print("[client] HTTP", resp.status)
            print("[client] response", raw[:300])
            data = json.loads(raw)
            if data.get("ok") and data.get("enc_catalog"):
                print("[client] decrypted catalog:")
                print(json.dumps(decrypt_catalog(data["enc_catalog"], SECRET, args.code, args.device_id), ensure_ascii=False, indent=2))
            if args.replay:
                req2 = urllib.request.Request(args.url, data=json.dumps(body).encode(), headers=headers, method="POST")
                try:
                    urllib.request.urlopen(req2, timeout=5)
                except Exception as exc:
                    print("[client] replay rejected:", exc)
    except urllib.error.HTTPError as exc:
        print("[client] HTTP", exc.code, exc.read().decode()[:300])


if __name__ == "__main__":
    main()
