#!/usr/bin/env python3
"""Apply the in-app probe UI to a decoded Miftah APK."""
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
        "const/4 v4, 0x0\n\n"
        "    invoke-virtual {p0, v4}, Landroid/widget/ScrollView;->getChildAt(I)Landroid/view/View;\n\n"
        "    move-result-object v4\n\n"
        "    check-cast v4, Landroid/view/ViewGroup;\n\n"
        "    new-instance v5, Lcom/example/myempty/xray/ProbeView;\n\n"
        "    invoke-direct {v5, v0}, Lcom/example/myempty/xray/ProbeView;-><init>(Landroid/content/Context;)V\n\n"
        "    invoke-virtual {v4, v5}, Landroid/view/ViewGroup;->addView(Landroid/view/View;)V\n\n"
        "    "
    )
    s = s.replace(anchor, injection + anchor, 1)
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
    patch_login_screen()
    patch_z2_atq()
    patch_fh_alg()
    patch_fh_acns()
    patch_fh_amvb()
    copy_assets()
    print("patched", WORK)


if __name__ == "__main__":
    main()
