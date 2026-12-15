# Miftah Probe

تطبيق Android صغير لاختبار سياسة التوقيع في لوحة Miftah.

## ما يعرضه

- `android_id`
- `device_id_stable` يُحسب تلقائياً من:
  `sha256(android_id + "|com.example.myempty.xray")`
- زر لنسخ `device_id_stable`.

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
2. `device_id_stable` يظهر تلقائياً من هاتفك.
3. اضغط أزرار `check`.
4. انسخ النتائج.

## تفسير النتائج

- `200 ok=true` = اللوحة قبلت الطلب.
- `403 Unauthorized device request` = الرفض من الجهاز/الكود قبل التوقيع.
- `403 signature` = رفض التوقيع.
