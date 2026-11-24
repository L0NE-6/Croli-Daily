# 🟪 Croli Daily

[简体中文](../README.md) · [English](README.en.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · **한국어** · [Português (BR)](README.pt-BR.md)
> 버전: **v1.0.0** (2026-11-24)

단일 Python 파일로 실행하는 Croli 다중 계정 일일 체크인.

## 계정 형식

```bash
export CROLI_TOKENS='메인|jwt_token'
python3 croli_daily.py
```

`라벨|JWT` 또는 JWT만 사용할 수 있습니다. 순수 API Key는 계정 작업에 사용할 수 없습니다.

## 성공 판정

`/credits/v1/ops/home`에서 `daily-checkin`을 찾고 `{taskId}`로 `/credits/v1/ops/checkin`을 호출한 뒤 작업과 잔액을 다시 읽습니다. 성공 여부는 작업 재조회 결과를 우선합니다.

## 배포

Qinglong: `pip3 install -r requirements.txt && task croli_daily.py`

GitHub Actions: `CROLI_TOKENS` 또는 `CROLI_TOKEN`을 Secrets에 추가합니다.

## 보안

JWT, Authorization 또는 자격 증명이 포함된 로그를 Git, Issue, 공개 스크린샷에 올리지 마세요.

사용 범위는 [NOTICE.md](../NOTICE.md)를 참고하세요.

<p align="center">
  <img src="../assets/donate-wechat.png" width="240" alt="WeChat 후원 QR" />
  &nbsp;&nbsp;
  <img src="../assets/donate-alipay.jpg" width="240" alt="Alipay 후원 QR" />
</p>
