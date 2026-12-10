# آلية التشفير الكاملة — Miftah VPN

هذا المرجع يشرح كل تنسيقات التشفير في التطبيق، وكيف أتعامل مع أي ملف مشفّر.

## 1. الخلاصة السريعة

| الملف/القيمة | التشفير | المفتاح | قابل للفك بدون جهاز؟ |
|---|---|---|---|
| `no_backup/v/*.bin` | AES-256-GCM | `miftah_vault_v1` | لا |
| `activation_code_enc` | AES-256-GCM + Base64 | `xray_local_store_v2` | لا |
| `offline_license` | AES-256-GCM + Base64 | `xray_local_store_v2` | لا |
| `last_link` | لا يوجد | — | نعم، نص صريح |
| `config_enc` | قديم/غير مستخدم | — | غير معروف |
| `generated_json_enc` | قديم/غير مستخدم | — | غير معروف |
| `assets/lcs.ts` | JWT مشفّر A128CBC-HS256 | مفتاح Talsec | لا |
| `APK` | توقيع v2 | شهادة APK | التحقق فقط |

## 2. ملفات `no_backup/v/*.bin`

### الكتابة

```java
// a/pi0.java
Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
cipher.init(Cipher.ENCRYPT_MODE, am());

byte[] iv = cipher.getIV();
byte[] ct = cipher.doFinal(plain.getBytes(UTF_8));

byte[] out = new byte[1 + iv.length + ct.length];
out[0] = 1;
System.arraycopy(iv, 0, out, 1, iv.length);
System.arraycopy(ct, 0, out, 1 + iv.length, ct.length);
```

### التنسيق

```text
offset 0      : 0x01
offset 1..12  : 12-byte IV
offset 13..   : AES-GCM ciphertext + 16-byte tag
```

### المفتاح

```java
KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
ks.load(null);
SecretKey key = (SecretKey) ks.getKey("miftah_vault_v1", null);
```

- AES-256.
- GCM.
- `setRandomizedEncryptionRequired(true)`.
- غير قابل للتصدير.

### أسماء الملفات

```text
sha256("miftah-vault|" + slot) + ".bin"
```

| slot | filename |
|---|---|
| `connection_link` | `a6b41acb8570f9b528fd37280aed0c0f373a28fa6e64ae1cb59dd6f7b688acab.bin` |
| `generated_json` | `1cd1b36a696963247f8a7fee9d9ed90f1dd477615a9dfb5b315d2ee7c0d95f8a.bin` |
| `catalog_snapshot` | `b26dabac079b0480893eb497f4fa024e75228690ab7573968eff49d9467d8a69.bin` |

### الفك

```java
byte[] data = Files.readAllBytes(path);

Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
cipher.init(
    Cipher.DECRYPT_MODE,
    key,
    new GCMParameterSpec(128, data, 1, 12)
);

byte[] plain = cipher.doFinal(data, 13, data.length - 13);
```

### AAD

لا يوجد AAD:

```java
cipher.updateAAD(...) // غير مستخدم
```

## 3. `xray_local.xml`

المسار:

```text
/data/user/0/com.example.myempty.xray/shared_prefs/xray_local.xml
```

### `last_link`

نص صريح:

```xml
<string name="last_link">vless://...</string>
```

هذا هو الرابط الذي يستخدمه `XrayVpnService` عند إعادة التشغيل.

### `activation_code_enc`

```java
// a/z2.java
Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
cipher.init(Cipher.ENCRYPT_MODE, atun());
byte[] iv = cipher.getIV();
byte[] ct = cipher.doFinal(code.getBytes(UTF_8));
String value = Base64.encodeToString(iv + ct, Base64.NO_WRAP);
```

التنسيق:

```text
Base64( [12-byte IV] + [ciphertext + 16-byte tag] )
```

المفتاح:

```java
KeyStore.getInstance("AndroidKeyStore")
    .getKey("xray_local_store_v2", null)
```

الفك:

```java
byte[] b = Base64.decode(value, Base64.NO_WRAP);

Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
cipher.init(
    Cipher.DECRYPT_MODE,
    key,
    new GCMParameterSpec(128, b, 0, 12)
);

byte[] plain = cipher.doFinal(b, 12, b.length - 12);
```

### `offline_license`

نفس تنسيق `activation_code_enc`، ونفس المفتاح.

### `offline_license_mac`

ليس تشفيراً؛ HMAC للتحقق.

### `activation_code`

نسخة قديمة/احتياطية نصية. عند القراءة:

```java
z2.ar()
  -> إذا وجد activation_code_enc يفكها
  -> وإلا يقرأ activation_code وينقلها إلى النسخة المشفرة
```

### `config_enc` و`generated_json_enc`

قديمة. `z2.atir` يحذفهما ولا يكتبهما في هذه النسخة.

## 4. أي ملف يعود لأي نوع؟

### ملف `.bin` يبدأ بـ`01`

هذا Vault.

تحقق:

```python
data[0] == 1
iv = data[1:13]
ct = data[13:]
```

### ملف XML

هذا SharedPreferences.

### نص Base64 طوله >= 29 بايت بعد الفك

هذا `activation_code_enc` أو `offline_license`.

### ملف APK يبدأ بـ`PK`

هذا APK، وليس Vault.

### ملف يبدأ بـ`{"` أو `[`

JSON عادي، ليس مشفّراً.

## 5. لماذا الملف وحده لا يكفي؟

لأن:

```text
ciphertext + IV + tag  ≠  plaintext
```

تحتاج المفتاح:

```text
AndroidKeyStore key
```

والمفتاح:

- داخل TEE/StrongBox.
- مربوط بالتطبيق والجهاز والمستخدم.
- غير قابل للتصدير.
- لا يوجد في APK.
- لا يوجد في `xray_local.xml`.
- لا يمكن نسخه مع الملف.

## 6. طرق الفك العملي

### أ. إذا كان لديك المفتاح الخام

مثال اختبار فقط:

```bash
python3 InspectVault.py file.bin --key-hex 000102...1f
```

### ب. داخل التطبيق

تشغيل Java داخل عملية التطبيق:

```java
KeyStore ks = KeyStore.getInstance("AndroidKeyStore");
ks.load(null);
SecretKey key = (SecretKey) ks.getKey("miftah_vault_v1", null);
```

ثم `Cipher` كما فوق.

### ج. Frida — الأسهل

Hook قبل التشفير:

```text
a.pi0.amvb(Context, String slot, String plain)
```

أو عند الاستيراد:

```text
a.z2.atir(Context, String link, String json)
```

هذا يعطيك النص قبل أن يُشفّر.

### د. Hook `Cipher.doFinal`

يعطيك plaintext عند فك التشفير داخل التطبيق.

## 7. أدوات الفحص

### `tools/InspectVault.py`

- يتعرف على Vault.
- يطابق اسم الملف مع slot.
- يطبع IV وطول ciphertext/tag.
- يفك إذا أعطيته مفتاحاً خاماً.
- يقرأ `xray_local.xml`.
- يميز `last_link` و`activation_code_enc` و`config_enc`.

مثال:

```bash
python3 InspectVault.py /path/to/file.bin
python3 InspectVault.py /path/to/xray_local.xml --show
python3 InspectVault.py /path/to/file.bin --key-hex <64-hex>
```

### `tools/FindSigningKey.py`

للبحث عن `debug.keystore` الأصلي، وليس لفك التشفير.

## 8. ملاحظات مهمة

1. `connection_link` و`generated_json` يُكتبان مشفّرين، لكنني لم أجد قارئاً لهما في Java.
2. `last_link` هو المسار الفعلي لإعادة الاتصال، وهو **نص صريح**.
3. `catalog_snapshot` مشفّر ويُقرأ فعلاً في `z2.acns`.
4. `activation_code_enc` و`offline_license` مشفّران بمفتاح مختلف.
5. `allowBackup=false` و`no_backup` يمنعان النسخ الاحتياطي.
6. `run-as` لا يعمل لأن `debuggable=false`.
7. root يرى الملفات لكن لا يرى المفتاح.

## 9. ماذا أحتاج عند إعطائي ملفاً؟

أرسل:

- الملف أو أول 64 بايت hex.
- اسم الملف.
- المسار إن أمكن.

لا ترسل:

- كود التفعيل.
- `xray_local.xml` كاملاً إن كان يحتوي أسراراً.
- أي مفتاح خاص.

سأخبرك:

- نوع الملف.
- slot.
- IV.
- طول ciphertext.
- هل التنسيق صحيح.
- هل يمكن فكه بدون جهاز.
- الكود الدقيق للفك.

إذا كان الملف من `no_backup/v`، فبدون جهاز/مفتاح لن يظهر النص. هذا ليس نقصاً في الفهم؛ هذا تصميم AndroidKeyStore.

## 10. كود الاشتراك `XR-...` والاستعادة

هذا **ليس ملف كونفك**، بل **كود تفعيل/ترخيص**.

الصيغة:

```text
XR-XXXXXXXX-XXXXXXXX-XXXXXXXX
```

التطبيق لا يفك هذا الكود محلياً. فقط:

```java
trim()
toUpperCase()
```

ثم يرسله للوحة:

```text
POST /api.php
action=activate
code=XR-...
device_id=...
fingerprint=...
signer_sha256=...
cert_der=...
public_key=...
```

### ماذا يرجع الخادم؟

- `ok`
- `expires_at`
- `code`
- `enc_catalog`
- `servers`
- `proxies`
- `allowed_server_id`
- `udpgw`

### فك `enc_catalog`

`z2.ah`:

```text
Base64
  -> [12-byte IV]
  -> [16-byte tag]
  -> [ciphertext]
```

المفتاح:

```text
HMAC-SHA256(
  gj0.acns,
  code + "|" + device_id
)
```

ثم:

```text
AES-256-GCM
```

### بعد الفك

يبني `offline_license`:

```json
{
  "expires_at": ...,
  "code_hash": "...",
  "device_id": "...",
  "servers": [...],
  "proxies": [...],
  "allowed_server_id": "...",
  "udpgw": "..."
}
```

ويشفره بمفتاح:

```text
xray_local_store_v2
```

ويحفظ:

```text
offline_license
offline_license_mac
```

### لماذا الاستعادة تعمل بعد حذف التطبيق؟

لأن **الخادم هو المصدر**، وليس الملف المحلي.

هناك مساران:

#### 1. إعادة إدخال الكود

```text
LoginActivity -> z2.asw(code) -> z2.aslp("activate")
```

الخادم يتحقق من الكود، ويربطه بالجهاز، ويعيد الكتالوج.

#### 2. زر «أنا لدي اشتراك على هذا الجهاز»

```text
LoginActivity -> dw(5) -> z2.aslp("resume")
```

`resume` لا يرسل الكود. يرسل:

```text
device_id
fingerprint
signer_sha256
cert_der
public_key
```

الخادم يتعرف على الجهاز ويعيد الكود والكتالوج.

### متى تفشل الاستعادة؟

- تغيّر توقيع APK.
  - `signer_sha256` و`cert_der` يتغيران.
  - اللوحة قد ترفض.
- تغيّر الجهاز.
  - الكود مربوط بجهاز آخر.
- انتهاء الاشتراك.
- إلغاء الكود من اللوحة.
- نفاد الباقة.
- لا يوجد إنترنت أول مرة.
- حذف التطبيق ثم تثبيت نسخة معدلة.

### `allowBackup=false`

لذلك Android لا يستعيد:

- `activation_code_enc`
- `offline_license`
- `last_link`
- `connection_link`
- `generated_json`

بعد حذف التطبيق.

الاستعادة تكون من الخادم، وليس من نسخة محلية.

### الخلاصة

- `XR-...` = كود ترخيص.
- ليس ملف كونفك.
- التطبيق يخزنه مشفراً بعد التفعيل.
- بعد الحذف، أدخله مرة أخرى أو استخدم `resume`.
- `resume` يعتمد على بصمة الجهاز + توقيع APK.
- تعديل APK يغيّر التوقيع، وقد يمنع الاستعادة.
