# النسخة المعدّلة وملفاتها

| البند | القيمة |
|---|---|
| APK | `miftah-v8.5-signer-notalsec.apk` |
| SHA-256 | `ff4569158298a317b569dd7c7abff7fa010b5734c1ac57e570ca2c3761417b2c` |
| Package | `com.example.myempty.xray` |
| Version | `8.5` / `85` |
| Signer | debug `3c9f796d53d722cba44b21731550916429e1c792b0ed3f15b2d060d2877afac4` |

`files/` هو المحتوى الكامل للـAPK بعد فك الضغط:

```text
files/
  AndroidManifest.xml
  classes.dex
  resources.arsc
  assets/
  lib/arm64-v8a/
  res/
  META-INF/
  kotlin/
```

## ما تغيّر

- `classes.dex` فقط.
- الشهادة المتوقعة داخل `zycr` أصبحت شهادة الاختبار.
- بدء Talsec أصبح بلا أثر.
- الموارد وManifest والأصول والمكتبات native بقيت كما هي.
- إعادة التوقيع أضافت ملفات `META-INF` جديدة.

## ما لم يتغيّر

- package/version.
- `assets/` الأصلية.
- `lib/arm64-v8a/*.so`.
- `res/` و`resources.arsc`.
- `AndroidManifest.xml`.

## تنبيه

هذه نسخة اختبار، وليست نسخة إنتاج. اللوحة قد ترفضها لأن
`signer_sha256` و`cert_der` تغيّرا.
