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
    if "ProbeActivity" in s:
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


def patch_layout():
    p = WORK / "res" / "layout" / "activity_main.xml"
    s = p.read_text(encoding="utf-8")
    s = s.replace('android:text="تفعيل الاشتراك"', 'android:text="فعل اضغط هنا"')
    s = s.replace('android:text="تفعيل الكود"', 'android:text="فعل اضغط هنا"')
    if "com.example.myempty.xray.ProbeView" in s:
        p.write_text(s, encoding="utf-8")
        return
    marker = '<TextView android:textSize="11.0sp" android:textColor="#ff5a6b87" android:gravity="center" android:id="@id/buildTag"'
    probe = '        <com.example.myempty.xray.ProbeView android:layout_width="fill_parent" android:layout_height="wrap_content" />\n'
    if marker not in s:
        raise SystemExit("buildTag marker not found")
    s = s.replace(marker, probe + marker, 1)
    s = s.replace('android:text="تفعيل الاشتراك"', 'android:text="فعل اضغط هنا"')
    s = s.replace('android:text="تفعيل الكود"', 'android:text="فعل اضغط هنا"')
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


def patch_login_screen():
    p = WORK / "smali" / "a" / "n5.smali"
    s = p.read_text(encoding="utf-8")
    s = s.replace(
        'const-string v6, "\\u062a\\u0641\\u0639\\u064a\\u0644 \\u0627\\u0644\\u0627\\u0634\\u062a\\u0631\\u0627\\u0643"',
        'const-string v6, "\\u0641\\u0639\\u0644 \\u0627\\u0636\\u063a\\u0637 \\u0647\\u0646\\u0627"',
    )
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
    old1 = (
        "    invoke-static {v0}, La/nh0;->aca(Ljava/lang/String;)Ljava/lang/String;\n"
        "    move-result-object v0\n"
        "    invoke-virtual {p2, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n"
    )
    new1 = (
        "    invoke-static {v0}, La/nh0;->aca(Ljava/lang/String;)Ljava/lang/String;\n"
        "    move-result-object v0\n"
        "    invoke-static {p0, v0}, Lcom/example/myempty/xray/XrayVpnService;->saveRuntimeConfig(Landroid/content/Context;Ljava/lang/String;)V\n"
        "    invoke-virtual {p2, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n"
    )
    old2 = (
        "    invoke-static {p1}, La/nh0;->ak(Ljava/lang/String;)Ljava/lang/String;\n"
        "    move-result-object v0\n"
        "    invoke-virtual {p2, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n"
    )
    new2 = (
        "    invoke-static {p1}, La/nh0;->ak(Ljava/lang/String;)Ljava/lang/String;\n"
        "    move-result-object v0\n"
        "    invoke-static {p0, v0}, Lcom/example/myempty/xray/XrayVpnService;->saveRuntimeConfig(Landroid/content/Context;Ljava/lang/String;)V\n"
        "    invoke-virtual {p2, v0}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z\n"
    )
    if old1 not in s:
        raise SystemExit("service aca block not found")
    if old2 not in s:
        raise SystemExit("service ak block not found")
    s = s.replace(old1, new1, 1).replace(old2, new2, 1)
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


def main():
    patch_layout()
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
