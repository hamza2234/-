#!/usr/bin/env python3
"""Reference implementation of the proposed fixes, with local tests.

This is a Python model, not a rebuilt APK. It demonstrates the security
properties the Java patch should implement:
  - signed panel responses (reject unsigned/tampered)
  - no plaintext last_link (encrypted vault slot, cleared on logout)
  - empty resume code rejected/retained, never stored as ""
  - allowed_server_id enforced at use time
  - IPv6 leak guard required before start
"""
import base64
import hashlib
import hmac
import json
import os
import sys
import time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_config_test import alxp, decrypt_catalog, encrypt_catalog, load_arrays  # noqa: E402

AB, ABH = load_arrays()
SECRET = alxp(ABH)
CODE = "XR-FIX0-FIX0-FIX0"
DEVICE = "11111111-2222-3333-4444-555555555555"
PANEL_KEY = b"lab-panel-signing-key-32-bytes!!"
STORE_KEY = b"lab-vault-key-32-bytes-long!!!!!"
SERVER_ALLOWED = {
    "id": "srv-allowed",
    "name": "Allowed",
    "config": "vless://11111111-1111-1111-1111-111111111111@allowed.example:443?security=tls#Allowed",
}
SERVER_OTHER = {
    "id": "srv-other",
    "name": "Other",
    "config": "vless://22222222-2222-2222-2222-222222222222@other.example:443?security=tls#Other",
}
CATALOG = {"servers": [SERVER_ALLOWED, SERVER_OTHER], "proxies": [], "allowed_server_id": ""}


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def sign(payload, key=PANEL_KEY):
    body = dict(payload)
    body.pop("sig", None)
    body["sig"] = base64.b64encode(hmac.new(key, canonical(body), hashlib.sha256).digest()).decode()
    return body


def verify(payload, key=PANEL_KEY):
    body = dict(payload)
    sig = body.pop("sig", "")
    if not sig:
        return False
    expected = hmac.new(key, canonical(body), hashlib.sha256).digest()
    try:
        return hmac.compare_digest(base64.b64decode(sig), expected)
    except Exception:
        return False


class SecureStore:
    def __init__(self, key=STORE_KEY):
        self.key = key
        self.slot = None

    def put(self, link):
        iv = os.urandom(12)
        ct = AESGCM(self.key).encrypt(iv, link.encode(), b"last_link")
        self.slot = base64.b64encode(iv + ct).decode()

    def get(self):
        if not self.slot:
            return None
        raw = base64.b64decode(self.slot)
        return AESGCM(self.key).decrypt(raw[:12], raw[12:], b"last_link").decode()

    def clear(self):
        self.slot = None


class SecureFlow:
    def __init__(self, store=None):
        self.store = store or SecureStore()
        self.code = ""

    def accept(self, response, code, device_id, previous_code="", selected_id=None, ipv6_blocked=True):
        if not verify(response):
            return None, "UNSIGNED_OR_TAMPERED"
        if not response.get("ok"):
            return None, "REJECTED"
        if int(response.get("expires_at", 0)) <= int(time.time()):
            return None, "EXPIRED"
        if not ipv6_blocked:
            return None, "IPV6_NOT_BLOCKED"

        response_code = response.get("code", "")
        if response.get("action") == "resume" and not response_code:
            if not previous_code:
                return None, "EMPTY_RESUME_CODE"
            response_code = previous_code
        if not response_code:
            return None, "EMPTY_CODE"

        try:
            decrypted = decrypt_catalog(response["enc_catalog"], SECRET, response_code, device_id)
        except Exception:
            return None, "CATALOG_DECRYPT"

        servers = decrypted.get("servers") if isinstance(decrypted, dict) else None
        if not servers:
            return None, "NO_SERVERS"

        allowed = response.get("allowed_server_id", "") or decrypted.get("allowed_server_id", "")
        if allowed and selected_id and selected_id != allowed:
            return None, "SERVER_NOT_ALLOWED"
        selected = next((s for s in servers if s.get("id") == (selected_id or allowed)), None)
        if selected is None:
            selected = servers[0]

        self.store.put(selected["config"])
        self.code = response_code
        return selected, "OK"

    def start(self):
        return self.store.get()

    def logout(self):
        self.store.clear()
        self.code = ""


def main():
    tests = []
    blob = encrypt_catalog(CATALOG, SECRET, CODE, DEVICE)
    base = {"ok": True, "expires_at": int(time.time()) + 3600, "enc_catalog": blob, "code": CODE, "action": "activate"}

    # 1. signed response accepted; link is encrypted at rest
    flow = SecureFlow()
    sel, reason = flow.accept(sign(base), CODE, DEVICE)
    tests.append(("signed response accepted", reason == "OK" and sel["id"] == "srv-allowed"))
    tests.append(("no plaintext link at rest", "vless://" not in (flow.store.slot or "")))
    tests.append(("link recoverable", flow.start() == SERVER_ALLOWED["config"]))

    # 2. unsigned rejected
    _, reason = SecureFlow().accept(base, CODE, DEVICE)
    tests.append(("unsigned rejected", reason == "UNSIGNED_OR_TAMPERED"))

    # 3. tampered rejected
    tampered = sign(base)
    tampered["expires_at"] += 999
    _, reason = SecureFlow().accept(tampered, CODE, DEVICE)
    tests.append(("tampered rejected", reason == "UNSIGNED_OR_TAMPERED"))

    # 4. resume without code + previous code retained
    flow = SecureFlow()
    resume = {"ok": True, "expires_at": int(time.time()) + 3600, "enc_catalog": blob, "action": "resume"}
    sel, reason = flow.accept(sign(resume), "", DEVICE, previous_code=CODE)
    tests.append(("resume retains previous code", reason == "OK" and flow.code == CODE))

    # 5. resume without code and no previous code rejected
    _, reason = SecureFlow().accept(sign(resume), "", DEVICE, previous_code="")
    tests.append(("empty resume rejected", reason == "EMPTY_RESUME_CODE"))

    # 6. allowed_server_id enforced
    allowed = dict(base, allowed_server_id="srv-other")
    _, reason = SecureFlow().accept(sign(allowed), CODE, DEVICE, selected_id="srv-allowed")
    tests.append(("allowed_server_id enforced", reason == "SERVER_NOT_ALLOWED"))

    # 7. logout clears the link
    flow = SecureFlow()
    flow.accept(sign(base), CODE, DEVICE)
    flow.logout()
    tests.append(("logout clears link", flow.start() is None))

    # 8. IPv6 guard required
    _, reason = SecureFlow().accept(sign(base), CODE, DEVICE, ipv6_blocked=False)
    tests.append(("IPv6 guard required", reason == "IPV6_NOT_BLOCKED"))

    failed = 0
    print("Secure reference flow (local only)")
    for name, ok in tests:
        print(("PASS" if ok else "FAIL"), "-", name)
        failed += 0 if ok else 1
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
