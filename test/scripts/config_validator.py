#!/usr/bin/env python3
"""Heuristic validator for Miftah share links / raw JSON.

Mirrors the supported branches visible in a/nh0.java and a/fh0.java.
It is a lab aid, not the exact Java parser.
"""
import base64
import json
import re
import sys
from urllib.parse import parse_qs, unquote, urlparse

VLESS_TROJAN_TRANSPORTS = {"raw", "tcp", "http", "h2", "ws", "grpc", "xhttp", "splithttp", "httpupgrade", "kcp", "quic"}
SECURITY = {"none", "tls", "reality"}
VMESS_NETS = {"tcp", "ws", "h2", "grpc"}


def _b64(text):
    text = text.replace("-", "+").replace("_", "/")
    text += "=" * (-len(text) % 4)
    return base64.b64decode(text)


def _unwrap(text):
    if "://" in text or text.startswith("{"):
        return text
    compact = re.sub(r"\s", "", text)
    if len(compact) > 40 and re.fullmatch(r"[0-9a-fA-F]+", compact) and len(compact) % 2 == 0:
        try:
            decoded = bytes.fromhex(compact).decode()
            if "://" in decoded or decoded.startswith("{"):
                return decoded
        except Exception:
            pass
    try:
        decoded = _b64(text).decode()
        if "://" in decoded or decoded.startswith("{"):
            return decoded
    except Exception:
        pass
    return text


def validate(text):
    s = _unwrap(text.strip())
    if not s:
        return "error", "empty input"
    low = s.lower()
    if low.startswith("psiphon://"):
        return "ok", "Psiphon URI path"
    if s.startswith("{"):
        if any(k in s for k in ('"outbounds"', '"inbounds"', '"routing"', '"streamSettings"', '"protocol":"vmess"', '"protocol": "vmess"')):
            return "ok", "raw Xray JSON"
        if any(k in s for k in ('"ipAddress"', '"meekFrontingDomain"', '"meekFrontingHost"', '"meekFrontingAddresses"', '"capabilities"', '"region"')):
            return "ok", "raw Psiphon JSON"
        return "warn", "unknown JSON; fh0.ah falls back to Psiphon"
    scheme = low.split("://", 1)[0] if "://" in low else ""
    if scheme == "vless" or scheme == "trojan":
        u = urlparse(s)
        if not u.username:
            return "error", "بيانات المستخدم مفقودة"
        if not u.hostname:
            return "error", "عنوان السيرفر مفقود"
        if not (1 <= (u.port or 0) < 65536):
            return "error", "منفذ السيرفر غير صحيح"
        q = parse_qs(u.query)
        transport = (q.get("type", ["tcp"])[0] or "tcp").lower()
        security = (q.get("security", ["none"])[0] or "none").lower()
        if transport not in VLESS_TROJAN_TRANSPORTS:
            return "error", f"وسيلة النقل {transport} غير معروفة للمحوّل. استخدم JSON الأصلي"
        if security not in SECURITY:
            return "error", f"حماية {security} غير معروفة للمحوّل. استخدم JSON الأصلي"
        if security == "reality" and not q.get("pbk"):
            return "error", "REALITY يحتاج pbk"
        return "ok", f"{scheme} transport={transport} security={security}"
    if scheme == "vmess":
        payload = s.split("://", 1)[1].split("#", 1)[0]
        try:
            obj = json.loads(_b64(payload))
        except Exception:
            return "error", "بيانات سيرفر VMess غير صحيحة"
        if not obj.get("add") or not (1 <= int(obj.get("port", 0)) < 65536) or not obj.get("id"):
            return "error", "بيانات سيرفر VMess غير صحيحة"
        net = (obj.get("net") or "tcp").lower()
        if net not in VMESS_NETS:
            return "error", f"نقل VMess {net} يحتاج JSON أصلي"
        return "ok", f"vmess net={net} tls={obj.get('tls','none')}"
    if scheme == "ss":
        body = s.split("://", 1)[1].split("#", 1)[0].split("?", 1)[0]
        if "@" in body:
            user, hostport = body.rsplit("@", 1)
            if ":" in user:
                method, password = user.split(":", 1)
            else:
                try:
                    method, password = _b64(user).decode().split(":", 1)
                except Exception:
                    return "error", "رابط Shadowsocks غير صحيح"
        else:
            try:
                decoded = _b64(body).decode()
                user, hostport = decoded.rsplit("@", 1)
                method, password = user.split(":", 1)
            except Exception:
                return "error", "رابط Shadowsocks غير صحيح"
        host, _, port = hostport.rpartition(":")
        if not method or not password or not host or not port.isdigit() or not (1 <= int(port) < 65536):
            return "error", "رابط Shadowsocks غير صحيح"
        return "ok", f"ss method={method}"
    if scheme in ("socks", "http", "https"):
        return "error", "نوع الكونفك غير معروف. استخدم JSON أصلي أو vless/vmess/trojan/ss"
    return "warn", f"unknown scheme '{scheme}'; fh0.ah falls back to Psiphon"


def main():
    if len(sys.argv) > 1:
        samples = sys.argv[1:]
    else:
        samples = [
            "vless://11111111-1111-1111-1111-111111111111@example.com:443?encryption=none&security=tls&type=ws&path=%2Fws#TLS-WS",
            "vless://11111111-1111-1111-1111-111111111111@example.com:443?security=reality&pbk=abc&type=tcp#REALITY",
            "vless://11111111-1111-1111-1111-111111111111@example.com:443?security=reality&type=tcp#NO-PBK",
            "vless://11111111-1111-1111-1111-111111111111@example.com:443?type=kcp&seed=abc#KCP",
            "vless://11111111-1111-1111-1111-111111111111@example.com:443?type=unix#UNIX",
            "trojan://pass@example.com:443?security=tls&type=grpc#TROJAN",
            "ss://YWVzLTI1Ni1nY206cGFzcw==@example.com:8388#SS",
            "socks://example.com:1080#SOCKS",
            "https://example.com/sub#SUB-URL",
            "vmess://" + base64.b64encode(json.dumps({"add": "example.com", "port": "443", "id": "uuid", "net": "ws", "tls": "tls"}).encode()).decode(),
            "vmess://" + base64.b64encode(json.dumps({"add": "example.com", "port": "443", "id": "uuid", "net": "kcp"}).encode()).decode(),
            '{"outbounds":[{"protocol":"vless"}]}',
            '{"ipAddress":"1.2.3.4","region":"US"}',
            '{"foo":"bar"}',
            base64.b64encode(b"vless://11111111-1111-1111-1111-111111111111@example.com:443?security=tls&type=ws#SUB").decode(),
        ]
    for s in samples:
        status, reason = validate(s)
        print(f"{status:5} | {reason:55} | {s[:80]}")


if __name__ == "__main__":
    main()
