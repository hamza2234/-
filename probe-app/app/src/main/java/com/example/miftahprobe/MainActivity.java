package com.example.miftahprobe;

import android.app.Activity;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.graphics.Color;
import android.graphics.Typeface;
import android.os.Bundle;
import android.os.Build;
import android.provider.Settings;
import android.text.InputType;
import android.text.TextUtils;
import android.util.Base64;
import android.util.DisplayMetrics;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.security.Signature;
import java.util.Locale;
import java.util.TimeZone;

public class MainActivity extends Activity {
    private static final String TARGET_PACKAGE = "com.example.myempty.xray";
    private static final String DEFAULT_URL = "https://31aa.whofreebasics.org:8081/api.php";

    private EditText codeInput;
    private EditText urlInput;
    private TextView infoView;
    private TextView deviceView;
    private TextView outputView;

    private String androidId;
    private String computedDeviceId;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        androidId = Settings.Secure.getString(getContentResolver(), Settings.Secure.ANDROID_ID);
        if (androidId == null) androidId = "";
        computedDeviceId = deviceIdFromAndroidId(androidId);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Color.rgb(248, 248, 248));
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(16), dp(16), dp(24));
        scroll.addView(root);

        TextView title = new TextView(this);
        title.setText("Miftah Probe");
        title.setTextSize(24);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setTextColor(Color.rgb(25, 35, 55));
        root.addView(title);

        TextView sub = new TextView(this);
        sub.setText("اختبار سياسة التوقيع — check فقط، بدون تفعيل");
        sub.setTextSize(13);
        sub.setTextColor(Color.rgb(90, 90, 90));
        sub.setPadding(0, dp(2), 0, dp(12));
        root.addView(sub);

        infoView = new TextView(this);
        infoView.setTextSize(13);
        infoView.setTextColor(Color.rgb(35, 35, 35));
        infoView.setTextIsSelectable(true);
        infoView.setPadding(dp(10), dp(10), dp(10), dp(10));
        infoView.setBackgroundColor(Color.WHITE);
        root.addView(infoView);

        addLabel(root, "كود الاشتراك");
        codeInput = addInput(root, "XR-...", InputType.TYPE_CLASS_TEXT);
        codeInput.setTextDirection(View.TEXT_DIRECTION_LTR);

        addLabel(root, "device_id_stable (تلقائي من هاتفك)");
        deviceView = new TextView(this);
        deviceView.setText(computedDeviceId);
        deviceView.setTextSize(13);
        deviceView.setTextColor(Color.rgb(20, 20, 20));
        deviceView.setTextIsSelectable(true);
        deviceView.setTextDirection(View.TEXT_DIRECTION_LTR);
        deviceView.setPadding(dp(8), dp(6), dp(8), dp(6));
        deviceView.setBackgroundColor(Color.WHITE);
        root.addView(deviceView);

        addButton(root, "نسخ device_id_stable", this::copyDeviceId);

        addLabel(root, "عنوان اللوحة");
        urlInput = addInput(root, DEFAULT_URL, InputType.TYPE_TEXT_VARIATION_URI);
        urlInput.setTextDirection(View.TEXT_DIRECTION_LTR);

        addButton(root, "check بدون توقيع", () -> runCheck("no"));
        addButton(root, "check بتوقيع أصلي", () -> runCheck("original"));
        addButton(root, "check بتوقيع جديد", () -> runCheck("new"));
        addButton(root, "نسخ كل المخرجات", this::copyOutput);

        TextView resultTitle = new TextView(this);
        resultTitle.setText("النتائج");
        resultTitle.setTextSize(16);
        resultTitle.setTypeface(Typeface.DEFAULT_BOLD);
        resultTitle.setPadding(0, dp(16), 0, dp(6));
        root.addView(resultTitle);

        outputView = new TextView(this);
        outputView.setTextSize(12);
        outputView.setTextColor(Color.rgb(20, 20, 20));
        outputView.setTextIsSelectable(true);
        outputView.setTypeface(Typeface.MONOSPACE);
        outputView.setPadding(dp(10), dp(10), dp(10), dp(10));
        outputView.setBackgroundColor(Color.WHITE);
        outputView.setText("لم يتم إرسال أي طلب بعد.\n");
        root.addView(outputView);

        setContentView(scroll);
        refreshInfo();
    }

    private void refreshInfo() {
        String text =
                "Android ID:\n" + androidId + "\n\n" +
                "device_id_stable المحسوب تلقائياً:\n" + computedDeviceId + "\n\n" +
                "هذا التطبيق لا يرسل activate، فقط check.";
        infoView.setText(text);
    }

    private void addLabel(LinearLayout root, String text) {
        TextView label = new TextView(this);
        label.setText(text);
        label.setTextSize(13);
        label.setTextColor(Color.rgb(55, 55, 55));
        label.setPadding(0, dp(10), 0, dp(3));
        root.addView(label);
    }

    private EditText addInput(LinearLayout root, String hint, int inputType) {
        EditText input = new EditText(this);
        input.setHint(hint);
        input.setTextSize(13);
        input.setInputType(inputType);
        input.setSingleLine(true);
        input.setPadding(dp(8), dp(6), dp(8), dp(6));
        input.setBackgroundColor(Color.WHITE);
        root.addView(input);
        return input;
    }

    private void addButton(LinearLayout root, String text, Runnable action) {
        Button button = new Button(this);
        button.setText(text);
        button.setAllCaps(false);
        button.setTextSize(14);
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
            Toast.makeText(this, "أدخل كود الاشتراك أولاً", Toast.LENGTH_SHORT).show();
            return;
        }
        String device = computedDeviceId;
        String url = urlInput.getText().toString().trim();
        if (url.isEmpty()) url = DEFAULT_URL;

        final String finalDevice = device;
        final String finalUrl = url;
        final String finalCode = code;
        final String finalMode = mode;

        outputView.append("\n=== " + labelForMode(mode) + " ===\nجارٍ الإرسال...\n");
        new Thread(() -> {
            String result = doCheck(finalMode, finalCode, finalDevice, finalUrl);
            runOnUiThread(() -> {
                outputView.append(result + "\n");
                outputView.append("----------------------------------------\n");
            });
        }).start();
    }

    private String labelForMode(String mode) {
        if ("no".equals(mode)) return "check بدون توقيع";
        if ("original".equals(mode)) return "check بتوقيع أصلي";
        return "check بتوقيع جديد";
    }

    private String doCheck(String mode, String code, String deviceId, String url) {
        try {
            String asset = "no".equals(mode) || "original".equals(mode) ? "original_cert.der" : "new_cert.der";
            byte[] cert = readAsset(asset);
            String signer = sha256Hex(cert);
            String fingerprint = sha256Hex((androidId + "|" + Build.FINGERPRINT).getBytes(StandardCharsets.UTF_8));

            long ts = System.currentTimeMillis() / 1000L;
            byte[] nonceBytes = new byte[18];
            new SecureRandom().nextBytes(nonceBytes);
            String nonce = Base64.encodeToString(nonceBytes, Base64.NO_WRAP);

            String base = code + "|" + fingerprint + "|" + signer;
            String message = "POST\n/api.php\n" + ts + "\n" + nonce + "\n"
                    + sha256Hex(base.getBytes(StandardCharsets.UTF_8));

            JSONObject body = new JSONObject();
            body.put("action", "check");
            body.put("code", code);
            body.put("device_id", deviceId);
            body.put("fingerprint", fingerprint);
            body.put("signer_sha256", signer);
            body.put("cert_der", Base64.encodeToString(cert, Base64.NO_WRAP));

            KeyPairGenerator kpg = KeyPairGenerator.getInstance("RSA");
            kpg.initialize(2048);
            KeyPair kp = kpg.generateKeyPair();
            body.put("public_key", Base64.encodeToString(kp.getPublic().getEncoded(), Base64.NO_WRAP));
            body.put("device", buildDeviceJson(fingerprint));

            HttpURLConnection conn = (HttpURLConnection) new URL(url).openConnection();
            conn.setRequestMethod("POST");
            conn.setConnectTimeout(15000);
            conn.setReadTimeout(15000);
            conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            conn.setRequestProperty("Accept", "application/json");
            conn.setRequestProperty("X-Req-Timestamp", String.valueOf(ts));
            conn.setRequestProperty("X-Req-Nonce", nonce);

            if (!"no".equals(mode)) {
                Signature signature = Signature.getInstance("SHA256withRSA");
                signature.initSign(kp.getPrivate());
                signature.update(message.getBytes(StandardCharsets.UTF_8));
                byte[] signed = signature.sign();
                conn.setRequestProperty("X-Req-Signature", Base64.encodeToString(signed, Base64.NO_WRAP));
            }

            byte[] payload = body.toString().getBytes(StandardCharsets.UTF_8);
            try (OutputStream os = conn.getOutputStream()) {
                os.write(payload);
            }

            int status = conn.getResponseCode();
            InputStream stream = (status >= 200 && status < 300) ? conn.getInputStream() : conn.getErrorStream();
            String response = readAll(stream);
            conn.disconnect();

            return "HTTP: " + status + "\n" +
                    "الرد:\n" + response + "\n" +
                    "التفسير: " + interpret(status, response) + "\n" +
                    "signer_sha256: " + signer + "\n" +
                    "device_id: " + deviceId;
        } catch (Exception e) {
            return "فشل الطلب: " + e.getClass().getSimpleName() + ": " + e.getMessage();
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
            return "رفض من طبقة الجهاز/الكود قبل فحص التوقيع.";
        }
        if (lower.contains("signature") || lower.contains("توقيع")) {
            return "رفض بسبب التوقيع.";
        }
        if (status == 403) return "رفض 403 — راجع الرسالة.";
        return "راجع الرد.";
    }

    private String deviceIdFromAndroidId(String id) {
        try {
            String raw = id + "|" + TARGET_PACKAGE;
            String hex = sha256Hex(raw.getBytes(StandardCharsets.UTF_8));
            return hex.substring(0, 8) + "-" + hex.substring(8, 12) + "-" +
                    hex.substring(12, 16) + "-" + hex.substring(16, 20) + "-" +
                    hex.substring(20, 32);
        } catch (Exception e) {
            return "";
        }
    }

    private byte[] readAsset(String name) throws Exception {
        try (InputStream in = getAssets().open(name)) {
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

    private void copyOutput() {
        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null) {
            cm.setPrimaryClip(ClipData.newPlainText("Miftah Probe", outputView.getText()));
            Toast.makeText(this, "تم النسخ", Toast.LENGTH_SHORT).show();
        }
    }

    private void copyDeviceId() {
        ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
        if (cm != null) {
            cm.setPrimaryClip(ClipData.newPlainText("device_id_stable", computedDeviceId));
            Toast.makeText(this, "تم نسخ device_id_stable", Toast.LENGTH_SHORT).show();
        }
    }

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }
}
