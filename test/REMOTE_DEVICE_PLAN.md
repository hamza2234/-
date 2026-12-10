# تشغيل التطبيق الأصلي على هاتف حقيقي

## الملف المطلوب تثبيته

```text
apk/original-we-test.apk
```

| البند | القيمة |
|---|---|
| Package | `com.example.myempty.xray` |
| Version | `8.5` / `85` |
| SHA-256 | `852914b0f16d6fe72cdbaf8bf1b7e9f52710fcb47b035eadfd749dda99bb1dfc` |
| التوقيع | debug الأصلي `ca153fbe240b91c6305c0978f4aea196f83c8b14ce78f751207d649ae7c6ba5e` |
| التعديل | لا يوجد |

هذا هو **التطبيق الأصلي الموقّع**، وليس نسخة `signer-notalsec`.

## المتطلبات

- هاتف/جهاز **arm64**.
- Android **10 أو أحدث**.
- غير rooted.
- اتصال إنترنت.
- كود تفعيل **تجريبي**، وليس كود الإنتاج.

## الطريقة 1: Samsung Remote Test Lab

1. افتح:

   https://developer.samsung.com/remote-test-lab

2. سجّل بحساب Samsung.
3. اختر جهاز Galaxy يعمل Android 10+.
4. احجز جلسة.
5. افتح Device Manager:

   ```text
   Right click on device frame
     -> Manage
     -> Application
     -> New
   ```

6. اختر:

   ```text
   apk/original-we-test.apk
   ```

7. اضغط:

   ```text
   Install
   ```

8. اضغط:

   ```text
   Start
   ```

9. راقب الشاشة.

## الطريقة 2: BrowserStack App Live

1. افتح:

   https://www.browserstack.com/app-live

2. سجّل.
3. اختر Android.
4. ارفع:

   ```text
   apk/original-we-test.apk
   ```

5. اختر جهاز Android 10+.
6. ثبّت وشغّل.

## الطريقة 3: AWS Device Farm

1. افتح:

   https://aws.amazon.com/device-farm/

2. أنشئ مشروعاً.
3. ارفع APK.
4. اختر جهاز Android 10+.
5. ابدأ Remote Access.

## الطريقة 4: ADB محلي

```bash
adb devices
adb install -r apk/original-we-test.apk
adb shell monkey -p com.example.myempty.xray -c android.intent.category.LAUNCHER 1
```

إذا ظهر:

```text
INSTALL_FAILED_UPDATE_INCOMPATIBLE
```

فهذا يعني أن نسخة أخرى من نفس الحزمة مثبتة. احذفها أولاً:

```bash
adb uninstall com.example.myempty.xray
```

**تحذير:** حذف التطبيق يمسح:

- `activation_code_enc`
- `offline_license`
- `last_link`
- `connection_link`
- `generated_json`

## مراقبة السجل

```bash
adb logcat -c
adb logcat -v threadtime | grep -Ei 'miftah|talsec|AndroidRuntime|xray|FATAL|SecurityBlock'
```

## ما يجب اختباره

| الاختبار | المتوقع |
|---|---|
| التثبيت | ينجح |
| فتح التطبيق | لا يظهر SecurityBlock على جهاز حقيقي غير rooted |
| شاشة الدخول | تظهر |
| إدخال كود تجريبي | يعمل حسب اللوحة |
| الكتالوج | يظهر |
| الاتصال | يحاول إنشاء VPN |
| لقطة الشاشة | تعمل |

## تحذيرات

1. لا تستخدم كود `XR-...` الحقيقي على جهاز سحابي مشترك.
2. التطبيق الأصلي موقّع بـdebug، لكنه صالح للتثبيت.
3. لا تستخدم نسخة `signer-notalsec` لاختبار اللوحة؛ استخدم الأصلية.
4. Talsec قد يمنع emulator/root/Frida، وليس هاتفاً حقيقياً نظيفاً.
5. VpnService قد لا يعمل على بعض بيئات السحابة.

## ماذا ترسل بعد الجلسة

- لقطة شاشة شاشة البداية.
- رسالة الخطأ إن وجدت.
- مخرجات `logcat` إن أمكن.
- هل ظهر SecurityBlock؟ وما نوعه؟
