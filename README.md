# 🛡️ Claude Env Check — Claude 账号防封与环境纯净度自检工具

[![在线环境检测](https://img.shields.io/badge/在线防封检测-envguard.dev%2Fzh-10b981?style=flat-square)](https://envguard.dev/zh/?ref=github)
[![English Scanner](https://img.shields.io/badge/English_Scanner-envguard.dev-0ea5e9?style=flat-square)](https://envguard.dev/?ref=github)

> 🌐 **配套在线浏览器防封体检站（免登录、3 秒出结果）**：本 CLI 负责排查**终端 Shell 出口与代理变量**；如果你想在浏览器里一键排查 **静态住宅 IP 真假（ISP vs 机房 ASN）、WebRTC 真实公网 IP 泄露、时区冲突、浏览器指纹自动化信号**，以及一键复制 **美国 0% 免税州账单邮编（OR / DE / MT / NH）**，请直接访问 **[AI Env Guard 中文站（envguard.dev/zh/）](https://envguard.dev/zh/?ref=github)**（支持一键复制不含真实 IP 的脱敏报告；英文版：[envguard.dev](https://envguard.dev/?ref=github)）。

> **Zero-dependency Python 3 diagnostic CLI to audit your IP purity, timezone/locale fingerprint, terminal proxy consistency, and TLS 1.3 readiness before using Claude Web or Claude Code.**
>
> 专为刚被封号、准备开通 Claude Pro / Max 或折腾 Claude Code 的开发者打造的 **30 秒极速防封自检脚本**：纯 Python 3 标准库编写，**无需 `pip install` 任何第三方依赖**，macOS / Windows / Linux 拿来即跑！

---

## ⚡ 30 秒极速自检（零依赖）

```bash
git clone https://github.com/fusae/claude-env-check.git
cd claude-env-check
python3 check_env.py
```

不想克隆仓库？直接下载单文件运行：

```bash
curl -fsSL https://raw.githubusercontent.com/fusae/claude-env-check/main/check_env.py -o check_env.py && python3 check_env.py
```

离线体验完整报告效果（自测模式）：

```bash
python3 check_env.py --selftest
```

### 🔍 脚本会帮你查出什么？
1. **出口 IP 归属地与机房/机场节点识别**：自动识别不支持地区（CN/HK/RU 等）及常见机房/云厂商 ASN（Cloudflare / Vultr / Choopa / DigitalOcean / Hetzner / M247 / AWS / Google / Alibaba / Tencent 等），揪出“万人骑”高危节点。
2. **本机时区/语言 vs 出口 IP 时区穿帮检测**：揭示普通 Chrome 暴露 `Asia/Shanghai` + `zh_CN` 却挂着美国 IP 导致的指纹矛盾。
3. **终端代理环境变量一致性检查**：排查「浏览器插件走了代理，但终端跑 Claude Code 裸连漏出真实 IP」的经典封号坑。
4. **TLS 1.3 版本与 Anthropic 网关连通性自检**：确认 OpenSSL 与 TLS 握手正常，避免被 Cloudflare WAF 误判为异常客户端。

---

## 🌐 配套在线浏览器防封体检站（AI Env Guard · envguard.dev）

`claude-env-check` 覆盖**终端 / CLI 层**，而浏览器层的 **WebRTC 公网 IP 泄露、Canvas/WebGL 硬件信号与 Stripe 结账风控** 建议配合在线免登录工具 **[AI Env Guard（envguard.dev/zh/）](https://envguard.dev/zh/?ref=github)** 一起做双层排查：

| 常见场景 / 痛点 | 直达检测与排查页（免登录） | 核心检测内容 |
| :--- | :--- | :--- |
| **综合环境自检** | [envguard.dev/zh/](https://envguard.dev/zh/?ref=github) | 出口 IP ASN + WebRTC + 时区 + 硬件信号 + 免税州参考 |
| **Claude 注册秒封 / 停用** | [Claude 封号排查](https://envguard.dev/zh/claude-ban-check/?ref=github) | 机房/共享 VPN ASN、WebRTC 泄露、浏览器指纹隔离 |
| **Claude Code 提示 Region not supported** | [Claude Code 终端检测](https://envguard.dev/zh/claude-code-proxy-test/?ref=github) | 浏览器与终端代理一致性排查（与本工具配套使用） |
| **Stripe 绑卡拒付（Claude Pro / Cursor）** | [Stripe 拒付排查](https://envguard.dev/zh/stripe-decline-check/?ref=github) | Stripe Radar 风控信号 + 美国 0% 免税州（OR/DE/MT/NH） |
| **验证「真住宅 IP」还是「伪住宅机房」** | [住宅 IP 真假检测](https://envguard.dev/zh/isp-vs-datacenter-ip/?ref=github) | Cloudflare ASN + `ipapi.is` 单 IP 独立威胁情报 |
| **ChatGPT 降智 / 频繁人机验证** | [ChatGPT 降智检测](https://envguard.dev/zh/chatgpt-downgrade-check/?ref=github) | 出口 IP 纯净度与机房/代理风控降级排查 |
| **Cursor 地区限制 / 封号 / 绑卡失败** | [Cursor 封号与地区排查](https://envguard.dev/zh/cursor-region-ban-check/?ref=github) | IDE 与浏览器出口一致性及支付风控信号 |
| **Gemini / Google AI Studio 不支持地区** | [Gemini 地区限制排查](https://envguard.dev/zh/gemini-region-check/?ref=github) | 节点送中归属地、WebRTC 与 IPv6 旁路泄露排查 |
| **挂代理仍暴露真实本地宽带 IP** | [WebRTC 泄露检测](https://envguard.dev/zh/webrtc-ip-leak-test/?ref=github) | Google + Cloudflare STUN 公网 IPv4/IPv6 泄露检测 |
| **机场节点 / 代理纯净度对比** | [机场/代理纯净度检测](https://envguard.dev/zh/proxy-purity-check/?ref=github) | 多节点切换实测，避开万人共享连坐黑名单 |
| **多账号浏览器指纹防关联** | [浏览器指纹防关联检测](https://envguard.dev/zh/fingerprint-browser-check/?ref=github) | `navigator.webdriver`、虚拟显卡/软件渲染与时区匹配 |

---

## 🚨 拆解 Claude 封号三大元凶（为什么你一充 Pro 就秒封？）

| 风险维度 | ❌ 高危雷区（秒封重灾区） | ✅ 安全标准（稳如老狗） |
| :--- | :--- | :--- |
| **出口 IP 纯净度** | 万人骑机场共享节点、低价 VPS 机房 IP（Vultr / DigitalOcean / AWS 等数据中心 ASN），同一 IP 下几十人注册/触发风控直接连坐 | **独享静态住宅 ISP 原生 IP**：固定家庭/运营商 ASN，单人独享不跳国家、不沾黑历史 |
| **浏览器环境指纹** | 普通 Chrome / Edge 登录，本机真实时区（UTC+8）、中文语言、WebRTC 与 Canvas 指纹直接穿帮；多账号切 Cookie 极易关联 | **指纹浏览器独立容器**：自动按代理 IP 同步时区/语言/地理位置，一账号一独立隔离环境 |
| **终端 CLI 代理漏连** | 浏览器开了插件代理，但终端运行 `claude` (Claude Code) 时未配置 `HTTPS_PROXY` / `HTTP_PROXY` 导致裸连回源 | **终端与浏览器出口完全一致**：统一导出代理环境变量或使用可控全局静态分流 |

---

## 🏆 稳如老狗的「防封黄金双件套」实操配置表

如果你用 `check_env.py` 跑完分低于 85 分，直接按下面两步换装即可彻底告别“玄学秒封”：

| 黄金组件 | 解决的核心痛点 | 专属通道与优惠码 | 实操建议 |
| :--- | :--- | :--- | :--- |
| **1. 独享静态住宅 ISP IP**<br/>*(Proxy-Seller)* | 彻底告别万人骑机场/机房 ASN，拿到干净的原生住宅/ISP 固定出口 | 👉 **[点击直达 Proxy-Seller 官网](https://proxy-seller.com/?partner=F6F5FDFC472746E9)**<br/>🎟️ 专属折扣码：**`GXQVUA_081067`** | 选择 **ISP Proxy（静态住宅 ISP）**，地区优先选 **美国 (US) / 英国 (UK) / 日本 (JP)**，固定一人一号使用 |
| **2. 指纹浏览器环境隔离**<br/>*(AdsPower)* | 隔离 Cookie / Canvas / WebRTC，自动同步代理所在时区与语言，防止多号关联 | 👉 **[点击直达 AdsPower 官网](https://www.adspower.net/share/YtPJkN)**<br/>🎟️ 专属推荐码：**`YtPJkN`** | 新建环境 → 填入 Proxy-Seller 的 SOCKS5/HTTP 信息 → 开启「基于 IP 生成时区与语言」→ 专号专用 |

> 💡 **搭配口诀**：**1 个独享静态 ISP IP（Proxy-Seller `GXQVUA_081067`） + 1 个独立指纹容器（AdsPower `YtPJkN`） = 1 个长期稳如老狗的 Claude Pro / Max 账号**。

---

## 🚑 常见急救 FAQ

### Q1：刚充了 $20 Claude Pro 就秒封，钱还能退回来吗？
**可以！** Anthropic 对新号误封通常会自动或经申诉原路退款：
1. 第一时间查看注册邮箱里的封禁通知邮件，点击里面的 **Appeal（申诉表单）** 链接，或联系 `support@anthropic.com` / Billing 申诉通道。
2. 礼貌说明自己是真实个人开发者（`Individual developer using Claude for coding/writing`），请求复核或退还刚扣除的 $20 订阅费（多数情况下 3–7 个工作日原路退回）。
3. **切记**：不要在原封禁环境（原机场 IP + 原普通 Chrome）里立刻注册新号，否则 100% 触发连坐秒封！务必先跑通 `python3 check_env.py` 并换好静态 ISP + 指纹隔离环境再重开。

### Q2：终端跑 Claude Code 怎么配代理，才能不漏真实 IP？
将你的静态代理地址写入当前终端会话（或 `~/.zshrc` / `~/.bashrc`）：

**macOS / Linux (zsh / bash):**
```bash
export HTTPS_PROXY="http://user:pass@your-isp-ip:port"
export HTTP_PROXY="http://user:pass@your-isp-ip:port"
export ALL_PROXY="socks5h://user:pass@your-isp-ip:port"

# 配完立刻用本工具复检！
python3 check_env.py
```

**Windows (PowerShell):**
```powershell
$env:HTTPS_PROXY="http://user:pass@your-isp-ip:port"
$env:HTTP_PROXY="http://user:pass@your-isp-ip:port"
python check_env.py
```

---

## 🌍 English Quick Summary

`claude-env-check` is a zero-dependency Python 3 CLI that audits 4 common triggers behind unexpected Claude / Anthropic account bans:
1. **Exit IP & ASN Purity**: Flags unsupported regions and shared datacenter/VPN ASNs.
2. **Timezone & Locale Consistency**: Detects mismatches between your OS timezone/locale and your exit IP.
3. **Terminal Proxy Consistency**: Catches missing `HTTPS_PROXY`/`HTTP_PROXY`/`ALL_PROXY` variables when running Claude Code CLI.
4. **TLS 1.3 & Gateway Readiness**: Verifies local OpenSSL TLS 1.3 support and Anthropic handshake reachability.

Run offline self-test: `python3 check_env.py --selftest` · JSON output: `python3 check_env.py --json`.

Pair with the free, no-login browser scanner **[AI Env Guard (envguard.dev)](https://envguard.dev/?ref=github)** ([Claude Ban Check](https://envguard.dev/claude-ban-check/?ref=github) · [Stripe Decline Check](https://envguard.dev/stripe-decline-check/?ref=github) · [Claude Code Proxy Test](https://envguard.dev/claude-code-proxy-test/?ref=github) · [ISP vs Datacenter IP](https://envguard.dev/isp-vs-datacenter-ip/?ref=github)).

---

## 📄 License

MIT License — see [LICENSE](LICENSE).
