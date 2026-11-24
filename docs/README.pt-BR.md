# 🟪 Croli Daily

[简体中文](../README.md) · [English](README.en.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Português (BR)**
> Versão: **v1.0.0** (2026-11-24)

Check-in diário da Croli para várias contas em um único arquivo Python.

## Formato da conta

```bash
export CROLI_TOKENS='principal|jwt_token'
python3 croli_daily.py
```

Use `rótulo|JWT` ou apenas o JWT. Uma API Key pura não acessa as tarefas da conta.

## Critério de sucesso

O script lê `/credits/v1/ops/home`, encontra `daily-checkin`, envia `/credits/v1/ops/checkin` com `{taskId}` e relê tarefa e saldo. A leitura da tarefa decide o sucesso.

## Implantação

Qinglong: `pip3 install -r requirements.txt && task croli_daily.py`

GitHub Actions: adicione `CROLI_TOKENS` ou `CROLI_TOKEN` aos Secrets.

## Segurança

Não envie JWTs, cabeçalhos Authorization ou logs com credenciais para Git, Issues ou capturas públicas.

Consulte [NOTICE.md](../NOTICE.md) para a política de uso.

<p align="center">
  <img src="../assets/donate-wechat.png" width="240" alt="QR de gorjeta WeChat" />
  &nbsp;&nbsp;
  <img src="../assets/donate-alipay.jpg" width="240" alt="QR de gorjeta Alipay" />
</p>
