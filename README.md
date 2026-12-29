<div align="center">

<sub><strong>L0NE-6 · CROLI SIGNAL</strong></sub>

# Croli Daily

**Croli 每日签到 · daily-checkin 任务发现 · taskId 提交 · 服务端回读**

> 当前版本：**v1.0.1**（2026-12-29） · 任务中心（首次对话奖励 + 可领里程碑）+ 浏览器 UA · 以回读状态决定成功

[简体中文](README.md) · [English](docs/README.en.md) · [繁體中文](docs/README.zh-Hant.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md) · [Português (BR)](docs/README.pt-BR.md)

<img src="https://img.shields.io/badge/Features-Task%20Readback-6F42C1?style=for-the-badge" alt="Features" />
<a href="https://github.com/L0NE-6/Croli-Daily/releases"><img src="https://img.shields.io/github/v/release/L0NE-6/Croli-Daily?style=for-the-badge&label=Release&color=2ea44f&logo=github" alt="Release" /></a>
<a href="https://github.com/L0NE-6/Croli-Daily/stargazers"><img src="https://img.shields.io/github/stars/L0NE-6/Croli-Daily?style=for-the-badge&label=Stars&color=FFC75F&logo=github" alt="Stars" /></a>
<img src="https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
<img src="https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20Qinglong-4EAA25?style=for-the-badge&logo=linux&logoColor=white" alt="Platform" />
<img src="https://img.shields.io/badge/License-MIT-F472B6?style=for-the-badge" alt="License" />

🔐 JWT 隔离 · 🎯 daily-checkin · ✅ taskId + 回读 · 💰 creditsAwarded · 🧾 JSONL · ☁️ Actions

[⚡ 30 秒速览](#quick-look) · [🔁 协议与回读](#protocol) · [🔐 凭据](#credentials) · [🐧 青龙](#qinglong) · [☁️ Actions](#actions) · [⌨️ CLI](#cli-json) · [✅ 成功判据](#success) · [✦ 星轨](#star-trail)

</div>

---

<a id="usage-policy"></a>
## 🚫 使用边界与禁止倒卖

> [!IMPORTANT]
> **官方版本永久免费。** 未经作者书面许可，禁止倒卖、付费包装、搬运引流、冒充作者，或使用作者身份与二维码制造官方授权假象。

本仓库、脚本、部署说明和 Release 下载保持免费公开。禁止将本项目或其轻度改名版本包装为付费资源、内部版、独家版、会员权益、收费课程、代部署服务或包更新服务；禁止搬运到其他账号、群组、频道、网盘、电商平台或付费社群进行涨粉、截流、倒卖和引流；禁止删除作者与版权信息后冒充原创。

完整规则见 [NOTICE.md](NOTICE.md)。第三方以“下载费 / 激活费 / 内部版 / 代部署 / 会员门槛”等名义收费，均与作者无关，请停止付款并保留证据。

---

<a id="quick-look"></a>
## ⚡ 30 秒速览

| 维度 | 说明 |
| :--- | :--- |
| **做什么** | 执行 Croli 每日签到，读取 `alreadyCheckedIn` / `creditsAwarded` 并回读任务和余额。 |
| **输入** | `CROLI_TOKENS`，每行 `备注\|JWT` 或裸 JWT。 |
| **流程** | `ops/home` → 找 `daily-checkin` → `{taskId}` 签到 → 回读 `ops/home` → 余额。 |
| **成功判据** | 签到后回读 `daily-checkin` 已完成/已领取。 |
| **输出** | 中文汇总 + 可选推送 + 每账号一行 JSONL。 |
| **依赖** | Python 3.8+，仅 `requests`。 |

---

## 🧭 这是什么 / 覆盖范围

Croli 的每日签到是 `ops/home` 里的任务，不是固定路径的独立按钮。脚本从 `programs[].tasks[]` 中按 `key=daily-checkin` 找任务，提交 `taskId`，随后重新读取任务与余额。

### 覆盖范围

- `备注|JWT` 或裸 JWT 多账号。
- `daily-checkin` 任务发现与缺失检测。
- `alreadyCheckedIn`、`creditsAwarded` 和任务状态回读。
- `ops/home` 与 `/account/balance` 双侧记录。
- 中文摘要、JSONL、可选 PushPlus / Bark / Server酱 / WxPusher / 企业微信 / 钉钉。

---

<a id="protocol"></a>
## 🔁 协议与回读流程

### 请求链

```http
GET  https://ds.croli.net/credits/v1/ops/home
POST https://ds.croli.net/credits/v1/ops/checkin
     {"taskId": "<daily-checkin task id>"}
GET  https://ds.croli.net/credits/v1/ops/home
GET  https://ds.croli.net/credits/v1/account/balance
```

脚本从 `programs[].tasks[]` 中查找 `key=daily-checkin`，从任务对象读取 `id`。签到后任务状态必须回读为 `claimed`、`completed`、`complete` 或 `done`。

| 字段 | 说明 |
| :--- | :--- |
| `programs[].tasks[]` | 任务树。 |
| `key=daily-checkin` | 每日签到任务标识。 |
| `taskId` | 签到 POST 的唯一必填字段。 |
| `alreadyCheckedIn` | 服务端报告今日已签。 |
| `creditsAwarded` | 本次奖励。 |
| `balance` / `credits` / `total_balance` | 余额候选字段。 |

---

<a id="credentials"></a>
## 🔐 凭据与环境变量

### 账号格式

```text
主号|jwt_token
备号|jwt_token
jwt_token
```

每行一个账号，也支持 `&` 分隔。纯 API Key 不能访问账户签到任务。

| 变量 | 必填 | 说明 |
| :--- | :---: | :--- |
| `CROLI_TOKENS` | 二选一 | 多账号 JWT。 |
| `CROLI_TOKEN` | 二选一 | 单账号 JWT。 |
| `CROLI_JSONL` | 否 | JSONL 路径，默认 `croli_results.jsonl`。 |
| `CROLI_NOTIFY` | 否 | `always` / `fail` / `0`。 |
| `PUSHPLUS_TOKEN` | 否 | PushPlus。 |
| `BARK_URL` | 否 | Bark。 |
| `SERVERCHAN_SENDKEY` | 否 | Server酱。 |
| `WXPUSHER_APP_TOKEN` | 否 | WxPusher App Token。 |
| `WXPUSHER_UID` | 否 | WxPusher UID。 |
| `WECOM_WEBHOOK` | 否 | 企业微信群机器人。 |
| `DINGTALK_WEBHOOK` | 否 | 钉钉机器人。 |
| `DINGTALK_SECRET` | 否 | 钉钉加签密钥。 |

---

## 💻 本地快速开始

### PowerShell

```powershell
python -m pip install -r requirements.txt
$env:CROLI_TOKEN = "jwt_token"
python croli_daily.py
```

### Bash

```bash
python -m pip install -r requirements.txt
export CROLI_TOKEN='jwt_token'
python croli_daily.py
```

可选：`--only 2`、`--no-notify`、`--jsonl croli_results.jsonl`、`--version`。

---

<a id="qinglong"></a>
## 🐧 青龙

1. 在青龙依赖管理中安装 `requests`，或执行 `pip3 install -r requirements.txt`。
2. 上传 `croli_daily.py` 到脚本目录。
3. 在环境变量中配置 `CROLI_TOKENS` 或 `CROLI_TOKEN`。
4. 新建定时任务，命令使用 `task croli_daily.py`，不要直接写裸 `python`。
5. 建议北京时间：`35 7 * * *`。青龙按面板本地时间执行。

```bash
pip3 install -r requirements.txt
task croli_daily.py
```

---

<a id="actions"></a>
## ☁️ GitHub Actions、Secrets 与定时

工作流：`.github/workflows/croli.yml`；测试工作流：`.github/workflows/test.yml`。

| 事件 | 行为 |
| :--- | :--- |
| `schedule` | 每天执行离线测试和签到。 |
| `workflow_dispatch` | 手动执行。 |
| 未配置账号 | 输出 warning 并跳过在线签到。 |

### Secrets

| Secret | 说明 |
| :--- | :--- |
| `CROLI_TOKENS` | 多账号 JWT。 |
| `CROLI_TOKEN` | 单账号 JWT。 |
| `CROLI_JSONL` | 可选 JSONL 路径。 |
| `CROLI_NOTIFY` | 推送策略。 |
| `PUSHPLUS_TOKEN` / `BARK_URL` / `SERVERCHAN_SENDKEY` | 推送凭据。 |
| `WXPUSHER_APP_TOKEN` / `WXPUSHER_UID` | WxPusher 凭据。 |
| `WECOM_WEBHOOK` | 企业微信群机器人。 |
| `DINGTALK_WEBHOOK` / `DINGTALK_SECRET` | 钉钉机器人。 |

内置定时为 UTC `35 23 * * *`，对应北京时间约 07:35。工作流不单独上传 artifact，JSONL 由脚本按配置写入。

---

<a id="cli-json"></a>
## ⌨️ CLI 与 JSON 输出

```powershell
python croli_daily.py
python croli_daily.py --only 2
python croli_daily.py --no-notify
python croli_daily.py --jsonl croli_results.jsonl
```

JSONL 每账号一行：

```json
{"provider":"croli","label":"主号","outcome":"claimed","ok":true,"credit":10,"message":"服务端确认签到，奖励 +10","detail":{"task_before":{"key":"daily-checkin"},"task_after":{"status":"claimed"}}}
```

| 字段 | 说明 |
| :--- | :--- |
| `provider` / `label` | 服务名与脱敏备注。 |
| `outcome` / `ok` | 结果码与是否成功。 |
| `credit` | 余额差或奖励。 |
| `message` | 脱敏后的中文说明。 |
| `detail` | 任务、余额和回读细节。 |

---

<a id="result-codes"></a>
## 🧾 结果码

| 结果码 | 成功 | 含义 |
| :--- | :---: | :--- |
| `done` | 是 | 执行前已签到，或服务端确认已签且无需新增。 |
| `claimed` | 是 | 提交后任务回读完成，奖励或余额得到确认。 |
| `failed` | 否 | 网络、鉴权、协议、任务发现、提交或回读失败。 |

底层错误类别包括 `NetworkError`、`ProtocolError`、`AuthError` 和 `ApiError`。进程退出码为 0 表示全部账号成功，否则为 1。

---

<a id="success"></a>
## ✅ 成功判据

| 场景 | 必须满足 |
| :--- | :--- |
| 今日已签到 | `daily-checkin` 在运行前已是完成状态。 |
| 本次签到成功 | POST 返回后，回读任务状态为 `claimed` / `completed` / `complete` / `done`。 |
| 奖励确认 | `creditsAwarded` 有效，或余额出现可解释的正增长。 |
| 回读失败 | 任务状态、余额或响应结构不足时返回 `failed`。 |

---

## 🧪 测试与静态检查

```bash
python -m unittest discover -s tests -v
python -m compileall -q croli_daily.py tests
python -m ruff check .
```

离线测试覆盖账号解析、已签到短路、完整签到、`taskId` 请求、`alreadyCheckedIn` / `creditsAwarded`、回读失败和 JSONL 脱敏。Ruff 配置位于 `pyproject.toml`。

---

## 🧱 设计原则

- **任务发现优先**：不硬编码每日任务 id。
- **taskId 单一来源**：从服务端任务对象读取。
- **回读定成功**：签到 POST 只作为提交动作。
- **奖励双口径**：`creditsAwarded` 与余额变化分别记录。
- **凭据脱敏**：JSONL 不写 JWT 或 Authorization。

---

## 🔒 隐私

仓库不包含 JWT、账号、手机号、邮箱、日志或真实响应。`croli_results.jsonl`、`.env`、日志和缓存已由 `.gitignore` 排除。

---

## 📁 目录结构

```text
Croli-Daily/
├── .github/workflows/croli.yml
├── .github/workflows/test.yml
├── assets/
│   ├── donate-alipay.jpg
│   └── donate-wechat.png
├── docs/
│   ├── README.en.md
│   ├── README.zh-Hant.md
│   ├── README.ja.md
│   ├── README.ko.md
│   └── README.pt-BR.md
├── tests/test_croli_daily.py
├── CHANGELOG.md
├── LICENSE
├── NOTICE.md
├── THIRD_PARTY_NOTICES.md
├── croli_daily.py
├── pyproject.toml
├── README.md
└── requirements.txt
```

---

## 📦 版本与发布

- 当前清单版本：`v1.0.1`，日期 `2026-12-29`。
- 脚本版本与 `croli_daily.py` 内的 `VERSION` 保持一致。
- 更新记录见 [CHANGELOG.md](CHANGELOG.md)，下载入口见 [Releases](https://github.com/L0NE-6/Croli-Daily/releases)。
- Release 徽标由 GitHub 实时生成；如果页面尚未创建对应 Release，以 `CHANGELOG.md` 和仓库提交为准。

---

## ⚠️ 免责声明

本项目用于个人学习与个人自动化。Croli 的活动规则、接口、奖励、风控策略和账号资格由服务方决定。使用前请确认对应服务条款，并自行承担接口变化、账号限制和网络环境带来的风险。

---

## ☕ 支持与投喂

脚本完全免费，赞赏纯自愿，不影响任何功能，也不影响 Issue 响应。

<p align="center">
  <img src="assets/donate-wechat.png" width="260" alt="微信赞赏码" />
  &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
  <img src="assets/donate-alipay.jpg" width="260" alt="支付宝收款码" />
</p>
<p align="center"><sub>💚 微信支付（左） &nbsp;|&nbsp; 💙 支付宝（右，支持信用卡 / 花呗）</sub></p>

> 收款码仅用于向作者自愿赞赏。任何第三方以代下载、代部署、内部资源或会员群为由收费，均与作者无关。

---

## 💬 反馈与贡献

- 提交 [Issue](https://github.com/L0NE-6/Croli-Daily/issues) 时附运行日志、脱敏后的错误字段和复现步骤。
- 发起 [Pull Request](https://github.com/L0NE-6/Croli-Daily/pulls) 时保持单文件运行、离线测试和凭据脱敏约束。
- 不要在任何 Issue、PR、截图或日志中粘贴真实 Token、Cookie、密码、UID、手机号或邮箱。

---

<a id="star-trail"></a>
## ✦ Star History / 星轨

<a href="https://star-history.com/#L0NE-6/Croli-Daily&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=L0NE-6/Croli-Daily&type=Date&theme=dark" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=L0NE-6/Croli-Daily&type=Date" />
    <img alt="Croli-Daily Star History" src="https://api.star-history.com/svg?repos=L0NE-6/Croli-Daily&type=Date" />
  </picture>
</a>

<div align="center">
  <sub>L0NE-6 · DAILY SIGNAL &nbsp;|&nbsp; 点个 <b>Star</b>，让下一轮自动化有迹可循</sub>
</div>
