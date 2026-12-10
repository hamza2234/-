# Build report — repackage attempt

## Answer

No original build toolchain was installed. I installed a minimal one and
rebuilt the APK from the decoded smali/resources:

- Temurin JDK `17.0.21.1`
- Apktool `2.11.1`
- Android build-tools `36` (`aapt2`, `zipalign`, `apksigner`)

This is a **repackage build**, not a build from the original Gradle project.
The original project files, `R.java`, signing key, and native build scripts
are not present.

## Commands

```bash
export JAVA_HOME=$PWD/tools/jdk
export PATH=$JAVA_HOME/bin:$PWD/tools/build-tools/android-16:$PATH

java -jar tools/apktool.jar d app.apk -o apktool_out -f
java -jar tools/apktool.jar b apktool_out -o rebuilt-unsigned.apk
zipalign -p -f 4 rebuilt-unsigned.apk rebuilt-aligned.apk
apksigner sign --ks debug.keystore --ks-pass pass:android \
  --key-pass pass:android --out rebuilt-signed-all.apk rebuilt-aligned.apk
```

## Results

| Check | Result |
|---|---|
| `apktool d` | exit 0 |
| `apktool b` | exit 0 |
| `zipalign` | exit 0 |
| `apksigner verify` | **Verifies** |
| package | `com.example.myempty.xray` |
| version | `8.5` / `85` |
| min / target | 29 / 34 |
| APK size | 39 MB |
| entries | 729 (original 726) |
| native libs | byte-identical SHA-256 |
| `assets/akr.ts`, `certs.ts`, `lcs.ts` | byte-identical SHA-256 |
| signer | new debug cert `3c9f796d...` |
| signature schemes | v3 true; v1/v2 reported false |

`classes.dex` differs in size/CRC because Apktool reassembled it from smali.
Resources were recompiled by `aapt2`; IDs and manifest semantics are preserved.

## What this build can and cannot do

Can:
- produce a structurally valid, signed APK with the same package/version
- preserve native libraries, assets, and smali behavior
- be used for static inspection or as a base for a patched test build

Cannot:
- reproduce the original signer (private key unavailable)
- pass the app's signer/integrity checks as-is
- be installed/tested here (no device/emulator/ADB)

## Integrity warning

- `zycr` expects signer `ca153fbe...`; this build has `3c9f796d...`.
- `assets/fp.bin` is absent.
- Talsec config uses `killOnBypass(true)`.
- A device run will likely hit `SecurityBlockActivity` unless the checks are
  patched or disabled for a test build.

## If you want a runnable test build

Options:

1. Patch `zycr`/`fh` in smali to skip signature/integrity rejection.
2. Disable/remove Talsec startup for the test build.
3. Use the real release signing key (only you have it) and restore `fp.bin`.

These change security behavior and must only be used on a build you own.

## Test build with integrity checks disabled

The user confirmed the original is a debug build. For a test APK that does
not immediately hit the custom signer check, `zycr.alg(Context)` was patched
to return `null`:

```smali
.method public static alg(Landroid/content/Context;)Ljava/lang/String;
    .locals 0
    const/4 v0, 0x0
    return-object v0
.end method
```

Output:

```text
miftah-v8.5-debug-test.apk
SHA-256: d72b65d6e0a3e08ce60aa92ce0f0a439602f7d17bee4aa6192bd1cefd865bc9e
size:    40,692,895 bytes
signer:   new debug cert 3c9f796d...
```

This disables the app's custom `zycr`/`fh` block path. `MiftahApp` was also
patched to skip the Talsec startup block for this test build. No device test
was possible here.

Download:

```text
https://work-1-iexpfqppdhaavgai.prod-runtime.all-hands.dev/miftah-v8.5-debug-test.apk
```

