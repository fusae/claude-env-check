#!/usr/bin/env python3
"""
Claude Env Check — Environment & IP Purity Diagnostic CLI
Zero-dependency Python 3 standard library tool for macOS / Windows / Linux.
Checks exit IP/ASN risk, timezone/locale fingerprint mismatch, terminal proxy
consistency, and TLS 1.3 readiness before using Claude Web or Claude Code.
"""

from __future__ import annotations

import argparse
import datetime
import json
import locale
import os
import platform
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

VERSION = "1.0.0"

ADSPOWER_URL = "https://www.adspower.net/share/YtPJkN"
ADSPOWER_CODE = "YtPJkN"

PROXY_SELLER_URL = "https://proxy-seller.com/?partner=F6F5FDFC472746E9"
PROXY_SELLER_CODE = "GXQVUA_081067"

UNSUPPORTED_COUNTRIES = {
    "CN": "China (Mainland)",
    "HK": "Hong Kong",
    "MO": "Macau",
    "RU": "Russia",
    "BY": "Belarus",
    "KP": "North Korea",
    "IR": "Iran",
    "SY": "Syria",
    "CU": "Cuba",
    "VE": "Venezuela",
}

DATACENTER_KEYWORDS = (
    "cloudflare",
    "vultr",
    "choopa",
    "digitalocean",
    "hetzner",
    "m247",
    "datacamp",
    "amazon",
    "aws",
    "google",
    "alibaba",
    "aliyun",
    "tencent",
    "oracle",
    "linode",
    "akamai",
    "ovh",
    "leaseweb",
    "contabo",
    "zenlayer",
    "dmit",
    "bandwagon",
    "it7",
    "racknerd",
    "microsoft",
    "azure",
    "fastly",
    "gcore",
    "packethub",
    "tzulo",
    "hostinger",
    "hosting",
    "datacenter",
    "data center",
    "vps",
    "cloud",
    "server",
)

IP_ENDPOINTS = (
    ("ipwho.is", "https://ipwho.is/"),
    ("ipapi.co", "https://ipapi.co/json/"),
    ("ipinfo.io", "https://ipinfo.io/json"),
)


class Colors:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        if not self.enabled:
            return text
        return f"\033[{code}m{text}\033[0m"

    def bold(self, text: str) -> str:
        return self._wrap("1", text)

    def dim(self, text: str) -> str:
        return self._wrap("2", text)

    def red(self, text: str) -> str:
        return self._wrap("31;1", text)

    def green(self, text: str) -> str:
        return self._wrap("32;1", text)

    def yellow(self, text: str) -> str:
        return self._wrap("33;1", text)

    def blue(self, text: str) -> str:
        return self._wrap("34;1", text)

    def cyan(self, text: str) -> str:
        return self._wrap("36;1", text)

    def magenta(self, text: str) -> str:
        return self._wrap("35;1", text)


def _enable_windows_ansi() -> None:
    if platform.system() != "Windows":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_ulong()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _normalize_ip_payload(source: str, data: Dict[str, Any]) -> Dict[str, Any]:
    if source == "ipwho.is":
        conn = data.get("connection") or {}
        tz = data.get("timezone") or {}
        return {
            "source": source,
            "ip": str(data.get("ip") or ""),
            "country_code": str(data.get("country_code") or "").upper(),
            "country": str(data.get("country") or ""),
            "region": str(data.get("region") or ""),
            "city": str(data.get("city") or ""),
            "isp": str(conn.get("isp") or conn.get("org") or ""),
            "org": str(conn.get("org") or conn.get("isp") or ""),
            "asn": str(conn.get("asn") or ""),
            "timezone": str(tz.get("id") or ""),
            "utc_offset_sec": tz.get("offset") if isinstance(tz.get("offset"), int) else None,
        }
    if source == "ipapi.co":
        offset_str = str(data.get("utc_offset") or "")
        offset_sec = _parse_utc_offset_str(offset_str)
        return {
            "source": source,
            "ip": str(data.get("ip") or ""),
            "country_code": str(data.get("country_code") or "").upper(),
            "country": str(data.get("country_name") or ""),
            "region": str(data.get("region") or ""),
            "city": str(data.get("city") or ""),
            "isp": str(data.get("org") or ""),
            "org": str(data.get("org") or ""),
            "asn": str(data.get("asn") or ""),
            "timezone": str(data.get("timezone") or ""),
            "utc_offset_sec": offset_sec,
        }
    # ipinfo.io
    org = str(data.get("org") or "")
    asn = ""
    if org.startswith("AS"):
        parts = org.split(" ", 1)
        asn = parts[0]
    return {
        "source": source,
        "ip": str(data.get("ip") or ""),
        "country_code": str(data.get("country") or "").upper(),
        "country": str(data.get("country") or ""),
        "region": str(data.get("region") or ""),
        "city": str(data.get("city") or ""),
        "isp": org,
        "org": org,
        "asn": asn,
        "timezone": str(data.get("timezone") or ""),
        "utc_offset_sec": None,
    }


def _parse_utc_offset_str(raw: str) -> Optional[int]:
    raw = raw.strip()
    if not raw or len(raw) < 5 or raw[0] not in "+-":
        return None
    sign = 1 if raw[0] == "+" else -1
    digits = raw[1:].replace(":", "")
    if len(digits) != 4 or not digits.isdigit():
        return None
    hours = int(digits[:2])
    mins = int(digits[2:])
    return sign * (hours * 3600 + mins * 60)


def fetch_ip_info(timeout: float = 6.0) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    errors: List[str] = []
    headers = {
        "User-Agent": f"claude-env-check/{VERSION} (+https://github.com/fusae/claude-env-check)",
        "Accept": "application/json",
    }
    for source, url in IP_ENDPOINTS:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                data = json.loads(raw)
                if source == "ipwho.is" and data.get("success") is False:
                    errors.append(f"{source}: {data.get('message', 'lookup failed')}")
                    continue
                if source == "ipapi.co" and data.get("error"):
                    errors.append(f"{source}: {data.get('reason', 'lookup failed')}")
                    continue
                normalized = _normalize_ip_payload(source, data)
                if normalized.get("ip"):
                    return normalized, errors
                errors.append(f"{source}: empty IP payload")
        except (urllib.error.URLError, TimeoutError, socket.timeout, json.JSONDecodeError, OSError) as exc:
            errors.append(f"{source}: {exc}")
    return None, errors


def get_local_tz_and_locale() -> Dict[str, Any]:
    now_local = datetime.datetime.now().astimezone()
    offset = now_local.utcoffset() or datetime.timedelta(0)
    offset_sec = int(offset.total_seconds())
    tz_name = now_local.tzname() or ""
    iana_tz = os.environ.get("TZ", "").strip()
    if not iana_tz and os.path.islink("/etc/localtime"):
        try:
            target = os.readlink("/etc/localtime")
            if "zoneinfo/" in target:
                iana_tz = target.split("zoneinfo/", 1)[1]
        except OSError:
            pass
    try:
        loc_lang, _ = locale.getlocale()
    except Exception:
        loc_lang = None
    if not loc_lang:
        loc_lang = os.environ.get("LANG") or os.environ.get("LC_ALL") or "unknown"
    return {
        "offset_sec": offset_sec,
        "offset_label": _format_utc_offset(offset_sec),
        "tz_name": tz_name,
        "iana_tz": iana_tz or tz_name or "Unknown",
        "locale": str(loc_lang),
    }


def _format_utc_offset(offset_sec: Optional[int]) -> str:
    if offset_sec is None:
        return "Unknown"
    sign = "+" if offset_sec >= 0 else "-"
    total_mins = abs(offset_sec) // 60
    hours, mins = divmod(total_mins, 60)
    return f"UTC{sign}{hours:02d}:{mins:02d}"


def check_ip_purity(ip_info: Optional[Dict[str, Any]], errors: List[str]) -> Dict[str, Any]:
    if not ip_info:
        return {
            "id": "ip_purity",
            "title": "出口 IP 归属地与机房/共享节点识别",
            "status": "WARN",
            "deduction": 25,
            "need_proxy": True,
            "summary": "无法获取出口 IP 信息（网络超时或接口受限）",
            "details": [
                f"尝试接口失败: {'; '.join(errors) if errors else 'unknown error'}",
                "请检查当前网络连通性或终端代理配置后重试。",
            ],
        }

    cc = ip_info.get("country_code", "")
    country = ip_info.get("country", "")
    city = ip_info.get("city", "")
    isp = ip_info.get("isp", "")
    org = ip_info.get("org", "")
    asn = ip_info.get("asn", "")
    ip_addr = ip_info.get("ip", "")
    haystack = f"{isp} {org} {asn}".lower()

    matched_dc = [kw for kw in DATACENTER_KEYWORDS if kw in haystack]
    is_unsupported = cc in UNSUPPORTED_COUNTRIES

    details = [
        f"出口 IP: {ip_addr}  (数据源: {ip_info.get('source', 'unknown')})",
        f"归属地: {country} ({cc}) {city}".strip(),
        f"ASN / ISP: {asn or 'N/A'} | {isp or org or 'Unknown'}",
    ]

    if is_unsupported:
        return {
            "id": "ip_purity",
            "title": "出口 IP 归属地与机房/共享节点识别",
            "status": "HIGH_RISK",
            "deduction": 45,
            "need_proxy": True,
            "summary": f"高危！当前出口位于 Anthropic 不支持地区 ({cc} - {UNSUPPORTED_COUNTRIES[cc]})",
            "details": details + [
                "风险说明: 在不支持地区直接登录/调用极易触发秒封或 403 拦截。",
            ],
        }

    if matched_dc:
        return {
            "id": "ip_purity",
            "title": "出口 IP 归属地与机房/共享节点识别",
            "status": "HIGH_RISK",
            "deduction": 35,
            "need_proxy": True,
            "summary": f"高危！疑似机房/机场共享节点（命中特征: {', '.join(matched_dc[:3])}）",
            "details": details + [
                "风险说明: 机场/VPS 机房 IP 属于“万人骑”高风险段，Anthropic 风控极易连坐封号。",
            ],
        }

    return {
        "id": "ip_purity",
        "title": "出口 IP 归属地与机房/共享节点识别",
        "status": "PASS",
        "deduction": 0,
        "need_proxy": False,
        "summary": f"通过：出口地区 ({cc}) 支持且未命中常见机房 ASN 关键字",
        "details": details + [
            "提示: 仍建议确保该 IP 为独享固定住宅/ISP 节点，避免多人共享或频繁跨国跳变。",
        ],
    }


def check_timezone_locale(
    local_env: Dict[str, Any], ip_info: Optional[Dict[str, Any]]
) -> Dict[str, Any]:
    local_offset = local_env["offset_sec"]
    local_tz = local_env["iana_tz"]
    local_loc = local_env["locale"]

    if not ip_info:
        return {
            "id": "tz_locale",
            "title": "本机时区/语言 vs 出口 IP 时区一致性",
            "status": "WARN",
            "deduction": 10,
            "need_adspower": True,
            "summary": "无法比对出口时区（缺少出口 IP 数据）",
            "details": [
                f"本机时区: {local_tz} ({local_env['offset_label']}) | 系统语言: {local_loc}",
            ],
        }

    ip_tz = ip_info.get("timezone") or "Unknown"
    ip_offset = ip_info.get("utc_offset_sec")
    ip_cc = ip_info.get("country_code") or ""

    details = [
        f"本机环境: 时区 {local_tz} ({local_env['offset_label']}) | 语言 {local_loc}",
        f"出口 IP : 时区 {ip_tz} ({_format_utc_offset(ip_offset)}) | 地区 {ip_cc}",
    ]

    mismatch_reasons: List[str] = []
    if ip_offset is not None and ip_offset != local_offset:
        diff_hours = abs(ip_offset - local_offset) / 3600.0
        mismatch_reasons.append(f"时区偏移相差 {diff_hours:g} 小时")
    elif ip_tz != "Unknown" and local_tz != "Unknown" and ip_tz != local_tz:
        # Only flag name mismatch if offsets unknown or continents clearly differ
        if ip_tz.split("/")[0] != local_tz.split("/")[0]:
            mismatch_reasons.append(f"时区区域不一致 ({local_tz} vs {ip_tz})")

    loc_lower = local_loc.lower()
    if ("zh" in loc_lower or "cn" in loc_lower) and ip_cc not in ("", "CN", "HK", "TW", "MO", "SG"):
        mismatch_reasons.append(f"系统语言为中文 ({local_loc}) 而出口位于 {ip_cc}")

    if mismatch_reasons:
        return {
            "id": "tz_locale",
            "title": "本机时区/语言 vs 出口 IP 时区一致性",
            "status": "HIGH_RISK",
            "deduction": 25,
            "need_adspower": True,
            "summary": f"穿帮风险！{'；'.join(mismatch_reasons)}",
            "details": details + [
                "风险说明: 普通浏览器会通过 Intl/Date API 与 WebRTC 暴露真实物理时区与语言，与海外 IP 严重冲突。",
            ],
        }

    return {
        "id": "tz_locale",
        "title": "本机时区/语言 vs 出口 IP 时区一致性",
        "status": "PASS",
        "deduction": 0,
        "need_adspower": False,
        "summary": "通过：本机时区/语言与出口 IP 基本一致",
        "details": details,
    }


def check_proxy_env(env: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    environ = env if env is not None else dict(os.environ)
    keys = ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy")
    found = {k: environ[k] for k in keys if environ.get(k, "").strip()}
    no_proxy = environ.get("NO_PROXY") or environ.get("no_proxy") or ""

    has_https = bool(found.get("HTTPS_PROXY") or found.get("https_proxy") or found.get("ALL_PROXY") or found.get("all_proxy"))
    has_http = bool(found.get("HTTP_PROXY") or found.get("http_proxy") or found.get("ALL_PROXY") or found.get("all_proxy"))

    if not found:
        return {
            "id": "proxy_env",
            "title": "终端环境变量代理一致性检查",
            "status": "WARN",
            "deduction": 15,
            "need_proxy": False,
            "summary": "未检测到终端代理环境变量（HTTPS_PROXY / HTTP_PROXY / ALL_PROXY）",
            "details": [
                "常见踩坑: 浏览器插件走了代理，但终端运行 Claude Code / API 脚本却裸连，瞬间漏出本机真实 IP！",
                "若你已开启全局 TUN 虚拟网卡模式可忽略；否则请务必在终端导出代理变量。",
            ],
        }

    details = [f"已配置变量: {', '.join(f'{k}={v}' for k, v in found.items())}"]
    if no_proxy:
        details.append(f"NO_PROXY: {no_proxy}")

    if not has_https or not has_http:
        return {
            "id": "proxy_env",
            "title": "终端环境变量代理一致性检查",
            "status": "WARN",
            "deduction": 10,
            "need_proxy": False,
            "summary": "代理变量配置不完整（建议同时设置 HTTP_PROXY 与 HTTPS_PROXY）",
            "details": details,
        }

    return {
        "id": "proxy_env",
        "title": "终端环境变量代理一致性检查",
        "status": "PASS",
        "deduction": 0,
        "need_proxy": False,
        "summary": "通过：终端代理环境变量已完整配置",
        "details": details,
    }


def check_tls_and_connectivity(selftest_mock: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if selftest_mock is not None:
        openssl_ver = selftest_mock["openssl_version"]
        has_tls13 = selftest_mock["has_tls13"]
        probe_ok = selftest_mock["probe_ok"]
        probe_detail = selftest_mock["probe_detail"]
    else:
        openssl_ver = ssl.OPENSSL_VERSION
        has_tls13 = bool(getattr(ssl, "HAS_TLSv1_3", False))
        probe_ok, probe_detail = _probe_anthropic_tls(timeout=5.0)

    details = [
        f"Python OpenSSL: {openssl_ver}",
        f"TLS 1.3 支持: {'是 (Supported)' if has_tls13 else '否 (Unsupported)'}",
        f"Anthropic TLS 握手探测: {probe_detail}",
    ]

    if not has_tls13:
        return {
            "id": "tls_check",
            "title": "TLS 版本与连通性自检",
            "status": "HIGH_RISK",
            "deduction": 15,
            "summary": "当前 OpenSSL 不支持 TLS 1.3，容易被 Cloudflare / WAF 识别为异常旧客户端",
            "details": details,
        }

    if not probe_ok:
        return {
            "id": "tls_check",
            "title": "TLS 版本与连通性自检",
            "status": "WARN",
            "deduction": 10,
            "summary": "本地支持 TLS 1.3，但直连 api.anthropic.com 握手异常",
            "details": details,
        }

    return {
        "id": "tls_check",
        "title": "TLS 版本与连通性自检",
        "status": "PASS",
        "deduction": 0,
        "summary": "通过：TLS 1.3 就绪且 Anthropic 网关握手正常",
        "details": details,
    }


def _probe_anthropic_tls(timeout: float = 5.0) -> Tuple[bool, str]:
    host = "api.anthropic.com"
    port = 443
    # Respect HTTP(S) proxy if configured via urllib HEAD request, else direct TLS socket
    has_proxy = any(
        os.environ.get(k, "").strip()
        for k in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy")
    )
    start = time.monotonic()
    if has_proxy:
        req = urllib.request.Request(f"https://{host}/", method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                ms = int((time.monotonic() - start) * 1000)
                return True, f"经代理连通 (HTTP {resp.status}, {ms}ms)"
        except urllib.error.HTTPError as exc:
            # 401/403/404 from Anthropic gateway still proves TLS + connectivity succeeded
            ms = int((time.monotonic() - start) * 1000)
            return True, f"经代理连通 (HTTP {exc.code}, {ms}ms)"
        except Exception as exc:
            return False, f"经代理连接失败: {exc}"

    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                ms = int((time.monotonic() - start) * 1000)
                proto = ssock.version() or "Unknown"
                return True, f"直连握手成功 ({proto}, {ms}ms)"
    except Exception as exc:
        return False, f"直连失败: {exc}"


def evaluate_report(
    ip_info: Optional[Dict[str, Any]],
    ip_errors: List[str],
    local_env: Dict[str, Any],
    proxy_env_map: Optional[Dict[str, str]] = None,
    tls_mock: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    checks = [
        check_ip_purity(ip_info, ip_errors),
        check_timezone_locale(local_env, ip_info),
        check_proxy_env(proxy_env_map),
        check_tls_and_connectivity(tls_mock),
    ]
    total_deduction = sum(int(c.get("deduction", 0)) for c in checks)
    score = max(0, min(100, 100 - total_deduction))

    if score >= 85:
        grade = "安全 (LOW RISK)"
    elif score >= 60:
        grade = "存在隐患 (MEDIUM RISK)"
    else:
        grade = "极高封号风险 (HIGH RISK)"

    need_proxy = any(bool(c.get("need_proxy")) for c in checks)
    need_adspower = any(bool(c.get("need_adspower")) for c in checks)

    return {
        "version": VERSION,
        "score": score,
        "grade": grade,
        "checks": checks,
        "recommendations": {
            "need_proxy": need_proxy,
            "need_adspower": need_adspower,
            "proxy_seller": {"url": PROXY_SELLER_URL, "code": PROXY_SELLER_CODE},
            "adspower": {"url": ADSPOWER_URL, "code": ADSPOWER_CODE},
        },
    }


def render_report(report: Dict[str, Any], colors: Colors, selftest: bool = False) -> None:
    line = "=" * 68
    thin = "-" * 68

    print()
    print(colors.cyan(line))
    title = f"  Claude Env Check 环境纯净度与防封自检工具 v{VERSION}"
    if selftest:
        title += "  [SELFTEST 离线模拟]"
    print(colors.bold(title))
    print(colors.dim(f"  OS: {platform.system()} {platform.release()} | Python {platform.python_version()}"))
    print(colors.cyan(line))

    for idx, chk in enumerate(report["checks"], start=1):
        status = chk["status"]
        if status == "PASS":
            badge = colors.green("[ PASS ]")
        elif status == "WARN":
            badge = colors.yellow("[ WARN ]")
        else:
            badge = colors.red("[ RISK ]")

        deduct = f" (-{chk['deduction']}分)" if chk["deduction"] else ""
        heading = f"{idx}. {chk['title']}"
        print(f"\n{badge} {colors.bold(heading)}{colors.dim(deduct)}")
        print(f"         结论: {chk['summary']}")
        for d in chk["details"]:
            print(f"         • {colors.dim(d)}")

    score = report["score"]
    grade = report["grade"]
    if score >= 85:
        score_str = colors.green(f"{score} / 100  —  {grade}")
    elif score >= 60:
        score_str = colors.yellow(f"{score} / 100  —  {grade}")
    else:
        score_str = colors.red(f"{score} / 100  —  {grade}")

    print(f"\n{colors.cyan(thin)}")
    print(f"  {colors.bold('综合安全评分:')} {score_str}")
    print(colors.cyan(thin))

    recs = report["recommendations"]
    if recs["need_proxy"] or recs["need_adspower"]:
        print(f"\n{colors.magenta('>>> 针对性防封修复方案（按检测风险生成） <<<')}")

        if recs["need_proxy"]:
            print(f"\n  {colors.red('★ [修复项 1] 替换万人骑机房/不支持地区 IP → 独享静态住宅 ISP 原生 IP')}")
            print("    原因: 机场共享节点与云厂商 ASN 是 Claude 秒封头号杀手，必须换用独享静态 ISP IP。")
            print(f"    推荐入口 (Proxy-Seller): {colors.cyan(PROXY_SELLER_URL)}")
            print(f"    专属优惠折扣码: {colors.yellow(PROXY_SELLER_CODE)}  (下单直接减免)")

        if recs["need_adspower"]:
            print(f"\n  {colors.yellow('★ [修复项 2] 解决时区/语言/WebRTC 指纹穿帮 → 指纹浏览器环境隔离')}")
            print("    原因: 普通 Chrome 会泄露真实物理时区与硬件指纹，多号登录更易触发关联连坐。")
            print(f"    推荐入口 (AdsPower):     {colors.cyan(ADSPOWER_URL)}")
            print(f"    专属注册推荐码: {colors.yellow(ADSPOWER_CODE)}  (自动匹配代理时区 + 独立容器隔离)")
    else:
        print(f"\n  {colors.green('✔ 当前基础环境表现良好！')}")
        print("  如需长期稳定养号 / 多号防关联，仍建议搭配：")
        print(f"    • 独享静态住宅 ISP (Proxy-Seller): {colors.cyan(PROXY_SELLER_URL)}  折扣码: {colors.yellow(PROXY_SELLER_CODE)}")
        print(f"    • 指纹浏览器隔离 (AdsPower):       {colors.cyan(ADSPOWER_URL)}  推荐码: {colors.yellow(ADSPOWER_CODE)}")

    print(f"\n  🌐 浏览器 WebRTC / 住宅 IP / Stripe 风险在线自检: {colors.cyan('https://envguard.dev/zh/?ref=cli')}")
    print(f"     English scanner: {colors.cyan('https://envguard.dev/?ref=cli')}")
    print()


def run_selftest(colors: Colors, as_json: bool = False) -> int:
    # 1. Primary high-risk scenario (datacenter IP + CN timezone/locale mismatch + missing proxy + TLS 1.3 OK)
    mock_ip_risk = {
        "source": "mock-selftest",
        "ip": "45.76.123.45",
        "country_code": "US",
        "country": "United States",
        "region": "California",
        "city": "Los Angeles",
        "isp": "The Constant Company, LLC (Vultr / Choopa)",
        "org": "Choopa, LLC",
        "asn": "AS20473",
        "timezone": "America/Los_Angeles",
        "utc_offset_sec": -28800,
    }
    mock_local_cn = {
        "offset_sec": 28800,
        "offset_label": "UTC+08:00",
        "tz_name": "CST",
        "iana_tz": "Asia/Shanghai",
        "locale": "zh_CN",
    }
    mock_tls_ok = {
        "openssl_version": ssl.OPENSSL_VERSION,
        "has_tls13": True,
        "probe_ok": True,
        "probe_detail": "模拟握手成功 (TLSv1.3, 42ms)",
    }

    risk_report = evaluate_report(
        ip_info=mock_ip_risk,
        ip_errors=[],
        local_env=mock_local_cn,
        proxy_env_map={},
        tls_mock=mock_tls_ok,
    )

    # 2. Verify all remaining branches offline (unsupported region, clean residential pass, legacy TLS)
    unsupported_res = check_ip_purity(
        {
            "source": "mock",
            "ip": "114.114.114.114",
            "country_code": "CN",
            "country": "China",
            "city": "Beijing",
            "isp": "China Telecom",
            "org": "ChinaNet",
            "asn": "AS4134",
            "timezone": "Asia/Shanghai",
            "utc_offset_sec": 28800,
        },
        [],
    )
    clean_report = evaluate_report(
        ip_info={
            "source": "mock",
            "ip": "73.162.10.22",
            "country_code": "US",
            "country": "United States",
            "city": "San Jose",
            "isp": "Comcast Cable Communications",
            "org": "Comcast Cable",
            "asn": "AS7922",
            "timezone": "America/Los_Angeles",
            "utc_offset_sec": -28800,
        },
        ip_errors=[],
        local_env={
            "offset_sec": -28800,
            "offset_label": "UTC-08:00",
            "tz_name": "PST",
            "iana_tz": "America/Los_Angeles",
            "locale": "en_US",
        },
        proxy_env_map={
            "HTTPS_PROXY": "http://127.0.0.1:7890",
            "HTTP_PROXY": "http://127.0.0.1:7890",
        },
        tls_mock=mock_tls_ok,
    )
    legacy_tls = check_tls_and_connectivity(
        {
            "openssl_version": "OpenSSL 1.0.2k",
            "has_tls13": False,
            "probe_ok": False,
            "probe_detail": "模拟旧版 TLS",
        }
    )

    assert risk_report["score"] < 60, f"Expected high-risk score < 60, got {risk_report['score']}"
    assert risk_report["recommendations"]["need_proxy"] is True
    assert risk_report["recommendations"]["need_adspower"] is True
    assert unsupported_res["status"] == "HIGH_RISK"
    assert clean_report["score"] == 100, f"Expected clean score 100, got {clean_report['score']}"
    assert legacy_tls["status"] == "HIGH_RISK"

    if as_json:
        print(
            json.dumps(
                {
                    "selftest": "passed",
                    "branches_verified": [
                        "datacenter_ip_risk",
                        "unsupported_region_cn",
                        "tz_locale_mismatch",
                        "missing_proxy_env",
                        "clean_residential_100",
                        "legacy_tls_fail",
                    ],
                    "sample_report": risk_report,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    render_report(risk_report, colors, selftest=True)
    print(
        colors.green(
            "[SELFTEST PASSED] 全部分支离线验证通过: 机房IP高危 / 不支持地区(CN) / 时区语言穿帮 / 终端代理缺失 / 纯净住宅100分 / 旧版TLS拦截。"
        )
    )
    return 0


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="check_env.py",
        description="Claude 防封环境与 IP 纯净度零依赖诊断工具 (Python 3 标准库)",
    )
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="使用内置模拟数据离线跑通全部分支检测并返回退出码 0",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 格式输出诊断结果",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="禁用终端彩色输出",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=6.0,
        help="网络探测超时时间（秒，默认 6.0）",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    _configure_stdio()
    _enable_windows_ansi()
    args = parse_args(argv)
    use_color = (not args.no_color) and (not args.json) and sys.stdout.isatty()
    if args.selftest and not args.no_color and not args.json:
        use_color = True
    colors = Colors(enabled=use_color)

    if args.selftest:
        return run_selftest(colors, as_json=args.json)

    ip_info, ip_errors = fetch_ip_info(timeout=args.timeout)
    local_env = get_local_tz_and_locale()
    report = evaluate_report(ip_info=ip_info, ip_errors=ip_errors, local_env=local_env)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        render_report(report, colors, selftest=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
