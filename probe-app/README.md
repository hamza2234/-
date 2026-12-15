# Miftah Probe

تطبيق Android صغير لاختبار سياسة التوقيع في لوحة Miftah.

## ما يعرضه

- `android_id`
- `device_id_stable` المحسوب من:
  `sha256(android_id + "|com.example.myempty.xray")`
- حقل اختياري لإدخال `device_id_stable` الحقيقي.

## ما ينفذه

فقط:

```text
check بدون توقيع
check بتوقيع الشهادة الأصلية
check بتوقيع شهادة اختبار جديدة
```

لا ينفذ `activate` ولا يخزن كود الاشتراك.

## البناء

البناء يتم في GitHub Actions فقط:

```text
Actions > build-miftah-probe > Run workflow
```

ثم نزّل:

```text
miftah-probe-debug
```

## الاستخدام

1. أدخل كود الاشتراك.
2. اترك `device_id_stable` فارغاً لاستخدام المحسوب، أو الصق القيمة الحقيقية.
3. اضغط أزرار `check`.
4. انسخ النتائج.

## تفسير النتائج

- `200 ok=true` = اللوحة قبلت الطلب.
- `403 Unauthorized device request` = الرفض من الجهاز/الكود قبل التوقيع.
- `403 signature` = رفض التوقيع.
