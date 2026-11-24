# 🟪 Croli Daily
[简体中文](../README.md) · **English** · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)
> Version: **v1.0.0** (2026-11-24)


Multi-account Croli daily check-in in one Python file.

## Account format

```bash
export CROLI_TOKENS='main|jwt_token'
python3 croli_daily.py
```

Use `label|JWT` or a bare JWT. A pure API key cannot access account check-in tasks.

## Success contract

The script reads `/credits/v1/ops/home`, finds `daily-checkin`, posts `/credits/v1/ops/checkin` with `{taskId}`, then re-reads the home task and balance. `alreadyCheckedIn` and `creditsAwarded` are reported, but the task readback decides success.

## Deployment

Qinglong: `pip3 install -r requirements.txt && task croli_daily.py`

GitHub Actions: add `CROLI_TOKENS` or `CROLI_TOKEN` to repository Secrets.

## Tests

```bash
python -m unittest discover -s tests -v
python -m compileall -q croli_daily.py tests
```

## Security

Never commit JWTs, Authorization headers, or credential-bearing logs.

See [NOTICE.md](../NOTICE.md) for the usage policy.

<p align="center">
  <img src="../assets/donate-wechat.png" width="240" alt="WeChat tip QR" />
  &nbsp;&nbsp;
  <img src="../assets/donate-alipay.jpg" width="240" alt="Alipay tip QR" />
</p>
