#!/usr/bin/env python3
"""Inspect an Android SharedPreferences dump / app-private file set offline.

Extracts last_link, activation keys, offline_license (plaintext JSON only),
and scans logs for vless/vmess/trojan/ss links. No network, no Android Keystore.

Run:
  python3 lab/prefs_inspector.py lab/fixtures/xray_local.xml
  python3 lab/prefs_inspector.py lab/fixtures --json-out /tmp/report.json
"""
import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

LINK_RE = re.compile(r"(?:vless|vmess|trojan|ss|socks)://[^\s\"'<>]+", re.I)
SENSITIVE = {"activation_code", "activation_code_enc", "offline_license_mac", "device_id_stable"}


def parse_prefs(path):
    root = ET.parse(path).getroot()
    out = {}
    for node in root:
        name = node.attrib.get("name")
        if not name:
            continue
        tag = node.tag
        if tag == "string":
            out[name] = node.text or ""
        elif tag in ("int", "long", "float"):
            out[name] = node.attrib.get("value")
        elif tag == "boolean":
            out[name] = node.attrib.get("value") == "true"
        elif tag == "set":
            out[name] = [child.text for child in node]
        else:
            out[name] = node.text or ""
    return out


def mask(value, show):
    if show or not isinstance(value, str):
        return value
    if len(value) <= 8:
        return "*" * len(value)
    return value[:4] + "..." + value[-4:]


def links_in(text):
    return LINK_RE.findall(text or "")


def inspect_prefs(path, show_secrets=False):
    prefs = parse_prefs(path)
    report = {"file": path, "keys": sorted(prefs), "findings": {}}
    for key in ("last_link", "activation_code", "activation_code_enc", "offline_license",
                "offline_license_mac", "device_id_stable", "selected_server_id",
                "selected_server", "selected_proxy", "vpn_should_run", "panel_sign_scheme",
                "catalog_json", "catalog_saved_at", "sub_pending_catalog"):
        if key in prefs:
            report["findings"][key] = mask(prefs[key], show_secrets) if key in SENSITIVE or key == "last_link" else prefs[key]

    last_link = prefs.get("last_link", "")
    if last_link:
        report["findings"]["last_link_links"] = links_in(last_link)

    catalog = prefs.get("catalog_json", "")
    if catalog:
        try:
            obj = json.loads(catalog)
            report["findings"]["catalog_json_state"] = "plaintext-json"
            report["findings"]["catalog_json_links"] = links_in(catalog)
            if isinstance(obj.get("servers"), list):
                report["findings"]["catalog_servers"] = [
                    {"id": s.get("id"), "name": s.get("name"), "config": s.get("config") if show_secrets else "[present]"}
                    for s in obj["servers"] if isinstance(s, dict)
                ]
        except Exception:
            report["findings"]["catalog_json_state"] = "not-json"

    pending = prefs.get("sub_pending_catalog", "")
    if pending:
        try:
            json.loads(pending)
            report["findings"]["sub_pending_catalog_state"] = "plaintext-json"
        except Exception:
            report["findings"]["sub_pending_catalog_state"] = "encrypted-or-not-json"

    lic = prefs.get("offline_license", "")
    if lic:
        try:
            obj = json.loads(lic)
            report["findings"]["offline_license_state"] = "plaintext-json"
            report["findings"]["offline_license_json"] = obj
            report["findings"]["offline_license_links"] = links_in(lic)
            if isinstance(obj.get("servers"), list):
                report["findings"]["servers"] = [
                    {"id": s.get("id"), "name": s.get("name"), "has_config": bool(s.get("config"))}
                    for s in obj["servers"] if isinstance(s, dict)
                ]
        except Exception:
            report["findings"]["offline_license_state"] = "encrypted-or-not-json"
            report["findings"]["offline_license_note"] = "needs Android Keystore; cannot decrypt offline"

    return report


def scan_files(root, show_secrets=False):
    hits = []
    for base, _dirs, files in os.walk(root):
        for name in files:
            path = os.path.join(base, name)
            try:
                text = open(path, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            found = links_in(text)
            if found:
                hits.append({"file": path, "links": found[:20], "count": len(found)})
    return hits


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path", help="xray_local.xml or a directory of extracted files")
    p.add_argument("--json-out")
    p.add_argument("--show-secrets", action="store_true")
    args = p.parse_args()

    if os.path.isdir(args.path):
        report = {"directory": args.path, "prefs": [], "log_hits": scan_files(args.path, args.show_secrets)}
        for name in ("xray_local.xml", "shared_prefs/xray_local.xml"):
            candidate = os.path.join(args.path, name)
            if os.path.exists(candidate):
                report["prefs"].append(inspect_prefs(candidate, args.show_secrets))
    else:
        report = inspect_prefs(args.path, args.show_secrets)

    text = json.dumps(report, ensure_ascii=False, indent=2)
    print(text)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"written: {args.json_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
