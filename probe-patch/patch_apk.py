#!/usr/bin/env python3
"""Apply the in-app probe UI to a decoded Miftah APK."""
import base64
import os
import re
import shutil
import sys
from pathlib import Path

WORK = Path(sys.argv[1] if len(sys.argv) > 1 else "work")
ROOT = Path(__file__).resolve().parent


def patch_manifest():
    p = WORK / "AndroidManifest.xml"
    s = p.read_text(encoding="utf-8")
    s = s.replace('android:label="مفتاح"', 'android:label="مزاج"')
    if "ProbeActivity" in s:
        p.write_text(s, encoding="utf-8")
        return
    activity = (
        '\n        <activity\n'
        '            android:name=".ProbeActivity"\n'
        '            android:exported="false"\n'
        '            android:theme="@android:style/Theme.Material.Light.NoActionBar" />'
    )
    s, n = re.subn(r"(<application\b[^>]*>)", r"\1" + activity, s, count=1)
    if n != 1:
        raise SystemExit("application tag not found")
    p.write_text(s, encoding="utf-8")


def patch_version():
    p = WORK / "apktool.yml"
    s = p.read_text(encoding="utf-8")
    s = re.sub(r"versionCode:\s*\d+", "versionCode: 108", s, count=1)
    s = re.sub(r"versionName:\s*\S+", "versionName: 10.8-mazaj", s, count=1)
    p.write_text(s, encoding="utf-8")


def patch_layout():
    p = WORK / "res" / "layout" / "activity_main.xml"
    s = p.read_text(encoding="utf-8")
    s = s.replace('android:text="تفعيل الاشتراك"', 'android:text="فعل اضغط هنا"')
    s = s.replace('android:text="تفعيل الكود"', 'android:text="فعل اضغط هنا"')
    s = s.replace('android:text="مفتاح"', 'android:text="مزاج"')
    s = s.replace('android:text="🔑"', 'android:text="✨"')
    s = s.replace('android:text="MIFTAH PRIVATE VPN"', 'android:text="MAZAJ PRIVATE VPN"')
    s = s.replace('android:text="MIFTAH v2.2"', 'android:text="MAZAJ v3.7"')
    for old, new in (
        ("#fff1f7ff", "#fff5f5f5"),
        ("#ff8fa3c0", "#ffa1a1aa"),
        ("#ff34d399", "#ffa1a1aa"),
        ("#fffb7185", "#ffa1a1aa"),
        ("#ff6b7e9c", "#ff71717a"),
        ("#ffb8c7e6", "#ffd4d4d8"),
        ("#ff5a6b87", "#ff71717a"),
        ("#ff9a637a", "#ff71717a"),
        ("#ff9fb0cf", "#ffa1a1aa"),
        ("#ffd8a7bd", "#ffa1a1aa"),
        ("#ff1c2e48", "#ff2a2a33"),
        ("#ff6b2a4a", "#ff2a2a33"),
        ("#ff04231f", "#ff050507"),
        ("#ff3a0a1e", "#ff050507"),
        ("#ffe6fff9", "#ffe4e4e7"),
        ("#ffffe4ec", "#ffe4e4e7"),
    ):
        s = s.replace(old, new)
    if "optionsOverlay" not in s:
        old_open = (
            '<ScrollView android:background="@drawable/xray_bg" android:scrollbars="none" '
            'android:clipToPadding="false" android:layout_width="fill_parent" '
            'android:layout_height="fill_parent" android:fillViewport="true" '
            'android:fadeScrollbars="false"\n  xmlns:android="http://schemas.android.com/apk/res/android">'
        )
        if old_open not in s:
            raise SystemExit("main layout root not found")
        scroll_open = old_open.replace(
            '\n  xmlns:android="http://schemas.android.com/apk/res/android"', ''
        )
        s = s.replace(
            old_open,
            '<FrameLayout android:layout_width="fill_parent" android:layout_height="fill_parent" '
            'xmlns:android="http://schemas.android.com/apk/res/android">\n' + scroll_open,
            1,
        )

        header = (
            '<LinearLayout android:gravity="center_vertical" '
            'android:orientation="horizontal" android:layout_width="fill_parent" '
            'android:layout_height="wrap_content">'
        )
        if header in s:
            s = s.replace(
                header,
                '<LinearLayout android:gravity="center_vertical" '
                'android:orientation="horizontal" android:paddingEnd="60.0dip" '
                'android:layout_width="fill_parent" android:layout_height="wrap_content">',
                1,
            )

        options_button = (
            '\n<Button android:textSize="22.0sp" android:textStyle="bold" '
            'android:textColor="#fff5f5f5" android:gravity="center" '
            'android:id="@+id/optionsButton" android:background="@drawable/xray_pill" '
            'android:layout_width="44.0dip" android:layout_height="44.0dip" '
            'android:layout_gravity="top|end" android:layout_marginTop="20.0dip" '
            'android:layout_marginEnd="8.0dip" android:padding="0.0dip" '
            'android:minWidth="0.0dip" android:minHeight="0.0dip" '
            'android:textAllCaps="false" android:clickable="true" '
            'android:focusable="true" android:text="⚙" '
            'android:onClick="openProbeMenu" />\n'
        )

        overlay = (
            '\n<FrameLayout android:id="@+id/optionsOverlay" '
            'android:layout_width="fill_parent" android:layout_height="fill_parent" '
            'android:background="#cc000000" android:clickable="true" android:focusable="true" '
            'android:visibility="gone" android:onClick="hideMazajOptions">\n'
            '    <LinearLayout android:layout_gravity="end" android:orientation="vertical" '
            'android:background="@drawable/xray_card" android:padding="18.0dip" '
            'android:layout_width="280.0dip" android:layout_height="fill_parent" '
            'android:clickable="true">\n'
            '        <TextView android:textSize="22.0sp" android:textStyle="bold" '
            'android:textColor="#fff5f5f5" android:layout_width="fill_parent" '
            'android:layout_height="wrap_content" android:text="الخيارات" />\n'
            '        <TextView android:textSize="12.0sp" android:textColor="#ffa1a1aa" '
            'android:layout_width="fill_parent" android:layout_height="wrap_content" '
            'android:layout_marginTop="4.0dip" android:layout_marginBottom="14.0dip" '
            'android:text="اختر القسم المطلوب" />\n'
            '        <Button android:textColor="#fff5f5f5" android:id="@+id/menuTests" '
            'android:background="@drawable/xray_secondary_button" '
            'android:layout_width="fill_parent" android:layout_height="50.0dip" '
            'android:text="اختبارات" android:textAllCaps="false" '
            'android:onClick="openProbeTests" />\n'
            '        <Button android:textColor="#fff5f5f5" android:id="@+id/menuConfig" '
            'android:background="@drawable/xray_secondary_button" '
            'android:layout_width="fill_parent" android:layout_height="50.0dip" '
            'android:layout_marginTop="10.0dip" android:text="خيارات التكوين" '
            'android:textAllCaps="false" android:onClick="openProbeConfig" />\n'
            '        <Button android:textColor="#fff5f5f5" android:id="@+id/menuClose" '
            'android:background="@drawable/xray_secondary_button" '
            'android:layout_width="fill_parent" android:layout_height="50.0dip" '
            'android:layout_marginTop="18.0dip" android:text="إغلاق" '
            'android:textAllCaps="false" android:onClick="hideMazajOptions" />\n'
            '    </LinearLayout>\n'
            '</FrameLayout>\n'
        )
        s = s.rstrip()
        if not s.endswith("</ScrollView>"):
            raise SystemExit("main layout closing tag not found")
        s = s[: -len("</ScrollView>")] + "</ScrollView>\n" + options_button + overlay + "</FrameLayout>\n"
    p.write_text(s, encoding="utf-8")


def patch_user_facing_strings():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "MainActivity.smali"
    s = p.read_text(encoding="utf-8")
    s = s.replace('"MIFTAH v"', '"MAZAJ v"')
    s = s.replace("#DCE8FF", "#D4D4D8")
    s = s.replace("#EAF2FF", "#E4E4E7")
    s = s.replace("#93A4C4", "#71717A")
    s = s.replace("#FB7185", "#F87171")
    p.write_text(s, encoding="utf-8")

    p = WORK / "smali" / "a" / "um.smali"
    s = p.read_text(encoding="utf-8")
    s = s.replace('"MIFTAH VPN"', '"مزاج VPN"')
    p.write_text(s, encoding="utf-8")

    for name in ("LoginActivity.smali", "h5.smali"):
        p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / name
        if not p.exists():
            p = WORK / "smali" / "a" / name
        s = p.read_text(encoding="utf-8")
        s = s.replace(r"\u0645\u0641\u062a\u0627\u062d", r"\u0645\u0632\u0627\u062c")
        p.write_text(s, encoding="utf-8")
        recolor_smali(p)


def patch_theme():
    drawables = {
        "xray_bg.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <gradient android:startColor="#ff050507" android:centerColor="#ff0b0b0f" android:endColor="#ff121216" android:angle="270.0" />
</shape>
''',
        "xray_card.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <gradient android:startColor="#ff16161c" android:endColor="#ff101014" android:angle="315.0" />
    <corners android:radius="26.0dip" />
    <stroke android:width="1.0dip" android:color="#ff2a2a33" />
</shape>
''',
        "xray_pill.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <solid android:color="#ff1a1a20" />
    <corners android:radius="40.0dip" />
    <stroke android:width="1.0dip" android:color="#ff33333d" />
</shape>
''',
        "xray_button.xml": '''<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true">
        <shape>
            <gradient android:startColor="#ff6ee7b7" android:endColor="#ff10b981" android:angle="0.0" />
            <corners android:radius="18.0dip" />
        </shape>
    </item>
    <item>
        <shape>
            <gradient android:startColor="#ff34d399" android:endColor="#ff10b981" android:angle="0.0" />
            <corners android:radius="18.0dip" />
        </shape>
    </item>
</selector>
''',
        "xray_secondary_button.xml": '''<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true">
        <shape>
            <solid android:color="#ff26262e" />
            <corners android:radius="16.0dip" />
        </shape>
    </item>
    <item>
        <shape>
            <solid android:color="#ff1a1a20" />
            <stroke android:width="1.0dip" android:color="#ff33333d" />
            <corners android:radius="16.0dip" />
        </shape>
    </item>
</selector>
''',
        "xray_input.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <solid android:color="#ff111116" />
    <corners android:radius="18.0dip" />
    <stroke android:width="1.0dip" android:color="#ff2a2a33" />
</shape>
''',
        "xray_connect_button.xml": '''<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true">
        <shape android:shape="oval">
            <gradient android:startColor="#ffa7f3d0" android:endColor="#ff10b981" android:angle="135.0" android:centerColor="#ff34d399" />
            <stroke android:width="3.0dip" android:color="#ffd1fae5" />
        </shape>
    </item>
    <item>
        <shape android:shape="oval">
            <gradient android:startColor="#ff34d399" android:endColor="#ff10b981" android:angle="135.0" android:centerColor="#ff059669" />
            <stroke android:width="2.0dip" android:color="#ffa7f3d0" />
        </shape>
    </item>
</selector>
''',
        "xray_logo_circle.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape android:shape="oval" xmlns:android="http://schemas.android.com/apk/res/android">
    <gradient android:startColor="#ff1a1a20" android:endColor="#ff101014" android:angle="135.0" />
    <stroke android:width="1.0dip" android:color="#ff33333d" />
</shape>
''',
    }
    for name, body in drawables.items():
        (WORK / "res" / "drawable" / name).write_text(body, encoding="utf-8")

    p = WORK / "res" / "values" / "colors.xml"
    s = p.read_text(encoding="utf-8")
    s = s.replace('<color name="accent_cyan">#ff38bdf8</color>', '<color name="accent_cyan">#ff34d399</color>')
    s = s.replace('<color name="accent_violet">#ff2dd4bf</color>', '<color name="accent_violet">#ff10b981</color>')
    s = s.replace('<color name="card_start">#ff0e1a2b</color>', '<color name="card_start">#ff16161c</color>')
    p.write_text(s, encoding="utf-8")

    p = WORK / "res" / "values" / "styles.xml"
    s = p.read_text(encoding="utf-8")
    s = s.replace('<item name="android:statusBarColor">#ff04070d</item>', '<item name="android:statusBarColor">#ff050507</item>')
    s = s.replace('<item name="android:navigationBarColor">#ff04070d</item>', '<item name="android:navigationBarColor">#ff050507</item>')
    p.write_text(s, encoding="utf-8")


def patch_usage_override():
    p = WORK / "smali" / "a" / "kc0.smali"
    s = p.read_text(encoding="utf-8")
    start = s.find(".method public static am(Landroid/content/Context;)V")
    if start < 0:
        raise SystemExit("kc0.am not found")
    end = s.find(".end method", start)
    if end < 0:
        raise SystemExit("kc0.am end not found")
    body = s[start:end]
    body = body.replace("    .locals 9", "    .locals 15", 1)
    anchor = "    move-result-wide v1\n"
    pos = body.find(anchor)
    if pos < 0:
        raise SystemExit("kc0.am raw anchor not found")
    pos += len(anchor)
    override = (
        "\n\n"
        "    const-string v9, \"xray_local\"\n\n"
        "    const/4 v10, 0x0\n\n"
        "    invoke-virtual {p0, v9, v10}, Landroid/content/Context;->getSharedPreferences(Ljava/lang/String;I)Landroid/content/SharedPreferences;\n\n"
        "    move-result-object v9\n\n"
        "    const-string v10, \"usage_override_bytes\"\n\n"
        "    const-wide/16 v11, -0x1\n\n"
        "    invoke-interface {v9, v10, v11, v12}, Landroid/content/SharedPreferences;->getLong(Ljava/lang/String;J)J\n\n"
        "    move-result-wide v9\n\n"
        "    const-wide/16 v11, 0x0\n\n"
        "    cmp-long v13, v9, v11\n\n"
        "    if-ltz v13, :cond_override\n\n"
        "    move-wide v1, v9\n\n"
        "    :cond_override"
    )
    body = body[:pos] + override + body[pos:]

    cap_log = (
        '\n\n    const-string v9, "xray_local"\n\n'
        '    const/4 v10, 0x0\n\n'
        '    invoke-virtual {p0, v9, v10}, Landroid/content/Context;->getSharedPreferences(Ljava/lang/String;I)Landroid/content/SharedPreferences;\n\n'
        '    move-result-object v9\n\n'
        '    const-string v10, "usage_override_bytes"\n\n'
        '    const-wide/16 v11, -0x1\n\n'
        '    invoke-interface {v9, v10, v11, v12}, Landroid/content/SharedPreferences;->getLong(Ljava/lang/String;J)J\n\n'
        '    move-result-wide v12\n\n'
        '    const-wide/16 v10, -0x1\n\n'
        '    cmp-long v10, v12, v10\n\n'
        '    if-gtz v10, :cond_cap\n\n'
        '    const-string v10, "usage_auto_freeze"\n\n'
        '    const/4 v11, 0x1\n\n'
        '    invoke-interface {v9, v10, v11}, Landroid/content/SharedPreferences;->getBoolean(Ljava/lang/String;Z)Z\n\n'
        '    move-result v10\n\n'
        '    if-eqz v10, :cond_auto_off\n\n'
        '    const-string v10, "usage_auto_target_bytes"\n\n'
        '    const-wide/16 v11, 0x0\n\n'
        '    invoke-interface {v9, v10, v11, v12}, Landroid/content/SharedPreferences;->getLong(Ljava/lang/String;J)J\n\n'
        '    move-result-wide v13\n\n'
        '    const-string v10, "usage_used_bytes"\n\n'
        '    const-wide/16 v11, 0x0\n\n'
        '    invoke-interface {v9, v10, v11, v12}, Landroid/content/SharedPreferences;->getLong(Ljava/lang/String;J)J\n\n'
        '    move-result-wide v10\n\n'
        '    sub-long v13, v13, v10\n\n'
        '    const-wide/16 v10, 0x0\n\n'
        '    cmp-long v10, v13, v10\n\n'
        '    if-lez v10, :cond_auto_zero\n\n'
        '    move-wide v1, v13\n\n'
        '    goto :cond_cap\n\n'
        '    :cond_auto_zero\n\n'
        '    const-wide/16 v1, 0x0\n\n'
        '    goto :cond_cap\n\n'
        '    :cond_auto_off\n\n'
        '    const-string v10, "usage_cap_raw_bytes"\n\n'
        '    const-wide/16 v11, -0x1\n\n'
        '    invoke-interface {v9, v10, v11, v12}, Landroid/content/SharedPreferences;->getLong(Ljava/lang/String;J)J\n\n'
        '    move-result-wide v12\n\n'
        '    const-wide/16 v10, 0x0\n\n'
        '    cmp-long v10, v12, v10\n\n'
        '    if-ltz v10, :cond_cap\n\n'
        '    cmp-long v10, v1, v12\n\n'
        '    if-lez v10, :cond_cap\n\n'
        '    move-wide v1, v12\n\n'
        '    :cond_cap'
    )
    sent_log = (
        '\n\n    const-string v9, "xray_local"\n\n'
        '    const/4 v10, 0x0\n\n'
        '    invoke-virtual {p0, v9, v10}, Landroid/content/Context;->getSharedPreferences(Ljava/lang/String;I)Landroid/content/SharedPreferences;\n\n'
        '    move-result-object v9\n\n'
        '    invoke-interface {v9}, Landroid/content/SharedPreferences;->edit()Landroid/content/SharedPreferences$Editor;\n\n'
        '    move-result-object v9\n\n'
        '    const-string v10, "last_usage_raw"\n\n'
        '    invoke-interface {v9, v10, v1, v2}, Landroid/content/SharedPreferences$Editor;->putLong(Ljava/lang/String;J)Landroid/content/SharedPreferences$Editor;\n\n'
        '    move-result-object v9\n\n'
        '    invoke-interface {v9}, Landroid/content/SharedPreferences$Editor;->apply()V'
    )
    # Insert right after the override block, before the original .line 14.
    marker = "    :cond_override"
    marker_pos = body.find(marker)
    if marker_pos < 0:
        raise SystemExit("override marker not found")
    marker_pos += len(marker)
    body = body[:marker_pos] + cap_log + sent_log + body[marker_pos:]

    reset_log = (
        '\n\n    const-string v9, "xray_local"\n\n'
        '    const/4 v10, 0x0\n\n'
        '    invoke-virtual {p0, v9, v10}, Landroid/content/Context;->getSharedPreferences(Ljava/lang/String;I)Landroid/content/SharedPreferences;\n\n'
        '    move-result-object v9\n\n'
        '    const-string v10, "usage_reset_bytes"\n\n'
        '    const-wide/16 v11, 0x0\n\n'
        '    invoke-interface {v9, v10, v11, v12}, Landroid/content/SharedPreferences;->getLong(Ljava/lang/String;J)J\n\n'
        '    move-result-wide v12\n\n'
        '    const-wide/16 v10, 0x0\n\n'
        '    cmp-long v10, v12, v10\n\n'
        '    if-eqz v10, :cond_reset\n\n'
        '    move-wide v1, v12\n\n'
        '    :cond_reset'
    )
    body = body.replace(
        "    :cond_2\n    sget-object v3, La/z2;->ab",
        "    :cond_2" + reset_log + "\n    sget-object v3, La/z2;->ab",
        1,
    )

    raw = 'const-string v4, "usage_raw"'
    raw_pos = body.find(raw)
    if raw_pos < 0:
        raise SystemExit("usage_raw not found")
    put_pos = body.find("move-result-object v0", raw_pos)
    if put_pos < 0:
        raise SystemExit("usage_raw put not found")
    put_pos += len("move-result-object v0")
    body = body[:put_pos] + (
        '\n\n    const-string v4, "used_bytes"\n\n'
        '    invoke-virtual {v0, v4, v1, v2}, Lorg/json/JSONObject;->put(Ljava/lang/String;J)Lorg/json/JSONObject;\n\n'
        '    move-result-object v0'
    ) + body[put_pos:]

    s = s[:start] + body + s[end:]
    p.write_text(s, encoding="utf-8")


def patch_main_decimal_gb():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "MainActivity.smali"
    s = p.read_text(encoding="utf-8")
    old = "const-wide/high16 v9, 0x41d0000000000000L    # 1.073741824E9"
    new = "const-wide v9, 0x41cdcd6500000000L    # 1.0E9"
    if old not in s:
        raise SystemExit("MainActivity GB constant not found")
    s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")


def patch_main_resume_usage():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "MainActivity.smali"
    s = p.read_text(encoding="utf-8")
    anchor = "    invoke-super {p0}, Landroid/app/Activity;->onResume()V"
    if anchor not in s:
        raise SystemExit("onResume anchor not found")
    injection = anchor + "\n\n    invoke-virtual {p0}, Lcom/example/myempty/xray/MainActivity;->asw()V"
    if injection not in s:
        s = s.replace(anchor, injection, 1)
    p.write_text(s, encoding="utf-8")


def patch_pulse_red():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "PulseRingView.smali"
    s = p.read_text(encoding="utf-8")
    replacements = (
        ("const/16 v1, 0xd3", "const/16 v1, 0x44"),
        ("const/16 v2, 0x99", "const/16 v2, 0x44"),
        ("const/16 v5, 0x34", "const/16 v5, 0xef"),
        ("const/16 v1, 0xd4", "const/16 v1, 0x44"),
        ("const/16 v2, 0xbf", "const/16 v2, 0x44"),
        ("const/16 v5, 0x2d", "const/16 v5, 0xdc"),
    )
    for old, new in replacements:
        if old not in s:
            raise SystemExit("pulse color anchor not found: " + old)
        s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")


def patch_main_buttons():
    p = WORK / "smali" / "a" / "dw.smali"
    s = p.read_text(encoding="utf-8")
    old = "    invoke-virtual {v2, v10}, Landroid/view/View;->setVisibility(I)V"
    new = "    const/16 v10, 0x8\n\n    invoke-virtual {v2, v10}, Landroid/view/View;->setVisibility(I)V"
    if old not in s:
        raise SystemExit("main button visibility anchor not found")
    s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")


def patch_main_smali():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "MainActivity.smali"
    s = p.read_text(encoding="utf-8")
    if "showMazajOptions" in s:
        return
    method = '''
.method public openProbe(Landroid/view/View;)V
    .locals 3

    new-instance v0, Landroid/content/Intent;

    invoke-virtual {p0}, Lcom/example/myempty/xray/MainActivity;->getApplicationContext()Landroid/content/Context;
    move-result-object v1

    const-class v2, Lcom/example/myempty/xray/ProbeActivity;

    invoke-direct {v0, v1, v2}, Landroid/content/Intent;-><init>(Landroid/content/Context;Ljava/lang/Class;)V

    invoke-virtual {p0, v0}, Lcom/example/myempty/xray/MainActivity;->startActivity(Landroid/content/Intent;)V

    return-void
.end method

.method public showMazajOptions(Landroid/view/View;)V
    .locals 4

    :try_start_0
    const-string v1, "optionsOverlay"
    const-string v2, "id"
    invoke-virtual {p0}, Lcom/example/myempty/xray/MainActivity;->getPackageName()Ljava/lang/String;
    move-result-object v3
    invoke-virtual {p0, v1, v2, v3}, Lcom/example/myempty/xray/MainActivity;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I
    move-result v0
    if-nez v0, :cond_id
    const v0, 0x7f09023b
    :cond_id
    invoke-virtual {p0, v0}, Lcom/example/myempty/xray/MainActivity;->findViewById(I)Landroid/view/View;
    move-result-object v0
    if-eqz v0, :cond_0
    const/4 v1, 0x0
    invoke-virtual {v0, v1}, Landroid/view/View;->setVisibility(I)V
    :cond_0
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    return-void

    :catch_0
    return-void
.end method

.method public hideMazajOptions(Landroid/view/View;)V
    .locals 4

    :try_start_0
    const-string v1, "optionsOverlay"
    const-string v2, "id"
    invoke-virtual {p0}, Lcom/example/myempty/xray/MainActivity;->getPackageName()Ljava/lang/String;
    move-result-object v3
    invoke-virtual {p0, v1, v2, v3}, Lcom/example/myempty/xray/MainActivity;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I
    move-result v0
    if-nez v0, :cond_id
    const v0, 0x7f09023b
    :cond_id
    invoke-virtual {p0, v0}, Lcom/example/myempty/xray/MainActivity;->findViewById(I)Landroid/view/View;
    move-result-object v0
    if-eqz v0, :cond_0
    const/16 v1, 0x8
    invoke-virtual {v0, v1}, Landroid/view/View;->setVisibility(I)V
    :cond_0
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_0

    return-void

    :catch_0
    return-void
.end method

.method public openProbeTests(Landroid/view/View;)V
    .locals 3

    :try_start_0
    new-instance v0, Landroid/content/Intent;
    const-class v1, Lcom/example/myempty/xray/ProbeActivity;
    invoke-direct {v0, p0, v1}, Landroid/content/Intent;-><init>(Landroid/content/Context;Ljava/lang/Class;)V
    const-string v1, "mode"
    const-string v2, "test"
    invoke-virtual {v0, v1, v2}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;
    invoke-virtual {p0, v0}, Lcom/example/myempty/xray/MainActivity;->startActivity(Landroid/content/Intent;)V
    :try_end_0
    .catch Landroid/content/ActivityNotFoundException; {:try_start_0 .. :try_end_0} :catch_0

    return-void

    :catch_0
    return-void
.end method

.method public openProbeConfig(Landroid/view/View;)V
    .locals 3

    :try_start_0
    new-instance v0, Landroid/content/Intent;
    const-class v1, Lcom/example/myempty/xray/ProbeActivity;
    invoke-direct {v0, p0, v1}, Landroid/content/Intent;-><init>(Landroid/content/Context;Ljava/lang/Class;)V
    const-string v1, "mode"
    const-string v2, "config"
    invoke-virtual {v0, v1, v2}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;
    invoke-virtual {p0, v0}, Lcom/example/myempty/xray/MainActivity;->startActivity(Landroid/content/Intent;)V
    :try_end_0
    .catch Landroid/content/ActivityNotFoundException; {:try_start_0 .. :try_end_0} :catch_0

    return-void

    :catch_0
    return-void
.end method

.method public openProbeMenu(Landroid/view/View;)V
    .locals 3

    :try_start_0
    new-instance v0, Landroid/content/Intent;
    const-class v1, Lcom/example/myempty/xray/ProbeActivity;
    invoke-direct {v0, p0, v1}, Landroid/content/Intent;-><init>(Landroid/content/Context;Ljava/lang/Class;)V
    const-string v1, "mode"
    const-string v2, "menu"
    invoke-virtual {v0, v1, v2}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/String;)Landroid/content/Intent;
    invoke-virtual {p0, v0}, Lcom/example/myempty/xray/MainActivity;->startActivity(Landroid/content/Intent;)V
    :try_end_0
    .catch Landroid/content/ActivityNotFoundException; {:try_start_0 .. :try_end_0} :catch_0

    return-void

    :catch_0
    return-void
.end method
'''
    p.write_text(s + "\n" + method, encoding="utf-8")


def patch_zycr_alg():
    p = WORK / "smali" / "a" / "zycr.smali"
    s = p.read_text(encoding="utf-8")
    start = s.find(".method public static alg(Landroid/content/Context;)Ljava/lang/String;")
    if start < 0:
        raise SystemExit("zycr.alg not found")
    end = s.find(".end method", start)
    if end < 0:
        raise SystemExit("zycr.alg end not found")
    replacement = (
        ".method public static alg(Landroid/content/Context;)Ljava/lang/String;\n"
        "    .locals 1\n\n"
        "    const/4 v0, 0x0\n\n"
        "    return-object v0\n"
        ".end method"
    )
    s = s[:start] + replacement + s[end + len(".end method"):]
    p.write_text(s, encoding="utf-8")


def patch_raw_http_error():
    z = WORK / "smali" / "a" / "z2.smali"
    s = z.read_text(encoding="utf-8")
    if "lastBody" not in s:
        s = s.replace(
            ".field public static final ab:Ljava/util/concurrent/ExecutorService;",
            ".field public static final ab:Ljava/util/concurrent/ExecutorService;\n\n"
            ".field public static lastBody:Ljava/lang/String;",
            1,
        )
        old = (
            "invoke-static {v11}, La/v10;->readText(Ljava/io/Reader;)Ljava/lang/String;\n\n"
            "    move-result-object v0"
        )
        new = (
            "invoke-static {v11}, La/v10;->readText(Ljava/io/Reader;)Ljava/lang/String;\n\n"
            "    move-result-object v0\n\n"
            "    sput-object v0, La/z2;->lastBody:Ljava/lang/String;"
        )
        if old not in s:
            raise SystemExit("z2 readText anchor not found")
        s = s.replace(old, new, 1)
        z.write_text(s, encoding="utf-8")

    m = WORK / "smali" / "a" / "mm.smali"
    s = m.read_text(encoding="utf-8")
    start = s.find(".method public static ab(Ljava/lang/Exception;)Ljava/lang/String;")
    if start < 0:
        raise SystemExit("mm.ab not found")
    end = s.find(".end method", start)
    replacement = (
        ".method public static ab(Ljava/lang/Exception;)Ljava/lang/String;\n"
        "    .locals 2\n\n"
        "    invoke-virtual {p0}, Ljava/lang/Throwable;->getMessage()Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        "    if-nez v0, :cond_0\n\n"
        "    const-string v0, \"null\"\n\n"
        "    :cond_0\n"
        "    sget-object v1, La/z2;->lastBody:Ljava/lang/String;\n\n"
        "    if-eqz v1, :cond_1\n\n"
        "    invoke-virtual {v1}, Ljava/lang/String;->length()I\n\n"
        "    move-result v1\n\n"
        "    if-lez v1, :cond_1\n\n"
        "    new-instance v1, Ljava/lang/StringBuilder;\n\n"
        "    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V\n\n"
        "    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n\n"
        "    const-string v0, \" | BODY: \"\n\n"
        "    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n\n"
        "    sget-object v0, La/z2;->lastBody:Ljava/lang/String;\n\n"
        "    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n\n"
        "    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        "    :cond_1\n"
        "    return-object v0\n"
        ".end method"
    )
    s = s[:start] + replacement + s[end + len(".end method"):]
    m.write_text(s, encoding="utf-8")


LOGIN_COLOR_MAP = {
    (4, 7, 13): (5, 5, 7),
    (8, 17, 32): (18, 18, 22),
    (8, 18, 31): (17, 17, 22),
    (11, 22, 38): (18, 18, 22),
    (36, 64, 95): (42, 42, 51),
    (14, 26, 43): (26, 26, 32),
    (45, 212, 191): (52, 211, 153),
    (4, 35, 31): (5, 5, 7),
    (107, 126, 156): (113, 113, 122),
    (143, 163, 192): (161, 161, 170),
    (124, 141, 176): (113, 113, 122),
    (28, 58, 84): (42, 42, 51),
    (22, 50, 74): (38, 38, 46),
    (226, 232, 240): (228, 228, 231),
    (241, 247, 255): (245, 245, 245),
    (220, 230, 245): (228, 228, 231),
    (5, 12, 24): (5, 5, 7),
    (12, 24, 42): (18, 18, 22),
    (15, 42, 58): (26, 26, 32),
    (42, 74, 107): (51, 51, 61),
}

_SMALI_CONST = r"const/(?:4|16)\s+v\d+,\s*0x[0-9a-f]+"
_SMALI_GAP = r"(?:\s*\.line \d+)*\s*"
_COLOR_RGB_RE = re.compile(
    rf"(?P<c1>{_SMALI_CONST}){_SMALI_GAP}(?P<c2>{_SMALI_CONST}){_SMALI_GAP}"
    rf"(?P<c3>{_SMALI_CONST}){_SMALI_GAP}"
    rf"invoke-static \{{(?P<r>v\d+), (?P<g>v\d+), (?P<b>v\d+)\}}, "
    rf"Landroid/graphics/Color;->rgb\(III\)I"
)


def _const_value(line):
    return int(re.search(r"0x([0-9a-f]+)", line).group(1), 16)


def _const_reg(line):
    return re.search(r"v\d+", line).group(0)


def _replace_const_value(line, value):
    m = re.match(r"const/(4|16)(\s+)(v\d+),\s*0x[0-9a-f]+", line)
    kind = "4" if -8 <= value <= 7 else "16"
    return f"const/{kind}{m.group(2)}{m.group(3)}, 0x{value:x}"


def recolor_smali(path):
    def repl(m):
        consts = {}
        for key in ("c1", "c2", "c3"):
            line = m.group(key)
            consts[_const_reg(line)] = _const_value(line)
        call_regs = (m.group("r"), m.group("g"), m.group("b"))
        if any(reg not in consts for reg in call_regs):
            return m.group(0)
        old = tuple(consts[reg] for reg in call_regs)
        new = LOGIN_COLOR_MAP.get(old)
        if not new:
            return m.group(0)
        by_reg = dict(zip(call_regs, new))
        out = m.group(0)
        for key in ("c1", "c2", "c3"):
            line = m.group(key)
            reg = _const_reg(line)
            if reg in by_reg:
                out = out.replace(line, _replace_const_value(line, by_reg[reg]), 1)
        return out

    s = path.read_text(encoding="utf-8")
    path.write_text(_COLOR_RGB_RE.sub(repl, s), encoding="utf-8")


def patch_login_screen():
    p = WORK / "smali" / "a" / "n5.smali"
    s = p.read_text(encoding="utf-8")
    s = s.replace(
        'const-string v6, "\\u062a\\u0641\\u0639\\u064a\\u0644 \\u0627\\u0644\\u0627\\u0634\\u062a\\u0631\\u0627\\u0643"',
        'const-string v6, "\\u0641\\u0639\\u0644 \\u0627\\u0636\\u063a\\u0637 \\u0647\\u0646\\u0627"',
    )
    s = s.replace('"MIFTAH PRIVATE VPN"', '"MAZAJ PRIVATE VPN"')
    s = s.replace(r"\u0645\u0641\u062a\u0627\u062d", r"\u0645\u0632\u0627\u062c")
    hide_anchor = (
        "    invoke-virtual {v1, v2, v7}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V\n\n"
        "    .line 1198"
    )
    hide_code = (
        "    invoke-virtual {v1, v2, v7}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V\n\n"
        "    const/16 v7, 0x8\n\n"
        "    invoke-virtual {v2, v7}, Landroid/view/View;->setVisibility(I)V\n\n"
        "    .line 1198"
    )
    if hide_anchor not in s:
        raise SystemExit("contact button anchor not found")
    s = s.replace(hide_anchor, hide_code, 1)

    buy_anchor = (
        "    invoke-virtual {v1, v2, v6}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V\n\n"
        "    .line 1276"
    )
    buy_code = (
        "    invoke-virtual {v1, v2, v6}, Landroid/view/ViewGroup;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V\n\n"
        "    const/16 v6, 0x8\n\n"
        "    invoke-virtual {v2, v6}, Landroid/view/View;->setVisibility(I)V\n\n"
        "    .line 1276"
    )
    if buy_anchor not in s:
        raise SystemExit("buy button anchor not found")
    s = s.replace(buy_anchor, buy_code, 1)

    p.write_text(s, encoding="utf-8")
    recolor_smali(p)

    p = WORK / "smali" / "a" / "j5.smali"
    s = p.read_text(encoding="utf-8")
    s = s.replace("\\u0645\\u0641\\u062a\\u0627\\u062d VPN", "\\u0645\\u0632\\u0627\\u062c VPN")
    s = s.replace(
        "    :cond_7\n    :goto_0\n    move v9, v12",
        "    :cond_7\n    :goto_0\n    const/16 v9, 0x8",
    )
    buy_vis_old = "    :cond_b\n    invoke-virtual {p0, v12}, Landroid/view/View;->setVisibility(I)V"
    buy_vis_new = "    :cond_b\n    const/16 v12, 0x8\n\n    invoke-virtual {p0, v12}, Landroid/view/View;->setVisibility(I)V"
    if buy_vis_old not in s:
        raise SystemExit("j5 buy visibility anchor not found")
    s = s.replace(buy_vis_old, buy_vis_new, 1)
    p.write_text(s, encoding="utf-8")



CERT_HASH = "ca153fbe240b91c6305c0978f4aea196f83c8b14ce78f751207d649ae7c6ba5e"


def patch_zycr_signer():
    p = WORK / "smali" / "a" / "zycr.smali"
    s = p.read_text(encoding="utf-8")
    start = s.find(":array_0")
    if start < 0:
        raise SystemExit("zycr array_0 not found")
    a = s.find(".array-data 4", start)
    if a < 0:
        raise SystemExit("zycr array-data not found")
    b = s.find(".end array-data", a)
    if b < 0:
        raise SystemExit("zycr array end not found")
    values = "\n".join("        0x%02x" % x for x in bytes.fromhex(CERT_HASH))
    repl = ".array-data 4\n" + values + "\n    .end array-data"
    s = s[:a] + repl + s[b + len(".end array-data"):]
    p.write_text(s, encoding="utf-8")


def patch_jd0_ao():
    p = WORK / "smali" / "a" / "jd0.smali"
    s = p.read_text(encoding="utf-8")
    start = s.find(".method public static ao(Ljava/io/File;)[B")
    if start < 0:
        raise SystemExit("jd0.ao not found")
    end = s.find(".end method", start)
    if end < 0:
        raise SystemExit("jd0.ao end not found")
    cert = base64.b64encode((ROOT / "assets" / "probe_original_cert.der").read_bytes()).decode()
    repl = (
        ".method public static ao(Ljava/io/File;)[B\n"
        "    .locals 2\n\n"
        "    const-string v0, \"%s\"\n\n"
        "    const/4 v1, 0x2\n\n"
        "    invoke-static {v0, v1}, Landroid/util/Base64;->decode(Ljava/lang/String;I)[B\n\n"
        "    move-result-object v0\n\n"
        "    return-object v0\n"
        ".end method" % cert
    )
    s = s[:start] + repl + s[end + len(".end method"):]
    p.write_text(s, encoding="utf-8")


def patch_z2_atq():
    p = WORK / "smali" / "a" / "z2.smali"
    s = p.read_text(encoding="utf-8")
    start = s.find(".method public static atq(Landroid/content/Context;)Ljava/lang/String;")
    if start < 0:
        raise SystemExit("z2.atq not found")
    end = s.find(".end method", start)
    if end < 0:
        raise SystemExit("z2.atq end not found")
    replacement = (
        ".method public static atq(Landroid/content/Context;)Ljava/lang/String;\n"
        "    .locals 1\n\n"
        "    sget-object v0, La/zycr;->abh:La/l2;\n\n"
        "    invoke-interface {v0}, La/l2;->getValue()Ljava/lang/Object;\n\n"
        "    move-result-object v0\n\n"
        "    check-cast v0, Ljava/lang/String;\n\n"
        "    return-object v0\n"
        ".end method"
    )
    s = s[:start] + replacement + s[end + len(".end method"):]
    p.write_text(s, encoding="utf-8")


def patch_service_runtime_config():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "XrayVpnService.smali"
    s = p.read_text(encoding="utf-8")
    if "runtime_json" in s:
        return
    save = "    invoke-static {p0, v0}, Lcom/example/myempty/xray/XrayVpnService;->saveRuntimeConfig(Landroid/content/Context;Ljava/lang/String;)V\n"
    aca = "    invoke-static {v0}, La/nh0;->aca(Ljava/lang/String;)Ljava/lang/String;"
    ak = "    invoke-static {p1}, La/nh0;->ak(Ljava/lang/String;)Ljava/lang/String;"
    add = "    invoke-virtual {p2, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z"
    first = s.find(aca)
    if first < 0:
        raise SystemExit("service aca call not found")
    add1 = s.find(add, first)
    if add1 < 0:
        raise SystemExit("service aca add not found")
    s = s[:add1] + save + s[add1:]
    method = '''
.method public static saveRuntimeConfig(Landroid/content/Context;Ljava/lang/String;)V
    .locals 3

    const-string v0, "xray_local"

    const/4 v1, 0x0

    invoke-virtual {p0, v0, v1}, Landroid/content/Context;->getSharedPreferences(Ljava/lang/String;I)Landroid/content/SharedPreferences;

    move-result-object v0

    invoke-interface {v0}, Landroid/content/SharedPreferences;->edit()Landroid/content/SharedPreferences$Editor;

    move-result-object v0

    const-string v1, "runtime_json"

    invoke-interface {v0, v1, p1}, Landroid/content/SharedPreferences$Editor;->putString(Ljava/lang/String;Ljava/lang/String;)Landroid/content/SharedPreferences$Editor;

    move-result-object v0

    invoke-interface {v0}, Landroid/content/SharedPreferences$Editor;->apply()V

    return-void
.end method
'''
    s += method
    p.write_text(s, encoding="utf-8")


def patch_main_last_json():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "MainActivity.smali"
    s = p.read_text(encoding="utf-8")
    if "last_json" in s:
        return
    old = (
        "    :cond_8\n"
        "    invoke-virtual {v3}, Lorg/json/JSONObject;->toString()Ljava/lang/String;\n"
    )
    new = (
        "    :cond_8\n"
        "    invoke-virtual {p0}, Lcom/example/myempty/xray/MainActivity;->ailk()Landroid/content/SharedPreferences;\n"
        "    move-result-object v9\n"
        "    invoke-interface {v9}, Landroid/content/SharedPreferences;->edit()Landroid/content/SharedPreferences$Editor;\n"
        "    move-result-object v9\n"
        "    const-string v10, \"last_json\"\n"
        "    invoke-virtual {v3}, Lorg/json/JSONObject;->toString()Ljava/lang/String;\n"
        "    move-result-object v0\n"
        "    invoke-interface {v9, v10, v0}, Landroid/content/SharedPreferences$Editor;->putString(Ljava/lang/String;Ljava/lang/String;)Landroid/content/SharedPreferences$Editor;\n"
        "    move-result-object v9\n"
        "    invoke-interface {v9}, Landroid/content/SharedPreferences$Editor;->apply()V\n"
        "    invoke-virtual {v3}, Lorg/json/JSONObject;->toString()Ljava/lang/String;\n"
    )
    if old not in s:
        raise SystemExit("MainActivity abh return block not found")
    s = s.replace(old, new, 1)
    p.write_text(s, encoding="utf-8")


def patch_fh_alg():
    p = WORK / "smali" / "a" / "fh.smali"
    s = p.read_text(encoding="utf-8")
    start = s.find(".method public static final alg(Landroid/content/ContextWrapper;)Z")
    if start < 0:
        raise SystemExit("fh.alg not found")
    end = s.find(".end method", start)
    if end < 0:
        raise SystemExit("fh.alg end not found")
    replacement = (
        ".method public static final alg(Landroid/content/ContextWrapper;)Z\n"
        "    .locals 1\n\n"
        "    const/4 v0, 0x1\n\n"
        "    return v0\n"
        ".end method"
    )
    s = s[:start] + replacement + s[end + len(".end method"):]
    p.write_text(s, encoding="utf-8")


def patch_fh_acns():
    p = WORK / "smali" / "a" / "fh.smali"
    s = p.read_text(encoding="utf-8")
    start = s.find(".method public static final acns(Landroid/content/Context;Ljava/lang/String;)V")
    if start < 0:
        raise SystemExit("fh.acns not found")
    end = s.find(".end method", start)
    if end < 0:
        raise SystemExit("fh.acns end not found")
    replacement = (
        ".method public static final acns(Landroid/content/Context;Ljava/lang/String;)V\n"
        "    .locals 0\n\n"
        "    return-void\n"
        ".end method"
    )
    s = s[:start] + replacement + s[end + len(".end method"):]
    p.write_text(s, encoding="utf-8")


def patch_fh_amvb():
    p = WORK / "smali" / "a" / "fh.smali"
    s = p.read_text(encoding="utf-8")
    start = s.find(".method public static amvb(Landroid/content/Context;Ljava/lang/String;)V")
    if start < 0:
        raise SystemExit("fh.amvb not found")
    end = s.find(".end method", start)
    if end < 0:
        raise SystemExit("fh.amvb end not found")
    replacement = (
        ".method public static amvb(Landroid/content/Context;Ljava/lang/String;)V\n"
        "    .locals 0\n\n"
        "    return-void\n"
        ".end method"
    )
    s = s[:start] + replacement + s[end + len(".end method"):]
    p.write_text(s, encoding="utf-8")


def copy_assets():
    dst = WORK / "assets"
    dst.mkdir(exist_ok=True)
    for name in ("probe_original_cert.der", "probe_new_cert.der"):
        shutil.copy2(ROOT / "assets" / name, dst / name)
    drawable = WORK / "res" / "drawable"
    for name in ("ic_launcher.png", "ic_launcher_round.png"):
        shutil.copy2(ROOT / "assets" / name, drawable / name)


def main():
    patch_manifest()
    patch_version()
    patch_layout()
    patch_user_facing_strings()
    patch_theme()
    patch_zycr_alg()
    patch_raw_http_error()
    patch_login_screen()
    patch_zycr_signer()
    patch_jd0_ao()
    patch_main_smali()
    patch_main_decimal_gb()
    patch_main_resume_usage()
    patch_usage_override()
    patch_main_buttons()
    patch_pulse_red()
    patch_z2_atq()
    patch_main_last_json()
    patch_service_runtime_config()
    patch_fh_alg()
    patch_fh_acns()
    patch_fh_amvb()
    copy_assets()
    print("patched", WORK)


if __name__ == "__main__":
    main()
