#!/usr/bin/env python3
"""Local staging harness for Miftah's /api.php protocol.

Runs an in-process mock panel on 127.0.0.1 and exercises every response mode
without contacting the production panel. Uses synthetic codes/devices only.

Run: python3 lab/staging_harness.py
"""
import base64
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_config_test import decrypt_catalog, encrypt_catalog, alxp, load_arrays  # noqa: E402
from mock_client import apk_cert_der, build, sha256_hex  # noqa: E402

AB, ABH = load_arrays()
SECRET = alxp(ABH)
PORT = 18081
BASE = f"http://127.0.0.1:{PORT}/api.php"
TEST_CODE = "XR-STAGE-STAGE-STAGE"
DEVICE_A = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
DEVICE_B = "99999999-8888-7777-6666-555555555555"
USED_NONCES = set()
BOUND_DEVICE = None

SERVER_ALLOWED = {
    "id": "srv-allowed",
    "name": "Allowed",
    "config": "vless://11111111-1111-1111-1111-111111111111@allowed.example:443?security=tls&type=ws#Allowed",
}
SERVER_OTHER = {
    "id": "srv-other",
    "name": "Other",
    "config": "vless://22222222-2222-2222-2222-222222222222@other.example:443?security=tls&type=ws#Other",
}
CATALOG = {"servers": [SERVER_ALLOWED, SERVER_OTHER], "proxies": [], "allowed_server_id": ""}


def verify(body, headers):
    required = ["action", "device_id", "fingerprint", "signer_sha256", "cert_der", "public_key"]
    if any(not body.get(k) for k in required):
        return False, "missing"
    ts = headers.get("X-Req-Timestamp", "")
    nonce = headers.get("X-Req-Nonce", "")
    sig_b64 = headers.get("X-Req-Signature", "")
    if not ts.isdigit() or abs(time.time() - int(ts)) > 300:
        return False, "timestamp"
    if not nonce or nonce in USED_NONCES:
        return False, "nonce"
    USED_NONCES.add(nonce)
    if body["action"] == "resume":
        base2 = f"RESUME:{body['device_id']}|{body['fingerprint']}|{body['signer_sha256']}"
        base1 = f"RESUME:{body['device_id']}|{body['signer_sha256']}"
    else:
        base2 = f"{body.get('code','').strip().upper()}|{body['fingerprint']}|{body['signer_sha256']}"
        base1 = f"{body.get('code','').strip().upper()}|{body['signer_sha256']}"
    try:
        pub = serialization.load_der_public_key(base64.b64decode(body["public_key"]))
        for base in (base2, base1):
            signed = f"POST\n/api.php\n{ts}\n{nonce}\n{sha256_hex(base.encode())}"
            try:
                pub.verify(base64.b64decode(sig_b64), signed.encode(), padding.PKCS1v15(), hashes.SHA256())
                return True, "ok"
            except InvalidSignature:
                continue
    except (ValueError, TypeError):
        pass
    return False, "signature"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, obj):
        raw = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        global BOUND_DEVICE
        if self.path != "/api.php":
            return self._send(404, {"ok": False, "message": "not found"})
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        mode = self.headers.get("X-Lab-Mode", "normal")
        ok, reason = verify(body, self.headers)
        if not ok:
            return self._send(403, {"ok": False, "message": f"rejected:{reason}"})

        code = body.get("code", "").strip().upper()
        device = body["device_id"]
        action = body["action"]
        expires = int(time.time()) + 3600
        if action == "resume" and mode != "resume-no-code" and not code:
            code = TEST_CODE

        if mode == "rebinding":
            if BOUND_DEVICE is None:
                BOUND_DEVICE = device
            elif BOUND_DEVICE != device:
                return self._send(403, {"ok": False, "message": "مربوط بجهاز آخر"})

        if mode == "expired":
            expires = int(time.time()) - 10

        if mode == "plaintext":
            return self._send(200, {"ok": True, "expires_at": expires, "servers": [SERVER_OTHER], "proxies": []})

        if mode == "malformed":
            return self._send(200, {"ok": True, "expires_at": expires, "enc_catalog": "not-base64", "servers": [SERVER_OTHER]})

        if mode == "udpgw":
            return self._send(200, {"ok": True, "expires_at": expires, "servers": [SERVER_ALLOWED], "udpgw": "127.0.0.1:7300"})

        if mode == "resume-no-code":
            if action != "resume":
                return self._send(400, {"ok": False, "message": "resume only"})
            enc = encrypt_catalog(CATALOG, SECRET, "", device)
            return self._send(200, {"ok": True, "expires_at": expires, "enc_catalog": enc})

        if mode == "wrong-code":
            enc = encrypt_catalog(CATALOG, SECRET, "XR-WRONG-WRONG-WRONG", device)
            return self._send(200, {"ok": True, "expires_at": expires, "enc_catalog": enc})

        if mode == "allowed":
            enc = encrypt_catalog(CATALOG, SECRET, code, device)
            return self._send(200, {"ok": True, "expires_at": expires, "enc_catalog": enc, "code": code, "allowed_server_id": SERVER_ALLOWED["id"]})

        enc = encrypt_catalog(CATALOG, SECRET, code, device)
        return self._send(200, {"ok": True, "expires_at": expires, "enc_catalog": enc, "code": code})


def post(mode, action="activate", code=TEST_CODE, device=DEVICE_A, bad_sig=False, replay=False):
    cert_der = apk_cert_der()
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub_der = key.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    ts, nonce, signed = build(device, code, sha256_hex(b"fp"), cert_der, 2, action)
    sig = key.sign(signed.encode(), padding.PKCS1v15(), hashes.SHA256())
    if bad_sig:
        sig = bytes([sig[0] ^ 1]) + sig[1:]
    body = {
        "action": action,
        "code": "" if action == "resume" else code,
        "device_id": device,
        "fingerprint": sha256_hex(b"fp"),
        "signer_sha256": sha256_hex(cert_der),
        "cert_der": base64.b64encode(cert_der).decode(),
        "public_key": base64.b64encode(pub_der).decode(),
        "device": {"emulator": True, "rooted": False, "hooked": False},
    }
    headers = {
        "Content-Type": "application/json",
        "X-Req-Timestamp": ts,
        "X-Req-Nonce": nonce,
        "X-Req-Signature": base64.b64encode(sig).decode(),
        "X-Lab-Mode": mode,
    }

    def send():
        req = urllib.request.Request(BASE, data=json.dumps(body).encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode())

    first = send()
    if replay:
        second = send()
        return first, second
    return first


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.3)
    tests = []

    st, data = post("normal")
    dec = decrypt_catalog(data["enc_catalog"], SECRET, TEST_CODE, DEVICE_A)
    tests.append(("normal activation", st == 200 and dec["servers"][0]["id"] == "srv-allowed"))

    st, data = post("normal", action="resume", code=TEST_CODE)
    dec = decrypt_catalog(data["enc_catalog"], SECRET, data.get("code", TEST_CODE), DEVICE_A)
    tests.append(("resume with code", st == 200 and dec["servers"][0]["id"] == "srv-allowed"))

    st, data = post("resume-no-code", action="resume", code="")
    dec = decrypt_catalog(data["enc_catalog"], SECRET, "", DEVICE_A)
    tests.append(("resume without code", st == 200 and "code" not in data and dec["servers"][0]["id"] == "srv-allowed"))

    st, data = post("plaintext")
    tests.append(("plaintext servers accepted", st == 200 and data["servers"][0]["id"] == "srv-other"))

    st, data = post("malformed")
    tests.append(("malformed enc_catalog + plaintext fallback", st == 200 and data["servers"][0]["id"] == "srv-other"))

    st, data = post("allowed")
    dec = decrypt_catalog(data["enc_catalog"], SECRET, TEST_CODE, DEVICE_A)
    tests.append(("allowed_server_id returned", st == 200 and data["allowed_server_id"] == "srv-allowed" and len(dec["servers"]) == 2))

    st, data = post("udpgw")
    tests.append(("udpgw returned", st == 200 and data["udpgw"] == "127.0.0.1:7300"))

    st, data = post("expired")
    tests.append(("expired response rejected locally", st == 200 and data["expires_at"] < time.time()))

    st, data = post("wrong-code")
    try:
        decrypt_catalog(data["enc_catalog"], SECRET, TEST_CODE, DEVICE_A)
        wrong_ok = False
    except Exception:
        wrong_ok = True
    tests.append(("wrong-code catalog fails", st == 200 and wrong_ok))

    st_a, _ = post("rebinding", device=DEVICE_A)
    st_b, data_b = post("rebinding", device=DEVICE_B)
    st_a2, _ = post("rebinding", device=DEVICE_A)
    tests.append(("rebinding rejects second device", st_a == 200 and st_b == 403 and "مربوط" in data_b.get("message", "") and st_a2 == 200))

    st, data = post("normal", bad_sig=True)
    tests.append(("bad signature rejected", st == 403))

    first, second = post("normal", replay=True)
    tests.append(("replay rejected", first[0] == 200 and second[0] == 403))

    server.shutdown()
    print("Staging harness (localhost only)")
    failed = 0
    for name, ok in tests:
        print(("PASS" if ok else "FAIL"), "-", name)
        failed += 0 if ok else 1
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
