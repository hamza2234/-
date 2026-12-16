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
    s = re.sub(r"versionCode:\s*\d+", "versionCode: 86", s, count=1)
    s = re.sub(r"versionName:\s*\S+", "versionName: 8.6-mazaj", s, count=1)
    p.write_text(s, encoding="utf-8")


def patch_layout():
    p = WORK / "res" / "layout" / "activity_main.xml"
    s = p.read_text(encoding="utf-8")
    s = s.replace('android:text="تفعيل الاشتراك"', 'android:text="فعل اضغط هنا"')
    s = s.replace('android:text="تفعيل الكود"', 'android:text="فعل اضغط هنا"')
    s = s.replace('android:text="مفتاح"', 'android:text="مزاج"')
    s = s.replace('android:text="🔑"', 'android:text="✨"')
    s = s.replace('android:text="MIFTAH PRIVATE VPN"', 'android:text="MAZAJ PRIVATE VPN"')
    s = s.replace('android:text="MIFTAH v2.2"', 'android:text="MAZAJ v3.5"')
    for old, new in (
        ("#fff1f7ff", "#fffff0f6"),
        ("#ff8fa3c0", "#ffd8a7bd"),
        ("#ff34d399", "#fffb7185"),
        ("#ff6b7e9c", "#ffb07a92"),
        ("#ffb8c7e6", "#ffe7c6d4"),
        ("#ff5a6b87", "#ff9a637a"),
        ("#ff9fb0cf", "#ffd8a7bd"),
        ("#ff1c2e48", "#ff6b2a4a"),
        ("#ff04231f", "#ff3a0a1e"),
        ("#ffe6fff9", "#ffffe4ec"),
    ):
        s = s.replace(old, new)
    if "com.example.myempty.xray.ProbeView" in s:
        p.write_text(s, encoding="utf-8")
        return
    marker = '<TextView android:textSize="11.0sp" android:textColor="#ff9a637a" android:gravity="center" android:id="@id/buildTag"'
    probe = '        <com.example.myempty.xray.ProbeView android:layout_width="fill_parent" android:layout_height="wrap_content" />\n'
    if marker not in s:
        raise SystemExit("buildTag marker not found")
    s = s.replace(marker, probe + marker, 1)
    p.write_text(s, encoding="utf-8")


def patch_user_facing_strings():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "MainActivity.smali"
    s = p.read_text(encoding="utf-8")
    s = s.replace('"MIFTAH v"', '"MAZAJ v"')
    p.write_text(s, encoding="utf-8")

    p = WORK / "smali" / "a" / "um.smali"
    s = p.read_text(encoding="utf-8")
    s = s.replace('"MIFTAH VPN"', '"مزاج VPN"')
    p.write_text(s, encoding="utf-8")


def patch_theme():
    drawables = {
        "xray_bg.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <gradient android:startColor="#ff2a0a1a" android:centerColor="#ff1a0612" android:endColor="#ff3a1026" android:angle="270.0" />
</shape>
''',
        "xray_card.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <gradient android:startColor="#ff3a142a" android:endColor="#ff2a0f1f" android:angle="315.0" />
    <corners android:radius="26.0dip" />
    <stroke android:width="1.0dip" android:color="#ff6b2a4a" />
</shape>
''',
        "xray_pill.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <solid android:color="#ff3a1428" />
    <corners android:radius="40.0dip" />
    <stroke android:width="1.0dip" android:color="#ff7a2e52" />
</shape>
''',
        "xray_button.xml": '''<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true">
        <shape>
            <gradient android:startColor="#fff472b6" android:endColor="#ffe11d48" android:angle="0.0" />
            <corners android:radius="18.0dip" />
        </shape>
    </item>
    <item>
        <shape>
            <gradient android:startColor="#fffb7185" android:endColor="#ffe11d48" android:angle="0.0" />
            <corners android:radius="18.0dip" />
        </shape>
    </item>
</selector>
''',
        "xray_secondary_button.xml": '''<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true">
        <shape>
            <solid android:color="#ff4a1a32" />
            <corners android:radius="16.0dip" />
        </shape>
    </item>
    <item>
        <shape>
            <solid android:color="#ff3a1428" />
            <stroke android:width="1.0dip" android:color="#ff7a2e52" />
            <corners android:radius="16.0dip" />
        </shape>
    </item>
</selector>
''',
        "xray_input.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape xmlns:android="http://schemas.android.com/apk/res/android">
    <solid android:color="#ff2a0f1f" />
    <corners android:radius="18.0dip" />
    <stroke android:width="1.0dip" android:color="#ff6b2a4a" />
</shape>
''',
        "xray_connect_button.xml": '''<?xml version="1.0" encoding="utf-8"?>
<selector xmlns:android="http://schemas.android.com/apk/res/android">
    <item android:state_pressed="true">
        <shape android:shape="oval">
            <gradient android:startColor="#ffffc2d1" android:endColor="#fffb7185" android:angle="135.0" android:centerColor="#ffff8fb1" />
            <stroke android:width="3.0dip" android:color="#ffffd1dc" />
        </shape>
    </item>
    <item>
        <shape android:shape="oval">
            <gradient android:startColor="#fffb7185" android:endColor="#ffe11d48" android:angle="135.0" android:centerColor="#fff472b6" />
            <stroke android:width="2.0dip" android:color="#ffffc2d1" />
        </shape>
    </item>
</selector>
''',
        "xray_logo_circle.xml": '''<?xml version="1.0" encoding="utf-8"?>
<shape android:shape="oval" xmlns:android="http://schemas.android.com/apk/res/android">
    <gradient android:startColor="#ff3a1428" android:endColor="#ff2a0f1f" android:angle="135.0" />
    <stroke android:width="1.0dip" android:color="#ff7a2e52" />
</shape>
''',
    }
    for name, body in drawables.items():
        (WORK / "res" / "drawable" / name).write_text(body, encoding="utf-8")

    p = WORK / "res" / "values" / "colors.xml"
    s = p.read_text(encoding="utf-8")
    s = s.replace('<color name="accent_cyan">#ff38bdf8</color>', '<color name="accent_cyan">#fffb7185</color>')
    s = s.replace('<color name="accent_violet">#ff2dd4bf</color>', '<color name="accent_violet">#ffe11d48</color>')
    s = s.replace('<color name="card_start">#ff0e1a2b</color>', '<color name="card_start">#ff3a142a</color>')
    p.write_text(s, encoding="utf-8")

    p = WORK / "res" / "values" / "styles.xml"
    s = p.read_text(encoding="utf-8")
    s = s.replace('<item name="android:statusBarColor">#ff04070d</item>', '<item name="android:statusBarColor">#ff2a0a1a</item>')
    s = s.replace('<item name="android:navigationBarColor">#ff04070d</item>', '<item name="android:navigationBarColor">#ff2a0a1a</item>')
    p.write_text(s, encoding="utf-8")


def patch_main_smali():
    p = WORK / "smali" / "com" / "example" / "myempty" / "xray" / "MainActivity.smali"
    s = p.read_text(encoding="utf-8")
    if "openProbe" in s:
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
    (4, 7, 13): (42, 10, 26),
    (8, 17, 32): (58, 16, 38),
    (8, 18, 31): (42, 15, 31),
    (11, 22, 38): (42, 15, 31),
    (36, 64, 95): (107, 42, 74),
    (14, 26, 43): (58, 20, 42),
    (45, 212, 191): (251, 113, 133),
    (4, 35, 31): (58, 10, 30),
    (107, 126, 156): (176, 122, 146),
    (143, 163, 192): (216, 167, 189),
    (124, 141, 176): (176, 122, 146),
    (28, 58, 84): (90, 36, 64),
    (22, 50, 74): (74, 26, 50),
    (226, 232, 240): (255, 228, 236),
    (241, 247, 255): (255, 240, 246),
    (220, 230, 245): (248, 220, 232),
    (5, 12, 24): (32, 8, 20),
    (12, 24, 42): (52, 16, 34),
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
    s = s.replace(
        "const/4 v3, 0x4\n    const/4 v4, 0x7\n    const/16 v5, 0xd",
        "const/16 v3, 0x2a\n    const/16 v4, 0x0a\n    const/16 v5, 0x1a",
    )
    s = s.replace(
        "const/16 v4, 0x1f\n    const/16 v5, 0x12\n    const/16 v7, 0x8",
        "const/16 v4, 0x2a\n    const/16 v5, 0x0f\n    const/16 v7, 0x1f",
    )
    s = s.replace(
        "const/16 v5, 0x7e\n    const/16 v7, 0x9c\n    const/16 v8, 0x6b",
        "const/16 v5, 0x7a\n    const/16 v7, 0x92\n    const/16 v8, 0xb0",
    )
    s = s.replace(
        "const/16 v7, 0xb\n    const/16 v8, 0x26\n    const/16 v9, 0x16",
        "const/16 v7, 0x2a\n    const/16 v8, 0x1f\n    const/16 v9, 0x0f",
    )
    s = s.replace(
        "const/16 v8, 0x5f\n    const/16 v9, 0x40\n    const/16 v10, 0x24",
        "const/16 v8, 0x4a\n    const/16 v9, 0x2a\n    const/16 v10, 0x6b",
    )
    s = s.replace(
        "const/16 v7, 0x23\n    const/16 v10, 0x1f\n    const/4 v11, 0x4",
        "const/16 v7, 0x0a\n    const/16 v10, 0x1e\n    const/16 v11, 0x3a",
    )
    s = s.replace(
        "const/16 v6, 0xd4\n    const/16 v7, 0xbf\n    const/16 v10, 0x2d",
        "const/16 v6, 0x71\n    const/16 v7, 0x85\n    const/16 v10, 0xfb",
    )
    s = s.replace(
        "const/16 v4, 0x8\n    const/16 v5, 0x11\n    const/16 v6, 0x20",
        "const/16 v4, 0x3a\n    const/16 v5, 0x10\n    const/16 v6, 0x26",
    )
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
    anchor = "invoke-virtual {v0, p0}, Landroid/app/Activity;->setContentView(Landroid/view/View;)V"
    if anchor not in s:
        raise SystemExit("n5 setContentView anchor not found")
    injection = (
        "const/4 v12, 0x0\n\n"
        "    invoke-virtual {p0, v12}, Landroid/widget/ScrollView;->getChildAt(I)Landroid/view/View;\n\n"
        "    move-result-object v12\n\n"
        "    check-cast v12, Landroid/view/ViewGroup;\n\n"
        "    new-instance v13, Lcom/example/myempty/xray/ProbeView;\n\n"
        "    invoke-direct {v13, v0}, Lcom/example/myempty/xray/ProbeView;-><init>(Landroid/content/Context;)V\n\n"
        "    invoke-virtual {v12, v13}, Landroid/view/ViewGroup;->addView(Landroid/view/View;)V\n\n"
        "    "
    )
    s = s.replace(anchor, injection + anchor, 1)
    p.write_text(s, encoding="utf-8")
    recolor_smali(p)

    p = WORK / "smali" / "a" / "j5.smali"
    s = p.read_text(encoding="utf-8")
    s = s.replace("\\u0645\\u0641\\u062a\\u0627\\u062d VPN", "\\u0645\\u0632\\u0627\\u062c VPN")
    s = s.replace(
        "    :cond_7\n    :goto_0\n    move v9, v12",
        "    :cond_7\n    :goto_0\n    const/16 v9, 0x8",
    )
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
