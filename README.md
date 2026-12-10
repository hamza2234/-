# Miftah VPN — test artifacts

هذا المستودع يحتوي على **التطبيق الأصلي الذي نختبره**، ونسخة معدّلة للاختبار،
وملفات النسخة المعدّلة، ووثيقة الاختبار ونتائجه.

> **تنبيه:** النسخة المعدّلة ليست نسخة إنتاج. موقّعة بمفتاح debug، وقد ترفضها
> لوحة التفعيل لأن بصمة الشهادة تغيّرت. استخدمها فقط على جهاز تملكه.

## 1. الملفات الرئيسية

| الملف | الوصف | SHA-256 |
|---|---|---|
| `apk/original-we-test.apk` | **التطبيق الأصلي الذي نختبره**، بدون أي تعديل | `852914b0f16d6fe72cdbaf8bf1b7e9f52710fcb47b035eadfd749dda99bb1dfc` |
| `modified/miftah-v8.5-signer-notalsec.apk` | نسخة اختبار معدّلة | `ff4569158298a317b569dd7c7abff7fa010b5734c1ac57e570ca2c3761417b2c` |
| `modified/files/` | محتويات النسخة المعدّلة بعد فك APK | — |
| `test/TEST_PLAN.md` | خطة الاختبار الكاملة | — |
| `test/TEST_RESULTS.md` | نتائج ما تم تشغيله وما هو محجوب | — |
| `test/REMOTE_DEVICE_PLAN.md` | خطوات تثبيت التطبيق الأصلي على هاتف حقيقي | — |
| `docs/DIFF_ORIGINAL_VS_MODIFIED.md` | مقارنة الأصل بالمعدّل | — |

## 2. التطبيق الأصلي

- Package: `com.example.myempty.xray`
- Version: `8.5` / `85`
- النوع: debug build أصلي
- SHA-256: `852914b0f16d6fe72cdbaf8bf1b7e9f52710fcb47b035eadfd749dda99bb1dfc`
- لم يُعدّل، ولم يُعاد توقيعه.

## 3. النسخة المعدّلة

- نفس package/version.
- تغيير `classes.dex` فقط.
- الشهادة المتوقعة داخل `zycr` غُيّرت إلى شهادة الاختبار.
- بدء Talsec جُعل بلا أثر.
- موقّعة بمفتاح debug:
  - `CN=Android Debug, O=Android, C=US`
  - SHA-256: `3c9f796d53d722cba44b21731550916429e1c792b0ed3f15b2d060d2877afac4`
- `modified/files/` هو المحتوى الكامل للـAPK:
  - `classes.dex`
  - `AndroidManifest.xml`
  - `resources.arsc`
  - `res/`
  - `assets/`
  - `lib/`
  - `META-INF/`
  - `kotlin/`

## 4. نتائج الاختبار

تم تشغيل الاختبارات المحلية فقط. لا يوجد جهاز arm64 ولا لوحة إنتاج في هذه البيئة.

| المجموعة | النتيجة |
|---|---|
| `local_flow_sim.py` | 14/14 PASS |
| `staging_harness.py` | 12/12 PASS |
| `secure_flow_ref.py` | 10/10 PASS |
| `lab_config_test.py` | PASS (A1–A3) |
| `config_validator.py` | 15 حالات PASS |
| `prefs_inspector.py` | PASS (J1–J4) |
| اختبارات الجهاز B1–B22 | BLOCKED — تحتاج جهاز arm64 |
| اختبارات اللوحة C1–C12 | PLANNED — تحتاج لوحة تملكها |
| اختبارات البنية D1–D6 | PLANNED |

التفاصيل في `test/TEST_RESULTS.md`.

## 5. تشغيل الاختبارات

```bash
python3 test/scripts/local_flow_sim.py
python3 test/scripts/staging_harness.py
python3 test/scripts/secure_flow_ref.py
python3 test/scripts/lab_config_test.py
python3 test/scripts/config_validator.py
python3 test/scripts/prefs_inspector.py test/fixtures/xray_local.xml
# على جهاز متصل بـADB:
bash test/scripts/install_and_launch.sh apk/original-we-test.apk
bash test/scripts/collect_logcat.sh
```

`staging_harness.py` و`mock_panel.py` لا يتصلان بأي لوحة إنتاج. هما localhost فقط.

## 6. ملاحظات أمنية

- `last_link` يُكتب نصاً صريحاً في `xray_local.xml`.
- `connection_link` و`generated_json` مشفّران لكنهما مكتوبان فقط؛ لم يُعثر على قارئ لهما.
- `offline_license` و`activation_code_enc` مشفّران بمفتاح `xray_local_store_v2`.
- `miftah_vault_v1` يحمي ملفات `no_backup/v`.
- `allowBackup=false`.
- تعديل APK يغيّر `signer_sha256` و`cert_der`، وقد ترفض اللوحة التفعيل.
- كود `XR-...` هو كود ترخيص، وليس ملف كونفك.

## 7. الاستعادة بعد حذف التطبيق

- الخادم هو المصدر، وليس الملف المحلي.
- أعد إدخال `XR-...`، أو استخدم زر «أنا لدي اشتراك على هذا الجهاز».
- `resume` يعتمد على بصمة الجهاز + توقيع APK.
- حذف التطبيق يمسح `activation_code_enc` و`offline_license` و`last_link`.
- `allowBackup=false` يمنع الاستعادة المحلية.

## 8. النطاق

هذه مواد اختبار وتحليل. لا تُعدّ نسخة توزيع، ولا ترفعها إلى متجر،
ولا تستخدمها إلا على تطبيق/جهاز تملكهما.