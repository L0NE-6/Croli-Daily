# 🟪 Croli Daily

[简体中文](../README.md) · [English](README.en.md) · [繁體中文](README.zh-Hant.md) · **日本語** · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)
> バージョン：**v1.0.0**（2026-11-24）

単一 Python ファイルで動かす Croli の複数アカウント毎日チェックイン。

## アカウント形式

```bash
export CROLI_TOKENS='メイン|jwt_token'
python3 croli_daily.py
```

`ラベル|JWT` または JWT のみを使用できます。純粋な API Key ではアカウントタスクにアクセスできません。

## 成功判定

`/credits/v1/ops/home` を読み、`daily-checkin` を見つけ、`{taskId}` で `/credits/v1/ops/checkin` に送信し、タスクと残高を再読込します。成功判定はタスクの再読込結果を優先します。

## デプロイ

Qinglong: `pip3 install -r requirements.txt && task croli_daily.py`

GitHub Actions: `CROLI_TOKENS` または `CROLI_TOKEN` を Secrets に登録します。

## セキュリティ

JWT、Authorization、認証情報を含むログを Git、Issue、公開スクリーンショットへ投稿しないでください。

利用範囲は [NOTICE.md](../NOTICE.md) を参照してください。

<p align="center">
  <img src="../assets/donate-wechat.png" width="240" alt="WeChat 投げ銭 QR" />
  &nbsp;&nbsp;
  <img src="../assets/donate-alipay.jpg" width="240" alt="Alipay 投げ銭 QR" />
</p>
