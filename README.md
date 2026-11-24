<div align="center">

<sub><strong>L0NE-6 · DAILY SIGNAL</strong></sub>

# 🟪 Croli Daily

**Croli 每日签到 · 任务回读 · 多账号单文件 Python**

> 当前版本：**v1.0.0**（2026-11-24）

[简体中文](README.md) · [English](docs/README.en.md) · [繁體中文](docs/README.zh-Hant.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md) · [Português (BR)](docs/README.pt-BR.md)

🔐 JWT 隔离 · 🎯 `daily-checkin` · ✅ `taskId` + 服务端回读 · 💰 `creditsAwarded` · 🧾 JSONL · 👥 多账号 · ☁️ Actions

<img src="https://img.shields.io/badge/version-v1.0.0-2ea44f?style=for-the-badge" />
<img src="https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
<img src="https://img.shields.io/badge/Deploy-Actions%20%7C%20Qinglong-2088FF?style=for-the-badge&logo=githubactions&logoColor=white" />
<img src="https://img.shields.io/badge/License-MIT-F472B6?style=for-the-badge" />

[✨ 速览](#-30-秒速览) · [🔐 账号格式](#-账号格式) · [🔧 环境变量](#-环境变量) · [☁️ Actions](#-github-actions) · [✅ 回读判据](#-严格回读) · [🧪 测试](#-离线测试) · [🚫 使用边界](#-使用边界) · [✦ 星轨](#-星轨-star-trail)

</div>

---

## ✨ 30 秒速览

| 维度 | 说明 |
| :--- | :--- |
| **做什么** | 执行 Croli 每日签到，读取 `alreadyCheckedIn` / `creditsAwarded` 并回读任务和余额。 |
| **输入** | `CROLI_TOKENS`，每行 `备注|JWT` 或裸 JWT。 |
| **流程** | `ops/home` → 找 `daily-checkin` → `{taskId}` 签到 → 回读 `ops/home` → 余额。 |
| **成功判据** | 签到后回读 `daily-checkin` 已完成/已领取；响应字段只作补充。 |
| **输出** | 中文汇总 + 可选推送 + 每账号一行 JSONL。 |
| **依赖** | Python 3.8+，仅 `requests`。 |

---

## 🔐 账号格式

```text
主号|jwt_token_xxx
备号|jwt_token_yyy
```

也支持裸 JWT：

```text
jwt_token_zzz
```

规则：

1. 每行一个账号，也支持用 `&` 分隔。
2. 可以写成 `备注|JWT` 或只写 JWT。
3. 不要使用纯 API Key；签到需要账户 JWT。
4. 不要把 JWT 写进脚本、README、Issue 或公开日志。

---

## 🔧 环境变量

| 变量 | 必填 | 说明 |
| :--- | :---: | :--- |
| `CROLI_TOKENS` | ⬜ | 多账号 JWT。 |
| `CROLI_TOKEN` | ⬜ | 单账号兼容变量。 |
| `CROLI_JSONL` | ⬜ | JSONL 路径，默认 `croli_results.jsonl`。 |
| `CROLI_NOTIFY` | ⬜ | `always`（默认）/ `fail` / `0`。 |
| `PUSHPLUS_TOKEN` | ⬜ | PushPlus Token。 |
| `BARK_URL` | ⬜ | Bark 完整地址。 |
| `SERVERCHAN_SENDKEY` | ⬜ | Server酱 SendKey。 |
| `WXPUSHER_APP_TOKEN` | ⬜ | WxPusher App Token。 |
| `WXPUSHER_UID` | ⬜ | WxPusher UID。 |
| `WECOM_WEBHOOK` | ⬜ | 企业微信群机器人 Webhook。 |
| `DINGTALK_WEBHOOK` | ⬜ | 钉钉机器人 Webhook。 |
| `DINGTALK_SECRET` | ⬜ | 钉钉加签密钥。 |

---

## 🐧 青龙面板

```bash
pip3 install -r requirements.txt
python3 croli_daily.py
```

青龙任务命令：

```bash
task croli_daily.py
```

建议北京时间：`07:35`。

---

## ☁️ GitHub Actions

仓库内置：

- `.github/workflows/croli.yml`：每日北京时间约 07:35 执行。
- `.github/workflows/test.yml`：push / PR 自动测试。

在 `Settings → Secrets and variables → Actions` 添加 `CROLI_TOKENS` 或 `CROLI_TOKEN`。

---

## ✅ 严格回读

```text
GET  https://ds.croli.net/credits/v1/ops/home
POST https://ds.croli.net/credits/v1/ops/checkin
     {"taskId": "..."}
GET  https://ds.croli.net/credits/v1/ops/home
GET  https://ds.croli.net/credits/v1/account/balance
```

任务从 `programs[].tasks[]` 中按 `key=daily-checkin` 查找。只有回读任务状态为 `claimed/completed/complete/done` 才报成功。

结果：

| 结果 | 含义 |
| :--- | :--- |
| `done` | 执行前已签到，或服务端返回 `alreadyCheckedIn=true` 且回读完成。 |
| `claimed` | 签到后回读完成，并报告 `creditsAwarded` 或余额正增长。 |
| `failed` | 网络、协议、签到提交或任务回读失败。 |

---

## 🧾 JSONL

每个账号追加一行，例如：

```json
{"provider":"croli","label":"主号","outcome":"claimed","ok":true,"credit":10,"message":"服务端确认签到，奖励 +10"}
```

JSONL 不写入 JWT 或 Authorization。

---

## 🧪 离线测试

```bash
python -m unittest discover -s tests -v
python -m compileall -q croli_daily.py tests
```

覆盖已签到短路、完整签到、`taskId` 请求、`alreadyCheckedIn`/`creditsAwarded`、回读失败和 JSONL 脱敏。

---

## 🚫 使用边界

> **官方版本永久免费。** 未经作者书面许可，禁止付费包装、搬运引流、冒充作者，或使用作者身份与二维码制造官方授权假象。完整规则见 [NOTICE.md](NOTICE.md)。

---

## ☕ 支持与投喂

<p align="center">
  <img src="assets/donate-wechat.png" width="260" alt="微信赞赏码" />
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="assets/donate-alipay.jpg" width="260" alt="支付宝收款码" />
</p>
<p align="center"><sub>💚 微信支付（左） &nbsp;|&nbsp; 💙 支付宝（右）</sub></p>

收款码仅用于向作者自愿赞赏。

---

## ✦ 星轨 Star Trail

<a href="https://star-history.com/#L0NE-6/Croli-Daily&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=L0NE-6/Croli-Daily&type=Date&theme=dark" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=L0NE-6/Croli-Daily&type=Date" />
    <img alt="Croli Daily Star Trail" src="https://api.star-history.com/svg?repos=L0NE-6/Croli-Daily&type=Date" />
  </picture>
</a>

<div align="center"><sub>L0NE-6 · DAILY SIGNAL · 点个 Star，让下一轮自动化有迹可循 ✨</sub></div>
