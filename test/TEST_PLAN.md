# Miftah — Test Plan

Legend: PASS = verified in this workspace; BLOCKED = needs arm64 device/panel; PLANNED = not run yet. No production panel requests are part of this plan.

## A. Static / lab tests (no device)

| ID | Test | Tool | Expected | Status |
|---|---|---|---|---|
| A1 | Derive panel URL and secret from `gj0` | `lab/lab_config_test.py` | URL starts `https://`, secret length 64 | PASS |
| A2 | Encrypt/decrypt synthetic `enc_catalog` | `lab/lab_config_test.py` | JSON recovered exactly | PASS |
| A3 | Wrong `device_id` fails decrypt | `lab/lab_config_test.py` | `InvalidTag` | PASS |
| A4 | Mock activation success (scheme 2) | `lab/mock_panel.py` + `mock_client.py --scheme 2` | HTTP 200, catalog decrypted | PASS |
| A4b | Mock activation success (scheme 1) | `mock_client.py --scheme 1` | HTTP 200, catalog decrypted | PASS |
| A4c | Scheme 1 bad signature | `mock_client.py --scheme 1 --bad-signature` | HTTP 403 `rejected:signature` | PASS |
| A4d | Endpoint fallback list | source review | `/api.php`, `/api`, `/api/`, `/api/index.php` | PASS |
| A5 | Bad signature rejected | `mock_client.py --bad-signature` | HTTP 403 `rejected:signature` | PASS |
| A6 | Wrong code rejected | `mock_client.py --code ...` | HTTP 403 `rejected:code` | PASS |
| A7 | Wrong device rejected | `mock_client.py --device-id ...` | HTTP 403 `rejected:device` | PASS |
| A8 | Nonce replay rejected | `mock_client.py --replay` | HTTP 403 | PASS |
| A9 | vless ws/tls accepted | `config_validator.py` | ok | PASS |
| A10 | vless reality without pbk rejected | `config_validator.py` | `REALITY يحتاج pbk` | PASS |
| A11 | vless kcp accepted | `config_validator.py` | `ok transport=kcp` | PASS |
| A11b | unknown transport rejected | `config_validator.py` | transport error | PASS |
| A12 | trojan grpc accepted | `config_validator.py` | ok | PASS |
| A13 | ss accepted | `config_validator.py` | ok | PASS |
| A14 | vmess ws accepted | `config_validator.py` | ok | PASS |
| A15 | vmess kcp rejected | `config_validator.py` | `نقل VMess kcp يحتاج JSON أصلي` | PASS |
| A16 | raw Xray JSON accepted | `config_validator.py` | ok | PASS |
| A17 | raw Psiphon JSON accepted | `config_validator.py` | ok | PASS |
| A18 | unknown JSON -> Psiphon fallback | `config_validator.py` | warn | PASS |
| A19 | `fp.bin` presence check | zip listing | absent in this APK | PASS |
| A20 | `socks://` rejected | `config_validator.py` | `نوع الكونفك غير معروف` | PASS |
| A21 | `https://` subscription URL rejected | `config_validator.py` | `نوع الكونفك غير معروف` | PASS |
| A22 | certificate SHA-256 check | androguard/openSSL | `ca153fbe...` | PASS |
| A23 | catalog response authentication | source review | no server signature; only AES-GCM with APK-derived key | PASS |
| A24 | logout/revoke cleanup | source review | vault/license keys removed; `last_link` remains | PASS |
| A25 | service-side license enforcement | source review | `START`/`RECONNECT`/null intent all reach `um`, which calls `z2.au`/`z2.aslp("check")`; no license bypass | PASS |
| A26 | debug signing certificate | `openssl x509` | subject `CN=Android Debug`; v2-only | PASS |
| A27 | `last_link` written before validation | source review | `START` writes `last_link` before `um` license check | PASS |
| A28 | resume response without `code` | source review | code becomes `""`; `code_hash=sha256("")` | PASS |
| A29 | unsigned response accepts plaintext catalog | source review | `ok=true` + future `expires_at` + `servers`/`proxies` accepted | PASS |
| A30 | IPv6 route/address | source review | absent; only `0.0.0.0/0` | PASS |
| A31 | `setBlocking`/`setUnderlyingNetworks` | source review | absent | PASS |
| A32 | DNS switch behavior | source review | `vpn_dns_cloudflare` never read by TUN builder | PASS |
| A33 | remote `allow_server` flag | source review | read but ignored; picker always shown | PASS |
| A34 | screen capture protection | source review | `DETECT_SCREEN_CAPTURE` unused; no `FLAG_SECURE` | PASS |
| A35 | remote blocklist prefix match | source review | `blocked_packages=["com"]` matches all `com.*`; app can block itself | PASS |

## B. Device tests (arm64 required)

| ID | Test | Preconditions | Steps | Expected | Status |
|---|---|---|---|---|---|
| B1 | Install & launch | arm64 device, unknown sources | install APK, launch | app opens; no immediate block | BLOCKED |
| B2 | Activate with test code | valid test code | enter code, activate | `offline_license` stored; catalog shown | BLOCKED |
| B3 | Connect Xray server | active license, server | tap connect | `last_link` written; VPN up | BLOCKED |
| B4 | Extract `last_link` | rooted test device or debug build | read `shared_prefs/xray_local.xml` | plaintext link present | BLOCKED |
| B5 | Reuse link externally | extracted link | import into another Xray client | connection works (server policy permitting) | BLOCKED |
| B6 | Copy `xray_local.xml` to second phone | two arm64 devices | copy prefs | license rejected (device_id/Keystore mismatch) | BLOCKED |
| B7 | Logout/revoke | active license | logout/revoke | license cleared; `last_link` still present | BLOCKED |
| B8 | Emulator detection | emulator | install/launch | `device.emulator=true` sent; Talsec may block | BLOCKED |
| B9 | Root detection | rooted device | launch with `block_root=true` | block screen `ROOT` | BLOCKED |
| B10 | Hook detection | Frida | attach and launch | block screen `HOOKED` | BLOCKED |
| B11 | Debuggable check | debuggable build | launch | block screen `DEBUGGABLE` | BLOCKED |
| B12 | Split tunneling | device with apps | check per-app bypass | no user-facing split tunnel found | BLOCKED |
| B13 | Crash report leak | device with share link in error | trigger crash/export report | vless/vmess/trojan/ss link is not redacted in `Downloads/MiftahVPN` | BLOCKED |
| B14 | Diagnostic log leak | device with share link in error | inspect `miftah_diagnostic_log` | vless/vmess/trojan/ss link is not redacted | BLOCKED |
| B15 | IPv6 leak | IPv6-capable network | connect, then `curl -6 https://ifconfig.co`; compare with VPN off | IPv6 should be blocked or routed; if it works, leak confirmed | BLOCKED |
| B16 | IPv6 DNS leak | IPv6-capable network | query AAAA through system resolver while VPN on | no direct IPv6 DNS outside tunnel | BLOCKED |
| B17 | Network transition leak | Wi-Fi <-> mobile | connect, switch network, capture traffic | no cleartext/outside-tunnel burst; `ub0` restarts engine | BLOCKED |
| B18 | Resume without code | mock panel | return `ok=true` + future `expires_at` without `code` | `activation_code_enc` becomes empty; license still validates | BLOCKED |
| B19 | Forged panel response | user CA / mock panel | return malicious `servers`/`proxies` with `ok=true` | app accepts and connects; no signature check | BLOCKED |
| B20 | Remote blocklist DoS | mock panel | return `blocked_packages=["com"]` | app blocks itself | BLOCKED |
| B21 | Screenshot activation code | any device | screenshot login/main activation screen | screenshot succeeds; no `FLAG_SECURE` | BLOCKED |
| B22 | Debug cert repackaging | debug keystore | re-sign a modified APK with the same debug key | `zycr`/Talsec accept if debug key matches | BLOCKED |

## C. Staging panel tests (only on a panel you own)

| ID | Test | Expected | Status |
|---|---|---|---|
| C1 | Valid signature + valid code | 200, `enc_catalog` | PLANNED |
| C2 | Invalid RSA signature | 403 `rejected:signature` | PLANNED |
| C3 | Replayed nonce | 403 | PLANNED |
| C4 | Timestamp outside window | 403 | PLANNED |
| C5 | Expired code | 403 with expiry message | PLANNED |
| C6 | Code bound to different device | 403 `مربوط بجهاز آخر` | PLANNED |
| C7 | Same code, new device | 403 or rebind according to policy | PLANNED |
| C8 | `allowed_server_id` enforcement | only allowed server returned | PLANNED |
| C9 | `udpgw` propagation | value stored in `psiphon/udp_gateway` | PLANNED |
| C10 | Rate limiting | 429/403 after threshold | PLANNED |
| C11 | Malformed JSON | 400 | PLANNED |
| C12 | Unknown action | 400/403 | PLANNED |

## D. Server / infrastructure tests

| ID | Test | Expected | Status |
|---|---|---|---|
| D1 | One UUID from two IPs | detect/alert/limit | PLANNED |
| D2 | Concurrent connection limit | enforce per plan | PLANNED |
| D3 | Traffic quota | enforce and report | PLANNED |
| D4 | UUID rotation | old UUID invalidated | PLANNED |
| D5 | Revocation propagation | app loses access within TTL | PLANNED |
| D6 | Panel TLS certificate | valid chain; consider pinning | PLANNED |

## E. Security regression tests after fixes

| ID | Test | Expected |
|---|---|---|
| E1 | `last_link` absent from prefs | not present or encrypted |
| E2 | Logout clears link | `last_link` removed |
| E3 | MITM with trusted CA | pinning rejects |
| E4 | Extract APK secret | no usable HMAC secret |
| E5 | Copy prefs to second device | license and link unusable |
| E6 | Tamper APK | signature/integrity check fails |
| E7 | Release-signed APK | no debug cert; expected hash updated |
| E8 | `fp.bin` shipped | per-file hashes verified |
| E9 | IPv6 blocked | no IPv6 leak |
| E10 | Panel response signature | forged response rejected |
| E11 | Resume empty code rejected | no empty-code license |
| E12 | Remote UI signed/allowlisted | no remote disabling of root/app checks |

## F. Test data

Synthetic samples used by `lab/config_validator.py`:
- vless ws/tls
- vless reality with/without `pbk`
- vless kcp (positive)
- vless unknown transport (negative)
- trojan grpc
- ss base64
- `socks://` (negative)
- `https://` subscription URL (negative)
- vmess ws
- vmess kcp (negative)
- raw Xray JSON
- raw Psiphon JSON
- unknown JSON

## G. Safety rules for the lab

- `lab/mock_client.py` refuses any URL that is not `localhost`/`127.0.0.1`.
- No production panel URL is used by the client.
- No real activation code is stored in the lab.
- The derived production URL is printed only for reference.

## H. Local no-device flow simulation

`lab/local_flow_sim.py` reimplements `z2.aqvd` / `z2.arc` / `z2.aera` with software crypto and no Android Keystore. It does not contact the panel and uses a synthetic code/device.

| ID | Test | Expected | Status |
|---|---|---|---|
| H1 | Normal activation decrypts synthetic `enc_catalog` | server list recovered | PASS |
| H2 | Resume with `code` returned | code stored, catalog decrypts | PASS |
| H3 | Resume without `code` | stored code becomes `""` | PASS |
| H4 | Empty-code license validation | accepted until `expires_at` | PASS |
| H5 | Plaintext `servers` without `enc_catalog` | accepted | PASS |
| H6 | Malformed `enc_catalog` + plaintext `servers` | falls back to plaintext | PASS |
| H7 | Wrong `device_id` | decrypt fails / no fallback | PASS |
| H8 | `allowed_server_id` filter | only allowed server selected | PASS |
| H9 | Logout cleanup | `last_link` retained; `offline_license` removed | PASS |
| H10 | Expired license | rejected | PASS |
| H11 | Wrong code hash | rejected | PASS |
| H12 | Scheme 1/2 mock request signatures | HTTP 200 + decrypt | PASS |
| H13 | Local decryptor self-test | synthetic `enc_catalog` decrypts | PASS |
| H14 | Unbound code on second device | simulated activation succeeds | PASS |
| H15 | Catalog bound to device A on device B | decrypt fails | PASS |
| H16 | Unbound synthetic code on new device (mock `--unbound`) | HTTP 200 + decrypt | PASS |

Run:
```bash
python3 lab/local_flow_sim.py
```
Result: **14/14 passed**.


## I. Staging protocol matrix

`lab/staging_harness.py` starts an in-process localhost panel and exercises every mode.

| ID | Mode | Expected | Status |
|---|---|---|---|
| I1 | normal activate | 200 + decrypt | PASS |
| I2 | resume with code | 200 + decrypt | PASS |
| I3 | resume without code | 200 + decrypt with empty code | PASS |
| I4 | plaintext servers | accepted | PASS |
| I5 | malformed catalog + plaintext | fallback | PASS |
| I6 | allowed_server_id | returned | PASS |
| I7 | udpgw | returned | PASS |
| I8 | expired | rejected locally | PASS |
| I9 | wrong code | decrypt fails | PASS |
| I10 | rebinding | second device 403, first device 200 | PASS |
| I11 | bad signature | 403 | PASS |
| I12 | replay | second request 403 | PASS |

Run:
```bash
python3 lab/staging_harness.py
```
Result: **12/12 passed**.

## J. Offline prefs/log inspector

`lab/prefs_inspector.py` parses `xray_local.xml` and scans extracted files.

| ID | Test | Expected | Status |
|---|---|---|---|
| J1 | plaintext `offline_license` | JSON parsed; servers listed | PASS |
| J2 | encrypted `offline_license` | reported as encrypted; no false decrypt | PASS |
| J3 | `last_link` extraction | vless link found | PASS |
| J4 | log scan | vless/vmess/trojan links found in `crash.log` | PASS |

Run:
```bash
python3 lab/prefs_inspector.py lab/fixtures/xray_local.xml
python3 lab/prefs_inspector.py lab/fixtures
```

## K. Secure reference / fix validation

`lab/secure_flow_ref.py` models the proposed fixes.

| ID | Test | Expected | Status |
|---|---|---|---|
| K1 | signed response | accepted | PASS |
| K2 | no plaintext link at rest | vault slot has no `vless://` | PASS |
| K3 | link recoverable | decrypts | PASS |
| K4 | unsigned response | rejected | PASS |
| K5 | tampered response | rejected | PASS |
| K6 | resume retains previous code | accepted; code not empty | PASS |
| K7 | empty resume | rejected | PASS |
| K8 | `allowed_server_id` | enforced | PASS |
| K9 | logout | link cleared | PASS |
| K10 | IPv6 guard | required | PASS |

Run:
```bash
python3 lab/secure_flow_ref.py
```
Result: **10/10 passed**.

See `lab/FIX_PLAN.md` for the Java patch targets.


## L. Exhaustive config hunt

`lab/config_hunt.py` scans APK text, binary blobs, base64 candidates, and JSON keys.

| Target | Links | Base64 JSON | Result |
|---|---|---|---|
| `app.apk` | 0 | 0 | NO_CONFIG |
| `out/` | 0 | 0 | NO_CONFIG |

Only `vless://`/`vmess://`/`trojan://`/`ss://`/`socks://` parser tokens appear in DEX and `libgojni.so`; no server entries.

Run:
```bash
python3 lab/config_hunt.py app.apk
python3 lab/config_hunt.py out
```

## M. Reach-the-result matrix

`lab/reach_result_matrix.py` checks every local method and reports the exact blocker.

| Method | Status |
|---|---|
| APK static scan | NO_CONFIG |
| Decompiled tree scan | NO_CONFIG |
| Panel URL/secret derivation | OK |
| Code-only decryption | IMPOSSIBLE (needs `device_id` + `enc_catalog`) |
| `xray_local.xml` / `last_link` | NEEDS_FILE |
| Captured `enc_catalog` | NEEDS_FILE |
| Captured `offline_license` | NEEDS_FILE |
| Device/emulator runtime | UNAVAILABLE |
| Debuggable clone | NEEDS_DEBUG_KEYSTORE+DEVICE |
| Android Keystore decrypt | IMPOSSIBLE_OFFLINE |
| Production panel activation | NOT_PERFORMED |
| Local staging panel | AVAILABLE |
| Unbound/rebind simulation | SIMULATED |
| Code brute force | IMPOSSIBLE (96 bits) |
| Log/crash scan | NEEDS_FILE |

Run:
```bash
python3 lab/reach_result_matrix.py
```

## N. Manifest and attack surface

Decoded with androguard (no Java/aapt needed).

| Item | Value |
|---|---|
| minSdk / targetSdk | 29 / 34 |
| debuggable | absent |
| allowBackup | false |
| usesCleartextTraffic | false |
| networkSecurityConfig | absent |
| XrayVpnService | exported, `BIND_VPN_SERVICE` |

`lab/intent_injection_sim.py` checks the exported service hypothesis: **6/6
passed**. `BIND_VPN_SERVICE` is a signature permission and blocks external
`startService`/`stopService`; there is no intent injection.

## O. Device ID derivation

`lab/device_id.py` reproduces `z2.alg()`:

- normal: `SHA-256(android_id + "|" + package)`, formatted 8-4-4-4-12
- blank / `9774d56d682e549c`: random `fallback:<UUID>`
- `device_id_stable` pref wins

Result: **6/6 passed**. `android_id` alone is enough to derive the normal
`device_id`, but not to decrypt `enc_catalog`.

## P. Legacy plaintext catalog

`lab/prefs_inspector.py` now reads `catalog_json` and `sub_pending_catalog`.

Fixture `lab/fixtures/xray_legacy_catalog.xml`:
- `catalog_json` parsed as plaintext JSON
- full `vless://` link extracted
- `last_link` extracted

This only works if an older install still has plaintext `catalog_json`;
current code migrates it to the `miftah_vault_v1` vault and removes the pref.

## Q. Deep dive

See `lab/DEEP_DIVE.md` for:
- panel endpoints/signing/response fields
- storage and Keystore map
- native library inventory
- Talsec and repackaging indicators
- negative findings
