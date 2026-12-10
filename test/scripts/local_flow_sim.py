#!/usr/bin/env python3
"""Local, no-device simulation of Miftah's activation -> license -> last_link flow.

This does NOT contact the panel and does NOT use Android Keystore. It reimplements
the response-handling decisions from z2.aqvd / z2.arc / z2.aera with software
crypto so the branch logic can be tested in this workspace.

Run: python3 lab/local_flow_sim.py
"""
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_config_test import alxp, decrypt_catalog, encrypt_catalog, load_arrays  # noqa: E402

AB, ABH = load_arrays()
SECRET = alxp(ABH)

CODE = "XR-LAB0-LAB0-LAB0"
DEVICE = "11111111-2222-3333-4444-555555555555"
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


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def now() -> int:
    return int(time.time())


def handle_response(response, request_code, device_id, previous_license=None):
    """Mirror z2.aqvd's activate/servers/catalog/resume branch."""
    out = {"ok": False, "error": None, "stored_code": None, "decrypted": None}
    if not response.get("ok"):
        out["error"] = "rejected"
        return out
    expires_at = int(response.get("expires_at", 0))
    if expires_at <= now():
        out["error"] = "invalid_expiry"
        return out

    code = response.get("code", request_code)
    out["stored_code"] = code
    decrypted = None
    enc = response.get("enc_catalog", "")
    if enc:
        try:
            decrypted = decrypt_catalog(enc, SECRET, code, device_id)
        except Exception as exc:
            out["decrypt_error"] = type(exc).__name__
    out["decrypted"] = decrypted

    servers = None
    if decrypted and isinstance(decrypted.get("servers"), list):
        servers = decrypted["servers"]
    elif isinstance(response.get("servers"), list):
        servers = response["servers"]
    elif previous_license and isinstance(previous_license.get("servers"), list):
        servers = previous_license["servers"]

    proxies = None
    if decrypted and isinstance(decrypted.get("proxies"), list):
        proxies = decrypted["proxies"]
    elif isinstance(response.get("proxies"), list):
        proxies = response["proxies"]
    elif previous_license and isinstance(previous_license.get("proxies"), list):
        proxies = previous_license["proxies"]

    allowed = response.get("allowed_server_id", "")
    if allowed == "null":
        allowed = ""
    if not allowed and previous_license:
        allowed = previous_license.get("allowed_server_id", "")

    license_obj = {
        "expires_at": expires_at,
        "code_hash": sha256_hex(code.encode()),
        "device_id": device_id,
    }
    if servers is not None:
        license_obj["servers"] = servers
    if proxies is not None:
        license_obj["proxies"] = proxies
    license_obj["allowed_server_id"] = allowed
    udpgw = response.get("udpgw", "")
    if udpgw:
        license_obj["udpgw"] = udpgw
    out["license"] = license_obj
    out["ok"] = True
    return out


def validate_license(license_obj, code, device_id, now_ts=None):
    """Mirror z2.arc's offline checks (MAC is assumed valid here)."""
    if now_ts is None:
        now_ts = now()
    if license_obj.get("code_hash") != sha256_hex(code.encode()):
        return "CODE_HASH"
    if license_obj.get("device_id") != device_id:
        return "DEVICE"
    if now_ts >= int(license_obj.get("expires_at", 0)):
        return "EXPIRED"
    return "OK"


def select_server(license_obj, selected_id):
    servers = license_obj.get("servers", [])
    allowed = license_obj.get("allowed_server_id", "")
    if allowed:
        servers = [s for s in servers if s.get("id") == allowed]
    for s in servers:
        if s.get("id") == selected_id:
            return s
    return servers[0] if servers else None


def logout(license_obj, last_link):
    """Mirror z2.aera's key removal (last_link intentionally retained)."""
    removed = {
        "activation_code",
        "activation_code_enc",
        "offline_license",
        "offline_license_mac",
        "offline_last_seen",
        "config",
        "generated_json",
        "config_enc",
        "generated_json_enc",
        "selected_server_id",
        "selected_server",
        "catalog_json",
        "catalog_saved_at",
        "selected_proxy",
        "vpn_status",
    }
    retained = {"last_link": last_link, "device_id_stable": DEVICE, "vpn_should_run": True}
    return removed, retained


def main():
    catalog = {"servers": [SERVER_ALLOWED, SERVER_OTHER], "proxies": [], "allowed_server_id": ""}
    blob = encrypt_catalog(catalog, SECRET, CODE, DEVICE)

    tests = []

    # 1. Normal activation
    r = handle_response({"ok": True, "expires_at": now() + 3600, "enc_catalog": blob}, CODE, DEVICE)
    tests.append(("normal activation decrypts", r["ok"] and r["decrypted"]["servers"][0]["id"] == "srv-allowed"))

    # 2. Resume with code returned
    r2 = handle_response({"ok": True, "expires_at": now() + 3600, "enc_catalog": blob, "code": CODE}, "", DEVICE)
    tests.append(("resume with code works", r2["ok"] and r2["stored_code"] == CODE))

    # 3. Resume without code -> empty code, license accepted (bug)
    r3 = handle_response({"ok": True, "expires_at": now() + 3600, "enc_catalog": blob}, "", DEVICE)
    tests.append(("resume without code stores empty", r3["stored_code"] == ""))
    tests.append(("empty-code license validates", validate_license(r3["license"], "", DEVICE) == "OK"))

    # 4. Plaintext servers accepted without enc_catalog
    r4 = handle_response({"ok": True, "expires_at": now() + 3600, "servers": [SERVER_OTHER]}, CODE, DEVICE)
    tests.append(("plaintext servers accepted", r4["ok"] and r4["license"]["servers"][0]["id"] == "srv-other"))

    # 5. Malformed enc_catalog falls back to plaintext
    r5 = handle_response(
        {"ok": True, "expires_at": now() + 3600, "enc_catalog": "not-base64", "servers": [SERVER_OTHER]},
        CODE,
        DEVICE,
    )
    tests.append(("malformed catalog falls back", r5["ok"] and r5["license"]["servers"][0]["id"] == "srv-other"))

    # 6. Wrong device cannot decrypt and no plaintext fallback
    r6 = handle_response({"ok": True, "expires_at": now() + 3600, "enc_catalog": blob}, CODE, "wrong-device")
    tests.append(("wrong device fails", (not r6["ok"]) or r6["decrypted"] is None))

    # 7. allowed_server_id filter
    lic_allowed = dict(r["license"], allowed_server_id="srv-other")
    picked = select_server(lic_allowed, "srv-allowed")
    tests.append(("allowed_server_id filters", picked and picked["id"] == "srv-other"))

    # 8. last_link is not covered by license binding / cleanup
    last_link = SERVER_ALLOWED["config"]
    removed, retained = logout(r["license"], last_link)
    tests.append(("logout keeps last_link", retained.get("last_link") == last_link))
    tests.append(("logout removes offline_license", "offline_license" in removed))

    # 9. Expired license
    tests.append(("expired license rejected", validate_license(r["license"], CODE, DEVICE, now() + 7200) == "EXPIRED"))

    # 10. Code hash mismatch
    tests.append(("wrong code hash rejected", validate_license(r["license"], "XR-WRONG", DEVICE) == "CODE_HASH"))

    # 11. Unbound code: panel may issue a catalog encrypted to a second device
    device_b = "99999999-8888-7777-6666-555555555555"
    blob_b = encrypt_catalog(catalog, SECRET, CODE, device_b)
    r7 = handle_response({"ok": True, "expires_at": now() + 3600, "enc_catalog": blob_b}, CODE, device_b)
    tests.append(("unbound code activates on second device (simulated)", r7["ok"] and validate_license(r7["license"], CODE, device_b) == "OK"))

    # 12. Catalog encrypted to device A must not decrypt on device B
    r8 = handle_response({"ok": True, "expires_at": now() + 3600, "enc_catalog": blob}, CODE, device_b)
    tests.append(("catalog bound to device A fails on B", r8["decrypted"] is None))

    print("Local flow simulation (no device, no network)")
    print("code:", CODE, "device:", DEVICE)
    print("catalog servers:", [s["id"] for s in catalog["servers"]])
    print()
    failed = 0
    for name, ok in tests:
        print(("PASS" if ok else "FAIL"), "-", name)
        failed += 0 if ok else 1
    print()
    print(f"{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
