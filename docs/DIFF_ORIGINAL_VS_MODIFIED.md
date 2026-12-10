# Original vs modified APK — evidence-based diff

Files compared:

- Original: `app.apk`
- Modified test build: `miftah-v8.5-debug-test.apk`

## 1. File-level identity

| Item | Original | Modified |
|---|---|---|
| File size | 39,353,921 bytes | 40,692,895 bytes |
| SHA-256 | `852914b0f16d6fe72cdbaf8bf1b7e9f52710fcb47b035eadfd749dda99bb1dfc` | `d72b65d6e0a3e08ce60aa92ce0f0a439602f7d17bee4aa6192bd1cefd865bc9e` |
| ZIP entries | 726 | 729 |
| Package | `com.example.myempty.xray` | same |
| Version | `8.5` / `85` | same |
| minSdk / targetSdk | 29 / 34 | same |
| `debuggable` | false | false |

## 2. What is byte-identical

26 entries are byte-identical, including:

- all 5 native libraries:
  - `lib/arm64-v8a/libbadvpn.so`
  - `lib/arm64-v8a/libgojni.so`
  - `lib/arm64-v8a/libhev-socks5-tunnel.so`
  - `lib/arm64-v8a/libpsiphon.so`
  - `lib/arm64-v8a/libts.so`
- assets:
  - `assets/akr.ts`
  - `assets/certs.ts`
  - `assets/lcs.ts`
  - `assets/dexopt/baseline.prof`
  - `assets/dexopt/baseline.profm`
- 7 Kotlin builtins, `kotlin-tooling-metadata.json`, Google Play Services
  properties, and 5 original `META-INF` entries.

`assets/fp.bin` is absent from both APKs.

## 3. ZIP entry differences

| Class | Count |
|---|---:|
| identical bytes | 26 |
| same path, different bytes | 190 |
| added paths | 513 |
| removed paths | 510 |

The 190 changed paths are:

- `classes.dex`
- `AndroidManifest.xml`
- `resources.arsc`
- 187 `res/...` files

The 510 removed / 510 added `res/...` paths are not 510 deleted
resources. The original APK uses obfuscated resource file names
(`res/-1.xml`, `res/0M.xml`, ...). Apktool restored canonical names
(`res/color/...`, `res/drawable/...`, ...). The resource table has the same
4,480 resource IDs and names in both APKs.

The 3 added `META-INF` entries are signature files from the new signing.

## 4. Manifest

`aapt2 dump xmltree` output is identical after removing line-number
attributes: **0 semantic differences**. Same permissions, activities,
services, receivers, providers, `queries`, and exported flags.

## 5. Resource table

| Check | Original | Modified |
|---|---:|---:|
| `aapt2 dump resources` lines | 19,656 | 19,656 |
| resource entries | 4,480 | 4,480 |
| resource IDs/names | same | same |

The binary `resources.arsc` differs because Apktool/aapt2 recompiled it and
added `PUBLIC` flags. No resource was added or removed semantically.

## 6. DEX

| Check | Original | Modified |
|---|---:|---:|
| `classes.dex` bytes | 7,913,884 | 9,123,968 |
| class definitions | 3,032 | 3,032 |
| smali classes | 3,032 | 3,032 |
| smali methods | 24,423 | 24,423 |
| DEX string IDs | 19,721 | 19,714 |
| DEX method IDs | 29,025 | 29,024 |

Decoded-tree diff:

```text
Only in apktool_out: build
Files .../smali/a/zycr.smali and .../smali/a/zycr.smali differ
Files .../smali/com/example/myempty/xray/MiftahApp.smali and ... differ
```

Only two methods were changed.

### 6.1 `a.zycr.alg(Context)`

Original: 238 DEX instructions, normal security logic.

Modified:

```smali
.method public static alg(Landroid/content/Context;)Ljava/lang/String;
    .locals 0
    const/4 v0, 0x0
    return-object v0
.end method
```

Effect: the custom `zycr` security gate always returns `null` (no block).

### 6.2 `MiftahApp.onCreate()`

Original:

```smali
if-eqz v0, :cond_0
```

Modified:

```smali
goto :goto_1
```

Effect: the Talsec startup block is skipped. Talsec classes and native
library are still present but are not started by this path.

## 7. Signatures

| Check | Original | Modified |
|---|---|---|
| `apksigner verify` | passes | passes |
| v1 | false | false |
| v2 | **true** | false |
| v3 | false | **true** |
| certificate DN | `C=US, O=Android, CN=Android Debug` | `CN=Android Debug, O=Android, C=US` |
| certificate SHA-256 | `ca153fbe240b91c6305c0978f4aea196f83c8b14ce78f751207d649ae7c6ba5e` | `3c9f796d53d722cba44b21731550916429e1c792b0ed3f15b2d060d2877afac4` |

The original is debug-signed and its certificate matches `zycr`'s expected
signer. The modified APK is signed with a different debug key, so the
original `zycr.ah` would reject it; that is why `zycr.alg` was patched.

## 8. Security behavior

| Behavior | Original | Modified |
|---|---|---|
| `zycr.ah` signer check | active; expected `ca153fbe...`; matches | code present but not reached through `alg` |
| `zycr.alg` gate | active | returns `null` |
| `fh.aca` block path | can block | receives `null`, no block |
| Talsec startup | starts in `MiftahApp` | skipped |
| `fp.bin` per-file manifest | absent, so `acns` returns null | absent, same |
| `debuggable` check | active in `alg` | bypassed with `alg` |
| panel `signer_sha256` / `cert_der` | original cert `ca153fbe...` | new cert `3c9f...` |

## 9. What did not change

- Xray, Psiphon, badvpn, hev-socks5-tunnel, and Talsec native binaries.
- `assets/akr.ts`, `certs.ts`, `lcs.ts`.
- Subscription/config/storage code.
- Package name, version, minSdk, targetSdk, permissions, components.
- UI resource IDs and names.

## 10. Verified vs not verified

Verified statically:

- ZIP contents and hashes
- manifest equivalence
- resource ID/name equivalence
- DEX class/method counts
- only two smali methods changed
- APK signature validity
- `zipalign` success

Not verified:

- installation on a real device
- app launch
- activation against the panel
- VPN connection
- whether the panel pins the original signer

No claim is made that the modified APK works end-to-end; that requires a
device test.

## 11. Minimal-diff build

A second test APK preserves the original ZIP entries and replaces only
`classes.dex`:

```text
miftah-v8.5-debug-test-minimal.apk
SHA-256: 0acee9a7b8242e244da71ce943fa47a57c14a79370fc8224435035a2fa99f059
size:    40,623,832 bytes
```

Against the original:

| Class | Count |
|---|---:|
| identical bytes | 725 |
| same path, different bytes | 1 (`classes.dex`) |
| added paths | 3 (`META-INF` signature files) |
| removed paths | 0 |

This is the closest possible to "zero diff" while still applying the two
code patches and re-signing. All resources, `AndroidManifest.xml`,
`resources.arsc`, assets, and native libraries are byte-identical to the
original. The remaining differences are unavoidable: the patched DEX and
the new signature.

Download:

```text
https://work-1-iexpfqppdhaavgai.prod-runtime.all-hands.dev/miftah-v8.5-debug-test-minimal.apk
```

