# 🟪 Croli Daily

[简体中文](../README.md) · [English](README.en.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)
> 版本：**v1.0.0**（2026-11-24）

多帳號 Croli 每日簽到，單檔 Python。

## 帳號格式

```bash
export CROLI_TOKENS='主號|jwt_token'
python3 croli_daily.py
```

支援 `備註|JWT` 或裸 JWT；純 API Key 不能用於帳戶任務。

## 驗收

讀取 `/credits/v1/ops/home`，找到 `daily-checkin`，以 `{taskId}` 提交簽到，再回讀任務與餘額。`alreadyCheckedIn` 與 `creditsAwarded` 會顯示，但成功以任務回讀為準。

## 部署

青龍：`pip3 install -r requirements.txt && task croli_daily.py`

GitHub Actions：加入 `CROLI_TOKENS` 或 `CROLI_TOKEN` Secrets。

## 安全

不要把 JWT、Authorization 或含憑據的日誌提交到倉庫、Issue 或公開截圖。

完整規則見 [NOTICE.md](../NOTICE.md)。

<p align="center">
  <img src="../assets/donate-wechat.png" width="240" alt="微信讚賞碼" />
  &nbsp;&nbsp;
  <img src="../assets/donate-alipay.jpg" width="240" alt="支付寶收款碼" />
</p>
