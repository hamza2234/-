#!/usr/bin/env python3
"""Local mock of Miftah's /api.php for protocol testing only.

Binds 127.0.0.1:8081. Never point the real app or a real client at a
production panel with this; it is a lab double.
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_config_test import decrypt_catalog, encrypt_catalog, load_arrays, alxp  # noqa: E402

AB, ABH = load_arrays()
PANEL_URL = alxp(AB)
SECRET = alxp(ABH)

USED_NONCES = set()
TEST_CODE = "XR-TEST-TEST-TEST"
TEST_DEVICE = "lab-device-0001"
UNBOUND = False


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify(body, headers):
    required = ["action", "device_id", "fingerprint", "signer_sha256", "cert_der", "public_key"]
    missing = [k for k in required if not body.get(k)]
    if missing:
        return False, f"missing:{','.join(missing)}"
    action = body["action"]
    ts = headers.get("X-Req-Timestamp", "")
    nonce = headers.get("X-Req-Nonce", "")
    sig_b64 = headers.get("X-Req-Signature", "")
    if not ts.isdigit() or abs(time.time() - int(ts)) > 300:
        return False, "timestamp"
    if not nonce or nonce in USED_NONCES:
        return False, "nonce"
    USED_NONCES.add(nonce)
    if action == "resume":
        base2 = f"RESUME:{body['device_id']}|{body['fingerprint']}|{body['signer_sha256']}"
        base1 = f"RESUME:{body['device_id']}|{body['signer_sha256']}"
    else:
        base2 = f"{body.get('code','').strip().upper()}|{body['fingerprint']}|{body['signer_sha256']}"
        base1 = f"{body.get('code','').strip().upper()}|{body['signer_sha256']}"
    try:
        pub = serialization.load_der_public_key(base64.b64decode(body["public_key"]))
        verified = False
        for base in (base2, base1):
            signed = f"POST\n/api.php\n{ts}\n{nonce}\n{sha256_hex(base.encode())}"
            try:
                pub.verify(base64.b64decode(sig_b64), signed.encode(), padding.PKCS1v15(), hashes.SHA256())
                verified = True
                break
            except InvalidSignature:
                continue
        if not verified:
            return False, "signature"
    except (ValueError, TypeError):
        return False, "signature"
    if not UNBOUND:
        if action != "resume" and body.get("code", "").strip().upper() != TEST_CODE:
            return False, "code"
        if body["device_id"] != TEST_DEVICE:
            return False, "device"
    return True, "ok"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("[panel]", fmt % args)

    def _send(self, code, obj):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if self.path not in ("/api.php", "/api", "/api/", "/api/index.php"):
            return self._send(404, {"ok": False, "message": "not found"})
        length = int(self.headers.get("Content-Length", "0"))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            return self._send(400, {"ok": False, "message": "bad json"})
        print("[panel] path", self.path)
        print("[panel] headers", {k: v for k, v in self.headers.items() if k.startswith("X-Req-")})
        print("[panel] body", json.dumps(body, ensure_ascii=False)[:500])
        ok, reason = verify(body, self.headers)
        if not ok:
            return self._send(403, {"ok": False, "message": f"rejected:{reason}"})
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
        code = body.get("code") or TEST_CODE
        blob = encrypt_catalog(catalog, SECRET, code, body["device_id"])
        return self._send(200, {
            "ok": True,
            "expires_at": int(time.time()) + 3600,
            "enc_catalog": blob,
            "allowed_server_id": "",
            "udpgw": "",
        })


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--unbound", action="store_true", help="accept any code/device (lab only)")
    args = parser.parse_args()
    UNBOUND = args.unbound
    print("[panel] mock listening on http://127.0.0.1:8081")
    print("[panel] derived production URL for reference only:", PANEL_URL)
    print("[panel] test code:", TEST_CODE, "test device:", TEST_DEVICE)
    print("[panel] unbound mode:", UNBOUND)
    ThreadingHTTPServer(("127.0.0.1", 8081), Handler).serve_forever()
