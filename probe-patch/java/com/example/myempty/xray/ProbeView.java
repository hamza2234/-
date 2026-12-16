package com.example.myempty.xray;

import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.os.Build;
import android.provider.Settings;
import android.text.InputType;
import android.text.TextUtils;
import android.util.Base64;
import android.util.DisplayMetrics;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.InputStream;
import java.io.OutputStream;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.security.Signature;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import java.util.Locale;
import java.util.TimeZone;

public class ProbeView extends LinearLayout implements android.text.TextWatcher {
    private static final String DEFAULT_URL = "https://31aa.whofreebasics.org:8081/api.php";

    private EditText codeInput;
    private EditText urlInput;
    private EditText deviceView;
    private EditText usageInput;
    private EditText quotaInput;
    private EditText capInput;
    private TextView outputView;
    private TextView statusView;
    private TextView configView;
    private String mode = "all";

    private String androidId;
    private String deviceId;
    private String deviceSource;
    private volatile boolean codeCheckedOk = false;

    public ProbeView(Context context) {
        super(context);
        init();
    }

    public ProbeView(Context context, String mode) {
        super(context);
        this.mode = mode == null ? "all" : mode;
        init();
    }

    public ProbeView(Context context, android.util.AttributeSet attrs) {
        super(context, attrs);
        init();
    }

    public ProbeView(Context context, android.util.AttributeSet attrs, int defStyleAttr) {
        super(context, attrs, defStyleAttr);
        init();
    }

    @Override
    public void beforeTextChanged(CharSequence s, int start, int count, int after) {
    }

    @Override
    public void onTextChanged(CharSequence s, int start, int before, int count) {
        codeCheckedOk = false;
    }

    @Override
    public void afterTextChanged(android.text.Editable s) {
    }

    private void init() {
        try {
            initUnsafe();
        } catch (Throwable t) {
            setOrientation(VERTICAL);
            setPadding(dp(18), dp(18), dp(18), dp(28));
            setBackgroundColor(Color.rgb(5, 5, 7));
            TextView error = new TextView(getContext());
            error.setText("خطأ في واجهة الاختبار:\n" + android.util.Log.getStackTraceString(t));
            error.setTextSize(12);
            error.setTextColor(Color.rgb(255, 120, 120));
            error.setTextIsSelectable(true);
            error.setTextDirection(View.TEXT_DIRECTION_LTR);
            addView(error);
        }
    }

    private void initUnsafe() {
        setOrientation(VERTICAL);
        setPadding(dp(18), dp(18), dp(18), dp(28));
        setBackgroundColor(Color.rgb(5, 5, 7));

        androidId = Settings.Secure.getString(getContext().getContentResolver(), Settings.Secure.ANDROID_ID);
        if (androidId == null) androidId = "";
        deviceId = appString("alg");
        if (deviceId != null && !deviceId.trim().isEmpty()) {
            deviceSource = "z2.alg (نفس التطبيق)";
        } else {
            SharedPreferences sp = getContext().getSharedPreferences("xray_local", 0);
            String stored = sp.getString("device_id_stable", null);
            if (stored != null && !stored.trim().isEmpty()) {
                deviceId = stored.trim();
                deviceSource = "المخزن في التطبيق";
            } else {
                deviceId = deviceIdFromAndroidId(androidId);
                deviceSource = "محسوب من Android ID";
            }
        }

        LinearLayout root = this;
        boolean showTests = !"config".equals(mode);
        boolean showConfig = !"test".equals(mode);

        TextView title = new TextView(getContext());
        title.setText("config".equals(mode) ? "خيارات التكوين" : ("test".equals(mode) ? "اختبارات اللوحة" : "اختبار اللوحة"));
        title.setTextSize(24);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.rgb(245, 245, 245));
        root.addView(title);

        TextView sub = new TextView(getContext());
        sub.setText(showConfig ? "كل خيارات التكوين في مكان واحد." : "يعرض رد اللوحة الخام كما هو. انسخه وأرسله.");
        sub.setTextSize(13);
        sub.setTextColor(Color.rgb(161, 161, 170));
        sub.setPadding(0, dp(4), 0, dp(12));
        root.addView(sub);

        if (showTests) {
        TextView info = new TextView(getContext());
        info.setText("Android ID:\n" + androidId + "\n\n" +
                "device_id_stable (" + deviceSource + "):\n" + deviceId);
        info.setTextSize(13);
        info.setTextColor(Color.rgb(228, 228, 231));
        info.setTextIsSelectable(true);
        info.setTextDirection(View.TEXT_DIRECTION_LTR);
        info.setPadding(dp(12), dp(12), dp(12), dp(12));
        info.setBackgroundColor(Color.rgb(22, 22, 27));
        root.addView(info);

        addLabel(root, "device_id المستخدم في الطلب (يمكن تعديله)");
        deviceView = new EditText(getContext());
        deviceView.setText(deviceId);
        deviceView.setTextSize(13);
        deviceView.setTextColor(Color.rgb(52, 211, 153));
        deviceView.setInputType(InputType.TYPE_CLASS_TEXT);
        deviceView.setTextDirection(View.TEXT_DIRECTION_LTR);
        deviceView.setPadding(dp(12), dp(10), dp(12), dp(10));
        deviceView.setBackgroundColor(Color.rgb(22, 22, 27));
        deviceView.addTextChangedListener(this);
        root.addView(deviceView);

        addButton(root, "نسخ device_id_stable", this::copyDeviceId);

        addLabel(root, "كود الاشتراك");
        codeInput = addInput(root, "XR-...", InputType.TYPE_CLASS_TEXT);
        codeInput.setTextDirection(View.TEXT_DIRECTION_LTR);
        codeInput.addTextChangedListener(this);

        addLabel(root, "عنوان اللوحة");
        urlInput = addInput(root, DEFAULT_URL, InputType.TYPE_TEXT_VARIATION_URI);
        urlInput.setTextDirection(View.TEXT_DIRECTION_LTR);

        TextView warn = new TextView(getContext());
        warn.setText("الفحص اليدوي يرسل action=check، واللوحة غالباً ترفضه قبل التفعيل. التفعيل الحقيقي يحتاج تأكيداً وقد يربط الكود بالجهاز.");
        warn.setTextSize(12);
        warn.setTextColor(Color.rgb(255, 200, 120));
        warn.setPadding(0, dp(10), 0, dp(4));
        root.addView(warn);

        addButton(root, "فحص — توقيع scheme 1", () -> runCheck("check-s1"));
        addButton(root, "إرسال تفعيل حقيقي — scheme 1", () -> runCheck("activate-s1"));
        addButton(root, "فحص الترخيص المخزن — محلي (لا يستهلك)", () -> runCheck("app-check"));
        addButton(root, "استئناف الترخيص عبر التطبيق (resume)", () -> runCheck("app-resume"));
        addButton(root, "تفعيل عبر دالة التطبيق نفسها (يحتاج تأكيد)", () -> runCheck("app"));
        addButton(root, "نسخ آخر رد", this::copyOutput);
        }

        if (showConfig) {
        TextView configTitle = new TextView(getContext());
        configTitle.setText("التكوين");
        configTitle.setTextSize(16);
        configTitle.setTypeface(Typeface.DEFAULT_BOLD);
        configTitle.setTextColor(Color.rgb(245, 245, 245));
        configTitle.setPadding(0, dp(18), 0, dp(6));
        root.addView(configTitle);

        configView = new TextView(getContext());
        configView.setTextSize(12);
        configView.setTextColor(Color.rgb(228, 228, 231));
        configView.setTextIsSelectable(true);
        configView.setTypeface(Typeface.MONOSPACE);
        configView.setPadding(dp(12), dp(12), dp(12), dp(12));
        configView.setBackgroundColor(Color.rgb(22, 22, 27));
        configView.setText("اضغط «عرض التكوين» لعرض رابط السيرفر المختار.\n");
        root.addView(configView);

        addButton(root, "عرض التكوين", this::showConfig);
        addButton(root, "عرض Xray JSON الكامل", this::showXrayJson);
        addButton(root, "تشخيص اكتمال التكوين", this::showDiagnostics);
        addButton(root, "نسخ رابط التكوين", () -> copyConfig(false));
        addButton(root, "نسخ Xray JSON", () -> copyConfig(true));
        addButton(root, "نسخ تكوين نظيف (بدون proxyfb فارغ)", this::copyCleanConfig);
        addButton(root, "نسخ تكوين محمول (VLESS مباشر)", this::copyPortableConfig);
        addButton(root, "نسخ مشفر (AES-GCM)", this::copyEncryptedConfig);

        addLabel(root, "خيارات السقف");
        TextView autoHint = new TextView(getContext());
        autoHint.setText("اختر السقف. 2 GB أقل من رصيدك الحالي ولن ينقصه. 10 و20 يرفعان الرصيد مرة واحدة ثم يثبتانه.");
        autoHint.setTextSize(12);
        autoHint.setTextColor(Color.rgb(251, 191, 36));
        autoHint.setPadding(0, dp(8), 0, dp(4));
        root.addView(autoHint);

        addButton(root, "تلقائي — الرصيد الحالي", () -> setAutoTarget(0L));
        addButton(root, "السقف 2 GB", () -> setAutoTarget(2000000000L));
        addButton(root, "السقف 10 GB", () -> setAutoTarget(10000000000L));
        addButton(root, "السقف 20 GB", () -> setAutoTarget(20000000000L));
        addButton(root, "استعلام عن الرصيد", this::queryUsage);
        addButton(root, "نسخ المخرجات", this::copyOutput);
        }

        TextView resultTitle = new TextView(getContext());
        resultTitle.setText("النتائج");
        resultTitle.setTextSize(16);
        resultTitle.setTypeface(Typeface.DEFAULT_BOLD);
        resultTitle.setTextColor(Color.rgb(245, 245, 245));
        resultTitle.setPadding(0, dp(18), 0, dp(6));
        root.addView(resultTitle);

        statusView = new TextView(getContext());
        statusView.setTextSize(16);
        statusView.setTypeface(Typeface.DEFAULT_BOLD);
        statusView.setTextColor(Color.rgb(161, 161, 170));
        statusView.setPadding(dp(12), dp(12), dp(12), dp(12));
        statusView.setBackgroundColor(Color.rgb(22, 22, 27));
        statusView.setText("لم يتم الاختبار بعد");
        root.addView(statusView);

        outputView = new TextView(getContext());
        outputView.setTextSize(12);
        outputView.setTextColor(Color.rgb(228, 228, 231));
        outputView.setTextIsSelectable(true);
        outputView.setTypeface(Typeface.MONOSPACE);
        outputView.setPadding(dp(12), dp(12), dp(12), dp(12));
        outputView.setBackgroundColor(Color.rgb(22, 22, 27));
        outputView.setText("لم يتم إرسال أي طلب بعد.\n");
        root.addView(outputView);

    }

    private void addLabel(LinearLayout root, String text) {
        TextView label = new TextView(getContext());
        label.setText(text);
        label.setTextSize(13);
        label.setTextColor(Color.rgb(161, 161, 170));
        label.setPadding(0, dp(12), 0, dp(4));
        root.addView(label);
    }

    private EditText addInput(LinearLayout root, String hint, int inputType) {
        EditText input = new EditText(getContext());
        input.setHint(hint);
        input.setTextSize(13);
        input.setTextColor(Color.rgb(245, 245, 245));
        input.setHintTextColor(Color.rgb(113, 113, 122));
        input.setInputType(inputType);
        input.setSingleLine(true);
        input.setPadding(dp(10), dp(8), dp(10), dp(8));
        input.setBackgroundColor(Color.rgb(22, 22, 27));
        root.addView(input);
        return input;
    }

    private void addButton(LinearLayout root, String text, Runnable action) {
        Button button = new Button(getContext());
        button.setText(text);
        button.setAllCaps(false);
        button.setTextSize(14);
        boolean xrayJson = text.contains("Xray JSON");
        button.setTextColor(xrayJson ? Color.rgb(52, 211, 153) : Color.rgb(190, 190, 190));
        button.setBackgroundColor(xrayJson ? Color.rgb(18, 48, 38) : Color.rgb(52, 52, 52));
        button.setOnClickListener(v -> action.run());
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT);
        lp.topMargin = dp(8);
        root.addView(button, lp);
    }

    private void runCheck(String mode) {
        String code = codeInput.getText().toString().trim().toUpperCase(Locale.ROOT);
        if (code.isEmpty()) {
            Toast.makeText(getContext(), "أدخل كود الاشتراك أولاً", Toast.LENGTH_SHORT).show();
            return;
        }
        String url = urlInput.getText().toString().trim();
        if (url.isEmpty()) url = DEFAULT_URL;

        boolean isActivation = mode.startsWith("activate") || "app".equals(mode);
        if (isActivation && !codeCheckedOk) {
            new android.app.AlertDialog.Builder(getContext())
                    .setTitle("تفعيل حقيقي")
                    .setMessage("الفحص اليدوي لا يؤكد الكود لأن اللوحة ترفض action=check قبل التفعيل. "
                            + "هل تريد إرسال تفعيل حقيقي؟ قد يربط الكود بهذا الجهاز.")
                    .setPositiveButton("تفعيل", (d, w) -> send(mode))
                    .setNegativeButton("إلغاء", null)
                    .show();
            return;
        }
        send(mode);
    }

    private void send(String mode) {
        String code = codeInput.getText().toString().trim().toUpperCase(Locale.ROOT);
        String url = urlInput.getText().toString().trim();
        if (url.isEmpty()) url = DEFAULT_URL;

        final String finalUrl = url;
        final String finalCode = code;
        final String finalMode = mode;
        final String finalDevice = deviceView.getText().toString().trim();

        outputView.setText("=== " + labelForMode(mode) + " ===\nجارٍ الإرسال...\n");
        new Thread(() -> {
            String result = doCheck(finalMode, finalCode, finalDevice, finalUrl);
            if (finalMode.startsWith("check")) {
                codeCheckedOk = (result.contains("\"ok\":true") || result.contains("\"ok\": true"))
                        && !result.toLowerCase(Locale.ROOT).contains("\"valid\":false");
            }
            post(() -> {
                outputView.append(result + "\n");
                outputView.append("----------------------------------------\n");
            });
            if (("app".equals(finalMode) || "app-resume".equals(finalMode))
                    && (result.contains("\"ok\":true") || result.contains("\"ok\": true"))) {
                postDelayed(this::showConfig, 1500);
            }
        }).start();
    }

    private String labelForMode(String mode) {
        if ("no".equals(mode)) return "فحص الكود — بدون توقيع";
        if ("activate-no".equals(mode)) return "تفعيل حقيقي — بدون توقيع";
        if ("activate-s1".equals(mode)) return "تفعيل حقيقي — scheme 1";
        if ("activate-s2".equals(mode)) return "تفعيل حقيقي — scheme 2";
        if ("activate-orig-s1".equals(mode)) return "تفعيل بهوية APK الأصلية — scheme 1";
        if ("activate-orig-s2".equals(mode)) return "تفعيل بهوية APK الأصلية — scheme 2";
        if ("check-orig-s1".equals(mode)) return "فحص الكود بهوية أصلية — scheme 1";
        if ("check-orig-s2".equals(mode)) return "فحص الكود بهوية أصلية — scheme 2";
        if ("check-s1".equals(mode)) return "فحص — scheme 1";
        if ("app".equals(mode)) return "تفعيل عبر دالة التطبيق نفسها";
        if ("app-check".equals(mode)) return "فحص الترخيص المخزن — محلي";
        if ("app-resume".equals(mode)) return "استئناف الترخيص — resume";
        return "فحص — scheme 2";
    }

    private String doCheck(String mode, String code, String device, String url) {
        if ("app".equals(mode)) return appCall(code, "activate");
        if ("app-check".equals(mode)) return appCall(code, "check");
        if ("app-resume".equals(mode)) return appCall(code, "resume");
        try {
            boolean activate = mode.startsWith("activate");
            boolean noSign = "no".equals(mode) || "activate-no".equals(mode);
            boolean originalIdentity = mode.startsWith("activate-orig") || mode.startsWith("check-orig");
            int scheme = mode.endsWith("-s1") ? 1 : 2;
            if (!mode.endsWith("-s1") && !mode.endsWith("-s2")) {
                scheme = getContext().getSharedPreferences("xray_local", 0)
                        .getInt("panel_sign_scheme", 2);
            }
            String actualDevice = appString("alg");
            boolean appDevice = actualDevice != null && !actualDevice.isEmpty();
            if ((device == null || device.trim().isEmpty()) && appDevice) device = actualDevice;
            String signer = appString("atq");
            String fingerprint = appString("ak");
            boolean appFingerprint = fingerprint != null && !fingerprint.isEmpty();
            if (originalIdentity) {
                signer = "ca153fbe240b91c6305c0978f4aea196f83c8b14ce78f751207d649ae7c6ba5e";
            } else if (signer == null || signer.isEmpty()) {
                String asset = "original".equals(mode)
                        ? "probe_original_cert.der" : "probe_new_cert.der";
                signer = sha256Hex(readAsset(asset));
            }
            if (!appFingerprint) {
                fingerprint = sha256Hex((androidId + "|" + Build.FINGERPRINT).getBytes(StandardCharsets.UTF_8));
            }
            byte[] cert = appCertDer();
            boolean appCert = cert != null && cert.length > 0;
            if (originalIdentity) {
                cert = readAsset("probe_original_cert.der");
                appCert = true;
            } else if (!appCert) {
                cert = readAsset("probe_new_cert.der");
            }

            long ts = System.currentTimeMillis() / 1000L;
            byte[] nonceBytes = new byte[18];
            new SecureRandom().nextBytes(nonceBytes);
            String nonce = Base64.encodeToString(nonceBytes, Base64.NO_WRAP);

            String base = scheme == 1
                    ? code + "|" + signer
                    : code + "|" + fingerprint + "|" + signer;
            String message = "POST\n/api.php\n" + ts + "\n" + nonce + "\n"
                    + sha256Hex(base.getBytes(StandardCharsets.UTF_8));

            JSONObject body = new JSONObject();
            body.put("action", activate ? "activate" : "check");
            body.put("code", code);
            body.put("device_id", device);
            body.put("fingerprint", fingerprint);
            body.put("signer_sha256", signer);
            body.put("cert_der", Base64.encodeToString(cert, Base64.NO_WRAP));

            KeyPair kp = appKeyPair();
            boolean appKey = kp != null;
            if (!appKey) {
                KeyPairGenerator kpg = KeyPairGenerator.getInstance("RSA");
                kpg.initialize(2048);
                kp = kpg.generateKeyPair();
            }
            body.put("public_key", Base64.encodeToString(kp.getPublic().getEncoded(), Base64.NO_WRAP));
            JSONObject deviceJson = appDeviceJson();
            body.put("device", deviceJson != null ? deviceJson : buildDeviceJson(fingerprint));

            HttpURLConnection conn = (HttpURLConnection) new URL(url).openConnection();
            conn.setRequestMethod("POST");
            conn.setConnectTimeout(15000);
            conn.setReadTimeout(15000);
            conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            conn.setRequestProperty("Accept", "application/json");
            conn.setRequestProperty("X-Req-Timestamp", String.valueOf(ts));
            conn.setRequestProperty("X-Req-Nonce", nonce);

            if (!noSign) {
                Signature signature = Signature.getInstance("SHA256withRSA");
                signature.initSign(kp.getPrivate());
                signature.update(message.getBytes(StandardCharsets.UTF_8));
                conn.setRequestProperty("X-Req-Signature",
                        Base64.encodeToString(signature.sign(), Base64.NO_WRAP));
            }

            byte[] payload = body.toString().getBytes(StandardCharsets.UTF_8);
            try (OutputStream os = conn.getOutputStream()) {
                os.write(payload);
            }

            int status = conn.getResponseCode();
            InputStream stream = (status >= 200 && status < 300) ? conn.getInputStream() : conn.getErrorStream();
            String response = readAll(stream);
            conn.disconnect();

            if (response == null || response.isEmpty()) response = "<رد فارغ>";
            return "HTTP: " + status + "\n" +
                    "الرد الخام:\n" + response + "\n" +
                    "التفسير: " + interpret(status, response) + "\n" +
                    "sign_scheme: " + scheme + "\n" +
                    "app_device: " + appDevice + "\n" +
                    "app_fingerprint: " + appFingerprint + "\n" +
                    "app_cert_der: " + appCert + " (" + cert.length + " bytes)\n" +
                    "app_keypair: " + appKey + "\n" +
                    "identity: " + (originalIdentity ? "original APK" : "patched APK") + "\n" +
                    "signer_sha256: " + signer + "\n" +
                    "fingerprint: " + fingerprint + "\n" +
                    "device_id: " + device;
        } catch (Throwable e) {
            return "فشل الطلب: " + e.getClass().getSimpleName() + ": " + e.getMessage();
        }
    }

    private String appCall(String code, String action) {
        try {
            Class<?> z2 = Class.forName("a.z2");
            java.lang.reflect.Field lastBody = z2.getDeclaredField("lastBody");
            lastBody.setAccessible(true);
            lastBody.set(null, null);

            Method asw = z2.getMethod("asw", Context.class, String.class);
            asw.invoke(null, getContext(), code);

            Method aqv = z2.getMethod("aqv", Context.class, String.class, boolean.class, JSONObject.class);
            Object result = aqv.invoke(null, getContext(), action, false, null);
            String raw = (String) lastBody.get(null);
            if (raw == null || raw.isEmpty()) raw = "<لا يوجد رد خام>";
            return "HTTP: عبر aqv (" + action + ")\nالرد الخام:\n" + raw + "\nالنتيجة: " + result;
        } catch (Throwable t) {
            Throwable cause = t;
            if (t instanceof java.lang.reflect.InvocationTargetException && t.getCause() != null) {
                cause = t.getCause();
            }
            String raw = null;
            try {
                Class<?> z2 = Class.forName("a.z2");
                java.lang.reflect.Field lastBody = z2.getDeclaredField("lastBody");
                lastBody.setAccessible(true);
                raw = (String) lastBody.get(null);
            } catch (Throwable ignored) {
            }
            return "فشل عبر aqv (" + action + "): " + cause.getClass().getSimpleName() + ": " + cause.getMessage()
                    + "\nالرد الخام:\n" + (raw == null || raw.isEmpty() ? "<لا يوجد رد خام>" : raw);
        }
    }

    private KeyPair appKeyPair() {
        try {
            Class<?> z2 = Class.forName("a.z2");
            Method method = z2.getMethod("aoqi");
            Object value = method.invoke(null);
            return value instanceof KeyPair ? (KeyPair) value : null;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private String appString(String methodName) {
        try {
            Class<?> z2 = Class.forName("a.z2");
            Method method = z2.getMethod(methodName, Context.class);
            Object value = method.invoke(null, getContext());
            return value instanceof String ? (String) value : null;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private JSONObject appDeviceJson() {
        try {
            Class<?> z2 = Class.forName("a.z2");
            Method method = z2.getMethod("alxp", Context.class);
            Object value = method.invoke(null, getContext());
            return value instanceof JSONObject ? (JSONObject) value : null;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private byte[] appCertDer() {
        try {
            Class<?> jd0 = Class.forName("a.jd0");
            Method method = jd0.getMethod("ao", File.class);
            Object value = method.invoke(null, new File(getContext().getPackageCodePath()));
            return value instanceof byte[] ? (byte[]) value : null;
        } catch (Throwable ignored) {
            return null;
        }
    }

    private JSONObject buildDeviceJson(String fingerprint) throws Exception {
        JSONObject d = new JSONObject();
        DisplayMetrics dm = getResources().getDisplayMetrics();
        d.put("fingerprint", fingerprint);
        d.put("manufacturer", Build.MANUFACTURER);
        d.put("brand", Build.BRAND);
        d.put("model", Build.MODEL);
        d.put("device", Build.DEVICE);
        d.put("product", Build.PRODUCT);
        d.put("board", Build.BOARD);
        d.put("hardware", Build.HARDWARE);
        d.put("bootloader", Build.BOOTLOADER);
        d.put("abi", Build.SUPPORTED_ABIS.length > 0 ? Build.SUPPORTED_ABIS[0] : "");
        d.put("abi2", Build.SUPPORTED_ABIS.length > 1 ? Build.SUPPORTED_ABIS[1] : "");
        d.put("sdk", Build.VERSION.SDK_INT);
        d.put("release", Build.VERSION.RELEASE);
        d.put("security_patch", Build.VERSION.SECURITY_PATCH);
        d.put("build_id", Build.ID);
        d.put("build_tags", Build.TAGS);
        d.put("build_type", Build.TYPE);
        d.put("display", Build.DISPLAY);
        d.put("host", Build.HOST);
        d.put("username", Build.USER);
        d.put("serial", "");
        d.put("android_id", androidId);
        d.put("screen", dm.widthPixels + "x" + dm.heightPixels);
        d.put("density", dm.densityDpi);
        d.put("locale", Locale.getDefault().toString());
        d.put("timezone", TimeZone.getDefault().getID());
        d.put("app_version", "8.5");
        d.put("app_code", 85);
        d.put("installer", "");
        d.put("debuggable", false);
        d.put("rooted", false);
        d.put("emulator", false);
        d.put("hooked", false);
        d.put("vpn", false);
        d.put("ram_mb", 2048);
        d.put("cores", Runtime.getRuntime().availableProcessors());
        d.put("uptime_min", 0);
        d.put("selinux", "1");
        d.put("boot_id", "");
        d.put("kernel", System.getProperty("os.version", ""));
        d.put("cpu", TextUtils.join(",", Build.SUPPORTED_ABIS));
        d.put("network", "wifi");
        return d;
    }

    private String interpret(int status, String response) {
        String lower = response == null ? "" : response.toLowerCase(Locale.ROOT);
        if (status >= 200 && status < 300 && lower.contains("\"ok\":true")) {
            return "قبلت اللوحة الطلب.";
        }
        if (status == 403 && lower.contains("unauthorized device")) {
            return "رفض من طبقة مصادقة الطلب/الجهاز. ليس فحص كود. جرّب scheme 1 و scheme 2 بتوقيع الطلب.";
        }
        if (lower.contains("signature") || lower.contains("توقيع")) {
            return "رفض بسبب التوقيع.";
        }
        if (status == 403) return "رفض 403 — راجع الرسالة.";
        return "راجع الرد.";
    }

    private String deviceIdFromAndroidId(String id) {
        try {
            String hex = sha256Hex((id + "|" + getContext().getPackageName()).getBytes(StandardCharsets.UTF_8));
            return hex.substring(0, 8) + "-" + hex.substring(8, 12) + "-" +
                    hex.substring(12, 16) + "-" + hex.substring(16, 20) + "-" +
                    hex.substring(20, 32);
        } catch (Exception e) {
            return "";
        }
    }

    private byte[] readAsset(String name) throws Exception {
        try (InputStream in = getContext().getAssets().open(name)) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            return out.toByteArray();
        }
    }

    private String readAll(InputStream in) throws Exception {
        if (in == null) return "";
        try (InputStream is = in) {
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[4096];
            int n;
            while ((n = is.read(buf)) > 0) out.write(buf, 0, n);
            return out.toString("UTF-8");
        }
    }

    private String sha256Hex(byte[] data) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        byte[] digest = md.digest(data);
        StringBuilder sb = new StringBuilder(digest.length * 2);
        for (byte b : digest) sb.append(String.format(Locale.ROOT, "%02x", b));
        return sb.toString();
    }

    private String selectedConfig() {
        try {
            Context context = getContext();
            if ("com.example.myempty.xray.MainActivity".equals(context.getClass().getName())) {
                java.lang.reflect.Field field = context.getClass().getField("an");
                Object value = field.get(context);
                if (value instanceof String && !((String) value).trim().isEmpty()) {
                    return ((String) value).trim();
                }
            }
        } catch (Throwable ignored) {
        }
        SharedPreferences prefs = getContext().getSharedPreferences("xray_local", Context.MODE_PRIVATE);
        String link = prefs.getString("last_link", "");
        if (link == null) link = "";
        return link.trim();
    }

    private void showConfig() {
        String link = selectedConfig();
        if (link.isEmpty()) {
            configView.setText("لا يوجد تكوين محدد. اختر سيرفراً أولاً أو أعد استئناف الترخيص.\n");
            return;
        }
        configView.setText(link);
    }

    private void showXrayJson() {
        String link = selectedConfig();
        if (link.isEmpty()) {
            configView.setText("لا يوجد تكوين محدد. اختر سيرفراً وبروكسياً ثم اتصل أولاً.\n");
            return;
        }
        configView.setText(toXrayJson(link));
    }

    private void showDiagnostics() {
        SharedPreferences prefs = getContext().getSharedPreferences("xray_local", Context.MODE_PRIVATE);
        int selectedProxy = prefs.getInt("selected_proxy", 0);
        String runtime = prefs.getString("runtime_json", "");
        int proxyCount = -1;
        try {
            Field field = getContext().getClass().getField("aera");
            Object value = field.get(getContext());
            if (value instanceof JSONArray) proxyCount = ((JSONArray) value).length();
        } catch (Throwable ignored) {
        }
        String address = "";
        try {
            JSONObject json = new JSONObject(runtime);
            JSONArray outbounds = json.optJSONArray("outbounds");
            if (outbounds != null) {
                for (int i = 0; i < outbounds.length(); i++) {
                    JSONObject outbound = outbounds.optJSONObject(i);
                    if (outbound != null && "proxyfb".equals(outbound.optString("tag"))) {
                        JSONArray servers = outbound.optJSONObject("settings") == null
                                ? null : outbound.optJSONObject("settings").optJSONArray("servers");
                        if (servers != null && servers.length() > 0) {
                            address = servers.optJSONObject(0).optString("address", "");
                        }
                    }
                }
            }
        } catch (Throwable ignored) {
        }
        StringBuilder text = new StringBuilder();
        text.append("selected_proxy = ").append(selectedProxy).append('\n');
        text.append("aera.length = ").append(proxyCount).append('\n');
        text.append("proxyfb.address = ").append(address.isEmpty() ? "(فارغ)" : address).append('\n');
        text.append("runtime_json = ").append(runtime.isEmpty() ? "(غير موجود)" : runtime.length() + " حرف").append('\n');
        if (selectedProxy == 0) {
            text.append("\nالسبب: لم يتم اختيار بروكسي (بدون بروكسي = 0).\n");
        } else if (address.isEmpty()) {
            text.append("\nالبروكسي محدد لكن عنوانه فارغ في بيانات اللوحة.\n");
        } else {
            text.append("\nproxyfb مكتمل بالعنوان والمنفذ.\n");
        }
        configView.setText(text.toString());
    }

    private String cleanConfig(String raw) {
        try {
            JSONObject root = new JSONObject(raw);
            JSONArray outbounds = root.optJSONArray("outbounds");
            if (outbounds == null) return raw;
            JSONObject proxyfb = null;
            boolean empty = true;
            for (int i = 0; i < outbounds.length(); i++) {
                JSONObject outbound = outbounds.optJSONObject(i);
                if (outbound != null && "proxyfb".equals(outbound.optString("tag"))) {
                    proxyfb = outbound;
                    JSONArray servers = outbound.optJSONObject("settings") == null
                            ? null : outbound.optJSONObject("settings").optJSONArray("servers");
                    if (servers != null && servers.length() > 0) {
                        empty = servers.optJSONObject(0).optString("address", "").trim().isEmpty();
                    }
                }
            }
            if (proxyfb == null || !empty) return raw;
            for (int i = outbounds.length() - 1; i >= 0; i--) {
                JSONObject outbound = outbounds.optJSONObject(i);
                if (outbound != null && "proxyfb".equals(outbound.optString("tag"))) {
                    outbounds.remove(i);
                } else if (outbound != null && outbound.optJSONObject("streamSettings") != null) {
                    JSONObject sockopt = outbound.optJSONObject("streamSettings").optJSONObject("sockopt");
                    if (sockopt != null && "proxyfb".equals(sockopt.optString("dialerProxy"))) {
                        sockopt.remove("dialerProxy");
                    }
                }
            }
            return root.toString(2);
        } catch (Throwable ignored) {
            return raw;
        }
    }

    private void copyCleanConfig() {
        String link = selectedConfig();
        if (link.isEmpty()) {
            Toast.makeText(getContext(), "لا يوجد تكوين محدد", Toast.LENGTH_SHORT).show();
            return;
        }
        String raw = toXrayJson(link);
        copyText(cleanConfig(raw), "تكوين نظيف");
    }

    private String portableConfig(String raw) {
        try {
            JSONObject root = new JSONObject(raw);
            JSONArray inbounds = root.optJSONArray("inbounds");
            if (inbounds != null) {
                for (int i = inbounds.length() - 1; i >= 0; i--) {
                    JSONObject inbound = inbounds.optJSONObject(i);
                    if (inbound != null && "xray-app-socks".equals(inbound.optString("tag"))) {
                        inbounds.remove(i);
                    }
                }
            }
            JSONArray outbounds = root.optJSONArray("outbounds");
            if (outbounds != null) {
                for (int i = outbounds.length() - 1; i >= 0; i--) {
                    JSONObject outbound = outbounds.optJSONObject(i);
                    if (outbound == null) continue;
                    if ("proxyfb".equals(outbound.optString("tag"))) {
                        outbounds.remove(i);
                        continue;
                    }
                    JSONObject stream = outbound.optJSONObject("streamSettings");
                    if (stream == null) continue;
                    if ("raw".equals(stream.optString("network"))) {
                        stream.put("network", "tcp");
                    }
                    JSONObject sockopt = stream.optJSONObject("sockopt");
                    if (sockopt != null && "proxyfb".equals(sockopt.optString("dialerProxy"))) {
                        sockopt.remove("dialerProxy");
                    }
                }
            }
            return root.toString(2);
        } catch (Throwable ignored) {
            return raw;
        }
    }

    private void copyPortableConfig() {
        String link = selectedConfig();
        if (link.isEmpty()) {
            Toast.makeText(getContext(), "لا يوجد تكوين محدد", Toast.LENGTH_SHORT).show();
            return;
        }
        copyText(portableConfig(toXrayJson(link)), "تكوين محمول");
    }

    private void copyConfig(boolean json) {
        String link = selectedConfig();
        if (link.isEmpty()) {
            Toast.makeText(getContext(), "لا يوجد تكوين محدد", Toast.LENGTH_SHORT).show();
            return;
        }
        String text = json ? toXrayJson(link) : link;
        configView.setText(text);
        copyText(text, json ? "Xray JSON" : "VLESS/VMess");
    }

    private String toXrayJson(String link) {
        try {
            SharedPreferences prefs = getContext().getSharedPreferences("xray_local", Context.MODE_PRIVATE);
            String runtime = prefs.getString("runtime_json", "");
            if (runtime != null && runtime.trim().startsWith("{")) return runtime.trim();
            String saved = prefs.getString("last_json", "");
            if (saved != null && saved.trim().startsWith("{")) return saved.trim();
        } catch (Throwable ignored) {
        }
        try {
            JSONObject request = new JSONObject();
            request.put("apiVersion", 3);
            request.put("method", "convertShareLinksToXrayJson");
            JSONObject payload = new JSONObject();
            payload.put("text", link);
            request.put("payload", payload);
            Class<?> libXray = Class.forName("libXray.LibXray");
            Method invoke = libXray.getMethod("invoke", String.class);
            Object result = invoke.invoke(null, request.toString());
            return result == null ? "لا يوجد رد من LibXray" : result.toString();
        } catch (Throwable t) {
            return "تعذر تحويل الرابط إلى Xray JSON: " + t.getClass().getSimpleName() + ": " + t.getMessage();
        }
    }

    private void copyEncryptedConfig() {
        String link = selectedConfig();
        if (link.isEmpty()) {
            Toast.makeText(getContext(), "لا يوجد تكوين محدد", Toast.LENGTH_SHORT).show();
            return;
        }
        EditText password = new EditText(getContext());
        password.setHint("كلمة مرور التشفير");
        password.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_PASSWORD);
        new android.app.AlertDialog.Builder(getContext())
                .setTitle("نسخ التكوين مشفراً")
                .setMessage("أرسل النص المشفر وكلمة المرور بشكل منفصل.")
                .setView(password)
                .setPositiveButton("نسخ", (dialog, which) -> {
                    String pass = password.getText().toString();
                    if (pass.length() < 4) {
                        Toast.makeText(getContext(), "كلمة المرور قصيرة جداً", Toast.LENGTH_SHORT).show();
                        return;
                    }
                    try {
                        String encrypted = encryptConfig(link, pass);
                        configView.setText(encrypted);
                        copyText(encrypted, "Miftah Config");
                    } catch (Throwable t) {
                        Toast.makeText(getContext(), "فشل التشفير: " + t.getMessage(), Toast.LENGTH_LONG).show();
                    }
                })
                .setNegativeButton("إلغاء", null)
                .show();
    }

    private String encryptConfig(String plain, String password) throws Exception {
        byte[] key = MessageDigest.getInstance("SHA-256").digest(password.getBytes(StandardCharsets.UTF_8));
        byte[] iv = new byte[12];
        new SecureRandom().nextBytes(iv);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, new SecretKeySpec(key, "AES"), new GCMParameterSpec(128, iv));
        byte[] cipherText = cipher.doFinal(plain.getBytes(StandardCharsets.UTF_8));
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        out.write(iv);
        out.write(cipherText);
        return "MFT1:" + Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP);
    }

    private String gbText(long bytes) {
        return String.format(Locale.US, "%.2f", bytes / 1000000000.0d);
    }

    private String sizeText(long bytes) {
        if (Math.abs(bytes) >= 1000000000L) {
            return gbText(bytes) + " GB";
        }
        return String.format(Locale.US, "%.2f MB", bytes / 1000000.0d);
    }

    private void setStatus(String text, int color) {
        if (statusView == null) {
            return;
        }
        statusView.setText(text);
        statusView.setTextColor(color);
    }

    private void saveUsage() {
        double usedGb;
        double quotaGb;
        double capGb;
        try {
            usedGb = Double.parseDouble(usageInput.getText().toString().trim().replace(',', '.'));
            String quotaText = quotaInput.getText().toString().trim().replace(',', '.');
            quotaGb = quotaText.isEmpty() ? 0.0d : Double.parseDouble(quotaText);
            String capText = capInput.getText().toString().trim().replace(',', '.');
            capGb = capText.isEmpty() ? 0.0d : Double.parseDouble(capText);
        } catch (Throwable t) {
            Toast.makeText(getContext(), "أدخل رقماً صحيحاً بالجيجابايت", Toast.LENGTH_LONG).show();
            return;
        }
        if (Double.isNaN(usedGb) || Double.isInfinite(usedGb) || usedGb < 0
                || Double.isNaN(quotaGb) || Double.isInfinite(quotaGb) || quotaGb < 0
                || Double.isNaN(capGb) || Double.isInfinite(capGb) || capGb < 0) {
            Toast.makeText(getContext(), "الرقم غير صالح", Toast.LENGTH_LONG).show();
            return;
        }

        final long usedBytes = Math.round(usedGb * 1000000000.0d);
        final long quotaBytes = Math.round(quotaGb * 1000000000.0d);
        final long capBytes = Math.round(capGb * 1000000000.0d);
        final long expectedBytes = capBytes > 0 && usedBytes > capBytes ? capBytes : usedBytes;
        final Context ctx = getContext();
        final SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        final long beforeSync = prefs.getLong("usage_synced_at", 0L);
        final long priorUsed = prefs.getLong("usage_used_bytes", -1L);
        prefs.edit()
                .putLong("usage_used_bytes", expectedBytes)
                .putLong("usage_quota_bytes", quotaBytes)
                .putLong("usage_cap_bytes", capBytes)
                .putFloat("usage_percent", quotaBytes > 0 ? (float) ((expectedBytes * 100.0d) / quotaBytes) : 0.0f)
                .apply();

        outputView.setText("=== حفظ العداد ===\n"
                + "تم الحفظ محلياً: " + gbText(usedBytes) + " GB\n"
                + "إجمالي الباقة: " + gbText(quotaBytes) + " GB\n"
                + "جارٍ إرسال القيمة إلى اللوحة...\n");

        new Thread(() -> {
            String error = null;
            try {
                syncUsage(ctx, expectedBytes, priorUsed, capBytes);
            } catch (Throwable t) {
                error = t.getClass().getSimpleName() + ": " + t.getMessage();
            } finally {
                prefs.edit().remove("usage_override_bytes").apply();
            }

            final String failure = error;
            outputView.post(() -> {
                SharedPreferences after = ctx.getSharedPreferences("xray_local", 0);
                long serverQuota = after.getLong("usage_quota_bytes", -1L);
                long serverUsed = after.getLong("usage_used_bytes", -1L);
                long serverSynced = after.getLong("usage_synced_at", 0L);
                float percent = after.getFloat("usage_percent", 0.0f);
                long sentRaw = after.getLong("last_usage_raw", -1L);
                StringBuilder out = new StringBuilder();
                out.append("=== نتيجة حفظ العداد ===\n");
                out.append("القيمة المطلوبة: ").append(gbText(usedBytes)).append(" GB (")
                        .append(usedBytes).append(" bytes)\n");
                out.append("الحد الأقصى: ").append(gbText(capBytes)).append(" GB\n");
                out.append("القيمة المعتمدة: ").append(gbText(expectedBytes)).append(" GB (")
                        .append(expectedBytes).append(" bytes)\n");
                out.append("القيمة المرسلة فعلاً: ").append(sentRaw).append(" bytes (")
                        .append(sentRaw >= 0 ? gbText(sentRaw) : "?").append(" GB)\n");
                out.append("قيمة اللوحة quota_bytes: ").append(serverQuota).append("\n");
                out.append("قيمة اللوحة used_bytes: ").append(serverUsed).append("\n");
                out.append("قيمة اللوحة usage_percent: ").append(String.format(Locale.US, "%.2f", percent)).append("\n");
                out.append("وقت المزامنة: ").append(serverSynced).append("\n");
                if (failure != null) {
                    out.append("النتيجة: فشل الإرسال — ").append(failure).append("\n");
                } else if (serverSynced <= beforeSync) {
                    out.append("النتيجة: لم يتغير وقت المزامنة؛ الطلب لم يصل أو الرد فارغ.\n");
                } else if (serverUsed == expectedBytes) {
                    out.append("النتيجة: مطابق — السيرفر أعاد القيمة المعتمدة.\n");
                } else {
                    out.append("النتيجة: غير مطابق — السيرفر لم يطبق القيمة المعتمدة.\n");
                    long diff = serverUsed - expectedBytes;
                    out.append("الفرق: ").append(diff).append(" bytes (")
                            .append(gbText(Math.abs(diff))).append(" GB)\n");
                }
                outputView.setText(out.toString());
            });
        }).start();
    }

    private void sendUsage(Context ctx, long raw) throws Exception {
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        prefs.edit().putLong("usage_override_bytes", raw).apply();
        try {
            Class<?> kc0 = Class.forName("a.kc0");
            Method am = kc0.getMethod("am", Context.class);
            am.invoke(null, ctx);
        } finally {
            prefs.edit().remove("usage_override_bytes").apply();
        }
    }

    private void syncUsage(Context ctx, long desired, long priorUsed, long capBytes) throws Exception {
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        long base = priorUsed >= 0 ? priorUsed : prefs.getLong("usage_used_bytes", 0L);
        long panelTarget = capBytes > 0 ? Math.min(desired, capBytes) : desired;
        long delta = Math.max(0L, panelTarget - base);
        if (capBytes > 0) {
            delta = Math.min(delta, Math.max(0L, capBytes - base));
        }
        if (capBytes > 0) {
            prefs.edit()
                    .putLong("usage_cap_raw_bytes", delta)
                    .putBoolean("usage_report_disabled", true)
                    .apply();
        } else {
            prefs.edit()
                    .remove("usage_cap_raw_bytes")
                    .remove("usage_report_disabled")
                    .apply();
        }
        try {
            sendUsage(ctx, delta);
        } finally {
            if (capBytes > 0) {
                prefs.edit().putLong("usage_cap_raw_bytes", 0L).apply();
            }
        }
    }

    private void testPeriodicClamp() {
        Context ctx = getContext();
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        prefs.edit()
                .putLong("usage_cap_raw_bytes", 0L)
                .putBoolean("usage_report_disabled", true)
                .apply();
        prefs.edit().remove("usage_override_bytes").apply();
        setStatus("جارٍ اختبار منع الزيادة...", Color.rgb(251, 191, 36));
        outputView.setText("=== اختبار منع الزيادة ===\nجارٍ تشغيل نفس مسار المزامنة الدورية...\n");
        new Thread(() -> {
            long before = prefs.getLong("usage_used_bytes", -1L);
            long after = -1L;
            long actual = -1L;
            String error = null;
            try {
                Class<?> kc0 = Class.forName("a.kc0");
                Method am = kc0.getMethod("am", Context.class);
                am.invoke(null, ctx);
                after = prefs.getLong("usage_used_bytes", -1L);
                actual = prefs.getLong("last_usage_raw", -1L);
            } catch (Throwable t) {
                error = t.getClass().getSimpleName() + ": " + t.getMessage();
            }
            long finalBefore = before;
            long finalAfter = after;
            long finalActual = actual;
            String failure = error;
            outputView.post(() -> {
                StringBuilder out = new StringBuilder();
                out.append("=== اختبار منع الزيادة ===\n");
                out.append("الرصيد قبل: ").append(finalBefore >= 0 ? sizeText(finalBefore) : "غير معروف").append("\n");
                out.append("القيمة التي أرسلها التطبيق: ").append(finalActual >= 0 ? sizeText(finalActual) : "غير معروفة").append("\n");
                out.append("الرصيد بعد: ").append(finalAfter >= 0 ? sizeText(finalAfter) : "غير معروف").append("\n");
                if (failure != null) {
                    out.append("الحالة: فشل — ").append(failure).append("\n");
                    setStatus("فشل الاختبار — راجع التفاصيل", Color.rgb(248, 113, 113));
                } else if (finalActual == 0L && finalAfter == finalBefore) {
                    out.append("الحالة: ناجح — المزامنة الدورية أرسلت 0 ولم يتغير الرصيد.\n");
                    setStatus("ناجح — منع الزيادة يعمل", Color.rgb(52, 211, 153));
                } else {
                    out.append("الحالة: فشل — الرصيد تغيّر أو أُرسلت قيمة غير صفر.\n");
                    setStatus("فشل — القص لا يعمل", Color.rgb(248, 113, 113));
                }
                outputView.setText(out.toString());
            });
        }).start();
    }

    private void setAutoTarget(long targetBytes) {
        Context ctx = getContext();
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        setStatus("جارٍ ضبط السقف...", Color.rgb(251, 191, 36));
        outputView.setText("=== ضبط السقف ===\nجارٍ قراءة الرصيد الحالي...\n");
        new Thread(() -> {
            long before = -1L;
            long after = -1L;
            long target = targetBytes;
            long sent = 0L;
            long actual = -1L;
            String error = null;
            try {
                sendUsage(ctx, 0L);
                before = prefs.getLong("usage_used_bytes", -1L);
                if (before < 0) {
                    throw new IllegalStateException("تعذر قراءة رصيد السيرفر");
                }
                if (target <= 0) {
                    target = before;
                }
                prefs.edit()
                        .putBoolean("usage_auto_freeze", true)
                        .putLong("usage_auto_target_bytes", target)
                        .putLong("usage_cap_bytes", target)
                        .apply();
                sent = Math.max(0L, target - before);
                if (sent > 0) {
                    sendUsage(ctx, sent);
                    after = prefs.getLong("usage_used_bytes", -1L);
                    actual = prefs.getLong("last_usage_raw", -1L);
                } else {
                    after = before;
                    actual = 0L;
                }
            } catch (Throwable t) {
                error = t.getClass().getSimpleName() + ": " + t.getMessage();
            }
            long finalBefore = before;
            long finalAfter = after;
            long finalTarget = target;
            long finalSent = sent;
            long finalActual = actual;
            String failure = error;
            outputView.post(() -> {
                StringBuilder out = new StringBuilder();
                out.append("=== ضبط السقف ===\n");
                out.append("الرصيد قبل: ").append(finalBefore >= 0 ? sizeText(finalBefore) : "غير معروف").append("\n");
                out.append("السقف المطلوب: ").append(finalTarget > 0 ? sizeText(finalTarget) : "تلقائي").append("\n");
                out.append("الزيادة المرسلة: ").append(sizeText(finalSent)).append("\n");
                out.append("القيمة التي وصلت: ").append(finalActual >= 0 ? sizeText(finalActual) : "غير معروفة").append("\n");
                out.append("الرصيد بعد: ").append(finalAfter >= 0 ? sizeText(finalAfter) : "غير معروف").append("\n");
                if (failure != null) {
                    out.append("الحالة: فشل — ").append(failure).append("\n");
                    setStatus("فشل ضبط السقف — راجع التفاصيل", Color.rgb(248, 113, 113));
                } else if (finalBefore > finalTarget) {
                    out.append("الحالة: الهدف أقل من الرصيد الحالي؛ لا يمكن إنقاصه من التطبيق.\n");
                    out.append("سيُطبق الهدف تلقائياً إذا صفّر السيرفر الرصيد.\n");
                    setStatus("الهدف أقل من الرصيد — يحتاج تصفير السيرفر", Color.rgb(248, 113, 113));
                } else if (finalAfter == finalTarget && finalActual == finalSent) {
                    out.append("الحالة: ناجح — السقف مضبوط. المزامنة القادمة ترسل 0.\n");
                    setStatus("ناجح — السقف مضبوط تلقائياً", Color.rgb(52, 211, 153));
                } else {
                    out.append("الحالة: لم يضبط — راجع القيم.\n");
                    setStatus("لم يضبط — أعد المحاولة", Color.rgb(248, 113, 113));
                }
                outputView.setText(out.toString());
            });
        }).start();
    }

    private void lockAboveCurrent() {
        lockAboveCurrent(1000000L);
    }

    private void lockAboveCurrent10() {
        lockAboveCurrent(10000000L);
    }

    private void lockAboveCurrent(long step) {
        Context ctx = getContext();
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        setStatus("جارٍ تثبيت السقف...", Color.rgb(251, 191, 36));
        outputView.setText("=== تثبيت السقف فوق الرصيد الحالي ===\n"
                + "الزيادة المطلوبة: " + sizeText(step) + "\nجارٍ قراءة الرصيد...\n");
        new Thread(() -> {
            long before = -1L;
            long after = -1L;
            long cap = -1L;
            long sent = step;
            long actual = -1L;
            String error = null;
            try {
                sendUsage(ctx, 0L);
                before = prefs.getLong("usage_used_bytes", -1L);
                if (before < 0) {
                    throw new IllegalStateException("تعذر قراءة رصيد السيرفر");
                }
                cap = before + step;
                prefs.edit()
                        .putLong("usage_cap_bytes", cap)
                        .putLong("usage_cap_raw_bytes", sent)
                        .putBoolean("usage_report_disabled", true)
                        .apply();
                sendUsage(ctx, sent);
                after = prefs.getLong("usage_used_bytes", -1L);
                actual = prefs.getLong("last_usage_raw", -1L);
            } catch (Throwable t) {
                error = t.getClass().getSimpleName() + ": " + t.getMessage();
            } finally {
                prefs.edit().putLong("usage_cap_raw_bytes", 0L).apply();
            }
            long finalBefore = before;
            long finalAfter = after;
            long finalCap = cap;
            long finalSent = sent;
            long finalActual = actual;
            String failure = error;
            outputView.post(() -> {
                if (finalCap > 0) {
                    capInput.setText(gbText(finalCap));
                }
                StringBuilder out = new StringBuilder();
                out.append("=== تثبيت السقف فوق الرصيد الحالي ===\n");
                out.append("الرصيد قبل: ").append(finalBefore >= 0 ? sizeText(finalBefore) : "غير معروف").append("\n");
                out.append("السقف الجديد: ").append(finalCap > 0 ? sizeText(finalCap) : "غير معروف").append("\n");
                out.append("الزيادة المطلوبة: ").append(sizeText(finalSent)).append("\n");
                out.append("القيمة التي وصلت فعلاً: ").append(finalActual >= 0 ? sizeText(finalActual) : "غير معروفة").append("\n");
                out.append("الرصيد بعد: ").append(finalAfter >= 0 ? sizeText(finalAfter) : "غير معروف").append("\n");
                if (failure != null) {
                    out.append("الحالة: فشل — ").append(failure).append("\n");
                    setStatus("فشل التثبيت — راجع التفاصيل", Color.rgb(248, 113, 113));
                } else if (finalActual != finalSent) {
                    out.append("الحالة: فشل — التطبيق لم يرسل القيمة المطلوبة.\n");
                    setStatus("فشل — لم تُرسل القيمة المطلوبة", Color.rgb(248, 113, 113));
                } else if (finalAfter == finalCap) {
                    out.append("الحالة: ناجح — السقف مثبت. المزامنة القادمة ترسل 0.\n");
                    setStatus("ناجح — السقف مثبت والعداد لن يزيد", Color.rgb(52, 211, 153));
                } else {
                    out.append("الحالة: تجاوز/عدم تطابق — راجع الفرق.\n");
                    setStatus("تجاوز الحد — راجع التفاصيل", Color.rgb(248, 113, 113));
                }
                outputView.setText(out.toString());
            });
        }).start();
    }

    private void lockUsage() {
        Context ctx = getContext();
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        double capGb;
        try {
            String capText = capInput.getText().toString().trim().replace(',', '.');
            capGb = capText.isEmpty() ? 0.0d : Double.parseDouble(capText);
        } catch (Throwable t) {
            Toast.makeText(ctx, "أدخل الحد بالجيجابايت", Toast.LENGTH_LONG).show();
            return;
        }
        final long cap = Math.round(capGb * 1000000000.0d);
        if (cap <= 0) {
            Toast.makeText(ctx, "أدخل حداً أكبر من صفر", Toast.LENGTH_LONG).show();
            return;
        }
        prefs.edit().putLong("usage_cap_bytes", cap).apply();
        setStatus("جارٍ تثبيت الحد...", Color.rgb(251, 191, 36));
        outputView.setText("=== تثبيت الحد ===\nالحد المطلوب: " + sizeText(cap)
                + "\nجارٍ قراءة رصيد السيرفر...\n");
        new Thread(() -> {
            long before = -1L;
            long after = -1L;
            long sent = 0L;
            long actual = -1L;
            String error = null;
            try {
                sendUsage(ctx, 0L);
                before = prefs.getLong("usage_used_bytes", -1L);
                sent = before >= 0 ? Math.max(0L, cap - before) : cap;
                prefs.edit()
                        .putLong("usage_cap_raw_bytes", sent)
                        .putBoolean("usage_report_disabled", true)
                        .apply();
                sendUsage(ctx, sent);
                after = prefs.getLong("usage_used_bytes", -1L);
                actual = prefs.getLong("last_usage_raw", -1L);
            } catch (Throwable t) {
                error = t.getClass().getSimpleName() + ": " + t.getMessage();
            } finally {
                prefs.edit().putLong("usage_cap_raw_bytes", 0L).apply();
            }
            long finalBefore = before;
            long finalAfter = after;
            long finalSent = sent;
            long finalActual = actual;
            String failure = error;
            outputView.post(() -> {
                capInput.setText(gbText(cap));
                StringBuilder out = new StringBuilder();
                out.append("=== تثبيت الحد ===\n");
                out.append("الحد المطلوب: ").append(sizeText(cap)).append("\n");
                out.append("الرصيد قبل التثبيت: ").append(finalBefore >= 0 ? sizeText(finalBefore) : "غير معروف").append("\n");
                out.append("الفرق الذي أرسله التطبيق: ").append(sizeText(finalSent)).append("\n");
                out.append("القيمة التي وصلت فعلاً: ").append(finalActual >= 0 ? sizeText(finalActual) : "غير معروفة").append("\n");
                out.append("الرصيد بعد التثبيت: ").append(finalAfter >= 0 ? sizeText(finalAfter) : "غير معروف").append("\n");
                if (failure != null) {
                    out.append("الحالة: فشل — ").append(failure).append("\n");
                    setStatus("فشل التثبيت — راجع التفاصيل", Color.rgb(248, 113, 113));
                } else if (finalBefore > cap) {
                    out.append("الحالة: تجاوز الحد — السيرفر فوق السقف، ولا يمكن إنقاصه من التطبيق.\n");
                    setStatus("تجاوز الحد — يحتاج تصفير من السيرفر", Color.rgb(248, 113, 113));
                } else if (finalAfter == cap && finalActual == finalSent) {
                    out.append("الحالة: ناجح — تم تثبيت السقف. المزامنة القادمة ترسل 0.\n");
                    setStatus("ناجح — السقف مثبت والعداد لن يزيد", Color.rgb(52, 211, 153));
                } else {
                    out.append("الحالة: لم يثبت — راجع الفرق بين المرسل والواصل.\n");
                    setStatus("لم يثبت — أعد المحاولة", Color.rgb(248, 113, 113));
                }
                outputView.setText(out.toString());
            });
        }).start();
    }

    private void testCap() {
        Context ctx = getContext();
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        long cap = prefs.getLong("usage_cap_bytes", 0L);
        long base = prefs.getLong("usage_used_bytes", -1L);
        if (cap <= 0 || base < 0) {
            Toast.makeText(ctx, "احفظ الحد أولاً", Toast.LENGTH_LONG).show();
            return;
        }
        long remaining = Math.max(0L, cap - base);
        prefs.edit().putLong("usage_cap_raw_bytes", remaining).apply();
        outputView.setText("=== اختبار تجاوز الحد ===\nالمتبقي حتى السقف: " + remaining + " bytes\nجارٍ إرسال قيمة أعلى...\n");
        new Thread(() -> {
            String error = null;
            try {
                sendUsage(ctx, remaining);
            } catch (Throwable t) {
                error = t.getClass().getSimpleName() + ": " + t.getMessage();
            } finally {
                prefs.edit().putLong("usage_cap_raw_bytes", 0L).apply();
            }
            long sent = prefs.getLong("last_usage_raw", -1L);
            long used = prefs.getLong("usage_used_bytes", -1L);
            String failure = error;
            outputView.post(() -> {
                StringBuilder out = new StringBuilder();
                out.append("=== اختبار تجاوز الحد ===\n");
                out.append("المتبقي حتى السقف: ").append(remaining).append(" bytes\n");
                out.append("القيمة المرسلة فعلاً: ").append(sent).append(" bytes\n");
                out.append("قيمة اللوحة used_bytes: ").append(used).append(" bytes\n");
                if (failure != null) {
                    out.append("النتيجة: فشل — ").append(failure).append("\n");
                } else if (sent == remaining) {
                    out.append("النتيجة: الحد يعمل — تم قص القيمة إلى المتبقي.\n");
                } else {
                    out.append("النتيجة: الحد لا يعمل — لم يتم القص.\n");
                }
                outputView.setText(out.toString());
            });
        }).start();
    }

    private void toggleSync() {
        Context ctx = getContext();
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        boolean disabled = prefs.getBoolean("usage_report_disabled", false);
        prefs.edit().putBoolean("usage_report_disabled", !disabled).apply();
        outputView.setText("=== المزامنة التلقائية ===\n"
                + "الحالة الآن: " + (!disabled ? "متوقفة" : "تعمل") + "\n"
                + "الحفظ اليدوي والاستعلام يعملان دائماً.\n");
    }

    private void resetUsage() {
        Context ctx = getContext();
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        long used = prefs.getLong("usage_used_bytes", -1L);
        if (used <= 0) {
            Toast.makeText(ctx, "لا يوجد استهلاك للتصفير", Toast.LENGTH_LONG).show();
            return;
        }
        prefs.edit().putLong("usage_reset_bytes", -used).apply();
        outputView.setText("=== تصفير الاستهلاك ===\nجارٍ إرسال قيمة سالبة: -" + used + " bytes\n");
        new Thread(() -> {
            String error = null;
            try {
                sendUsage(ctx, 0L);
            } catch (Throwable t) {
                error = t.getClass().getSimpleName() + ": " + t.getMessage();
            } finally {
                prefs.edit().remove("usage_reset_bytes").apply();
            }
            long sent = prefs.getLong("last_usage_raw", -1L);
            long now = prefs.getLong("usage_used_bytes", -1L);
            String failure = error;
            outputView.post(() -> {
                StringBuilder out = new StringBuilder();
                out.append("=== تصفير الاستهلاك ===\n");
                out.append("القيمة المرسلة: ").append(sent).append(" bytes\n");
                out.append("قيمة اللوحة used_bytes: ").append(now).append(" bytes\n");
                if (failure != null) {
                    out.append("النتيجة: فشل — ").append(failure).append("\n");
                } else if (now <= 0) {
                    out.append("النتيجة: تم التصفير.\n");
                } else {
                    out.append("النتيجة: السيرفر رفض القيمة السالبة ولم يصفّر.\n");
                }
                outputView.setText(out.toString());
            });
        }).start();
    }

    private void queryUsage() {
        Context ctx = getContext();
        SharedPreferences prefs = ctx.getSharedPreferences("xray_local", 0);
        setStatus("جارٍ قراءة الرصيد...", Color.rgb(251, 191, 36));
        outputView.setText("=== استعلام عن الرصيد ===\nجارٍ الاتصال بالسيرفر...\n");
        new Thread(() -> {
            String error = null;
            try {
                sendUsage(ctx, 0L);
            } catch (Throwable t) {
                error = t.getClass().getSimpleName() + ": " + t.getMessage();
            }
            SharedPreferences after = ctx.getSharedPreferences("xray_local", 0);
            long quota = after.getLong("usage_quota_bytes", -1L);
            long usedNow = after.getLong("usage_used_bytes", -1L);
            boolean auto = after.getBoolean("usage_auto_freeze", true);
            long target = after.getLong("usage_auto_target_bytes", 0L);
            long cap = auto ? (target > 0 ? target : usedNow) : after.getLong("usage_cap_bytes", 0L);
            String failure = error;
            outputView.post(() -> {
                StringBuilder out = new StringBuilder();
                out.append("=== استعلام عن الرصيد ===\n");
                out.append("الرصيد على السيرفر: ").append(usedNow >= 0 ? sizeText(usedNow) : "غير معروف").append("\n");
                if (quota > 0) {
                    out.append("إجمالي الباقة: ").append(sizeText(quota)).append("\n");
                }
                out.append("التثبيت التلقائي: ").append(auto ? "مفعل" : "متوقف").append("\n");
                if (target > 0) {
                    out.append("السقف المطلوب: ").append(sizeText(target)).append("\n");
                }
                if (cap > 0) {
                    out.append("السقف الحالي: ").append(sizeText(cap)).append("\n");
                }
                if (failure != null) {
                    out.append("الحالة: فشل — ").append(failure).append("\n");
                    setStatus("فشل الاستعلام — راجع التفاصيل", Color.rgb(248, 113, 113));
                } else if (auto && target > 0 && usedNow > target) {
                    out.append("الحالة: الهدف أقل من الرصيد — لا يمكن إنقاصه من التطبيق.\n");
                    setStatus("الهدف أقل من الرصيد — يحتاج تصفير السيرفر", Color.rgb(248, 113, 113));
                } else if (auto && target > 0 && usedNow == target) {
                    out.append("الحالة: ناجح — الرصيد ثابت عند السقف المطلوب.\n");
                    setStatus("ناجح — الرصيد ثابت عند السقف", Color.rgb(52, 211, 153));
                } else if (auto && target > 0 && usedNow < target) {
                    out.append("الحالة: تحت السقف — سيُرفع تلقائياً حتى ").append(sizeText(target)).append(".\n");
                    setStatus("تحت السقف — سيُضبط تلقائياً", Color.rgb(251, 191, 36));
                } else if (auto && usedNow >= 0) {
                    out.append("الحالة: ناجح — التثبيت التلقائي يمنع زيادة الرصيد.\n");
                    setStatus("ناجح — التثبيت التلقائي يعمل", Color.rgb(52, 211, 153));
                } else if (cap <= 0) {
                    out.append("الحالة: لا يوجد سقف. العداد قد يزيد.\n");
                    setStatus("تحذير — لا يوجد سقف", Color.rgb(251, 191, 36));
                } else if (usedNow > cap) {
                    long diff = usedNow - cap;
                    out.append("الحالة: تجاوز الحد — الرصيد أكبر من السقف بـ ").append(sizeText(diff)).append(".\n");
                    setStatus("تجاوز الحد — الرصيد فوق السقف", Color.rgb(248, 113, 113));
                } else if (usedNow == cap) {
                    out.append("الحالة: ناجح — الرصيد ثابت عند السقف.\n");
                    setStatus("ناجح — الرصيد ثابت عند السقف", Color.rgb(52, 211, 153));
                } else {
                    out.append("الحالة: تحت السقف — المتبقي ").append(sizeText(cap - usedNow)).append(".\n");
                    setStatus("تحت السقف — لم يثبت بعد", Color.rgb(251, 191, 36));
                }
                outputView.setText(out.toString());
            });
        }).start();
    }

    private void copyText(String text, String label) {
        ClipboardManager cm = (ClipboardManager) getContext().getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null) {
            cm.setPrimaryClip(ClipData.newPlainText(label, text));
            Toast.makeText(getContext(), "تم النسخ", Toast.LENGTH_SHORT).show();
        }
    }

    private void copyOutput() {
        ClipboardManager cm = (ClipboardManager) getContext().getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null) {
            cm.setPrimaryClip(ClipData.newPlainText("Miftah Probe", outputView.getText()));
            Toast.makeText(getContext(), "تم النسخ", Toast.LENGTH_SHORT).show();
        }
    }

    private void copyDeviceId() {
        ClipboardManager cm = (ClipboardManager) getContext().getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null) {
            cm.setPrimaryClip(ClipData.newPlainText("device_id_stable", deviceId));
            Toast.makeText(getContext(), "تم نسخ device_id_stable", Toast.LENGTH_SHORT).show();
        }
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
