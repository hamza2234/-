# نتائج الاختبار — Miftah VPN

- التاريخ: 2026-12-06
- البيئة: Linux container
- جهاز Android: غير متوفر
- محاكي: غير متوفر
- لوحة إنتاج: لم يتم الاتصال بها
- APK الأصلي: `apk/original-we-test.apk`
- APK المعدّل: `modified/miftah-v8.5-signer-notalsec.apk`

## 1. ما تم تشغيله فعلاً

| الأمر | النتيجة |
|---|---|
| `python3 test/scripts/local_flow_sim.py` | **14/14 PASS** |
| `python3 test/scripts/staging_harness.py` | **12/12 PASS** |
| `python3 test/scripts/secure_flow_ref.py` | **10/10 PASS** |
| `python3 test/scripts/lab_config_test.py` | **PASS** (A1–A3) |
| `python3 test/scripts/config_validator.py` | **PASS** — 15 حالة |
| `python3 test/scripts/prefs_inspector.py test/fixtures/xray_local.xml` | **PASS** (J1–J4) |

## 2. تغطية خطة الاختبار

### A. Static / lab

| ID | الحالة | الملاحظة |
|---|---|---|
| A1–A3 | PASS | `lab_config_test.py` |
| A4–A8 | PASS | staging harness / mock panel |
| A9–A21 | PASS | `config_validator.py` |
| A22 | PASS | شهادة الأصل `ca153fbe...` |
| A23–A35 | PASS | مراجعة المصدر |

### B. Device

| ID | الحالة |
|---|---|
| B1–B22 | **BLOCKED** — تحتاج جهاز arm64/root/ADB |

لم يتم الادعاء بأن اختبارات الجهاز نجحت.

### C. Staging panel

| ID | الحالة |
|---|---|
| C1–C12 | **PLANNED** — تحتاج لوحة تملكها |

### D. Server / infrastructure

| ID | الحالة |
|---|---|
| D1–D6 | **PLANNED** |

### E. Security regression

| ID | الحالة |
|---|---|
| E1–E12 | **PLANNED** — بعد الإصلاحات |

### H. Local flow

| ID | الحالة |
|---|---|
| H1–H16 | **PASS** — 14/14 |

### I. Staging protocol matrix

| ID | الحالة |
|---|---|
| I1–I12 | **PASS** — 12/12 |

### J. Offline prefs inspector

| ID | الحالة |
|---|---|
| J1–J4 | **PASS** |

### K. Secure reference

| ID | الحالة |
|---|---|
| K1–K10 | **PASS** — 10/10 |

## 3. أهم النتائج

1. `last_link` يُكتب **نصاً صريحاً** في `xray_local.xml`.
2. `connection_link` و`generated_json` مكتوبان ومشفّران، لكن لم يُعثر على قارئ لهما.
3. `offline_license` و`activation_code_enc` مشفّران بمفتاح `xray_local_store_v2`.
4. `miftah_vault_v1` يحمي `no_backup/v`.
5. `allowBackup=false`؛ لا استعادة محلية بعد حذف التطبيق.
6. `resume` يعيد الاشتراك على نفس الجهاز عبر البصمة + توقيع APK.
7. تعديل APK يغيّر `signer_sha256` و`cert_der`؛ اللوحة قد ترفض.
8. `enc_catalog` لا يحمل توقيع خادم؛ يعتمد على AES-GCM بمفتاح مشتق من الكود والجهاز.
9. `fp.bin` غير موجود في APK.
10. لا يوجد مفتاح توقيع خاص داخل APK.

## 4. القيود

- لا يمكن تشغيل APK على جهاز حقيقي هنا.
- لا يمكن اختبار Talsec/root/Frida/emulator.
- لا يمكن اختبار لوحة الإنتاج.
- لا يمكن اختبار استعادة `XR-...` على جهاز حقيقي.
- لا يمكن اختبار تسريب IPv6 أو تبديل الشبكة.

هذه الاختبارات تحتاج جهازاً ولوحة تملكهما.

## 5. إعادة التشغيل

```bash
python3 test/scripts/local_flow_sim.py
python3 test/scripts/staging_harness.py
python3 test/scripts/secure_flow_ref.py
python3 test/scripts/lab_config_test.py
python3 test/scripts/config_validator.py
python3 test/scripts/prefs_inspector.py test/fixtures/xray_local.xml
```

`staging_harness.py` و`mock_panel.py` لا يتصلان بأي لوحة إنتاج؛ localhost فقط.
