#!/usr/bin/env python3
"""Croli Daily - multi-account daily check-in with server-side task readback."""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.parse
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

import requests

VERSION = "1.0.1"
# 与官方网页端一致的浏览器 UA（此前是 Croli/1.0 自定义串）
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0"
CREDITS_BASE = "https://ds.croli.net/credits"
OPS_HOME_PATH = "/v1/ops/home"
OPS_CHECKIN_PATH = "/v1/ops/checkin"
OPS_EVENTS_PATH = "/v1/ops/events"
OPS_TASKS_PATH = "/v1/ops/tasks"
BALANCE_PATH = "/v1/account/balance"
CHECKIN_KEY = "daily-checkin"
FIRST_CHAT_KEY = "daily-first-chat"
FIRST_CHAT_EVENT_KEY = "agent_turn_completed"
DONE_STATUSES = ("claimed", "completed", "complete", "done", "received")
DEFAULT_TIMEOUT = 20

_SECRET_RE = re.compile(
    r"(?i)(authorization|bearer|token|access_token|refresh_token)"
    r"(\s*[:=]\s*)([^\s;,]+)"
)


class CroliError(Exception):
    pass


class NetworkError(CroliError):
    pass


class ProtocolError(CroliError):
    pass


class AuthError(CroliError):
    pass


class ApiError(CroliError):
    def __init__(
        self,
        message: str,
        *,
        status: Optional[int] = None,
        code: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code


@dataclass(frozen=True)
class Account:
    label: str
    token: str


@dataclass
class AccountResult:
    account: Account
    ok: bool
    outcome: str
    message: str
    credit: float = 0
    detail: Dict[str, Any] = field(default_factory=dict)


def _env(name: str) -> str:
    return (os.getenv(name) or "").strip()


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (LookupError, ValueError):
            pass


def _sanitize(text: Any, limit: int = 300) -> str:
    value = str(text).replace("\r", " ").replace("\n", " ").strip()
    value = _SECRET_RE.sub(r"\1\2[redacted]", value)
    return value[:limit]


def _split_entries(raw: str) -> List[str]:
    if not raw:
        return []
    return [item.strip() for item in re.split(r"[\r\n&]+", raw) if item.strip()]


def _clean_token(value: str) -> str:
    text = value.strip()
    if text.lower().startswith("bearer "):
        text = text[7:].strip()
    if not text or len(text) > 4096 or any(ord(char) < 32 or ord(char) == 127 for char in text):
        raise ValueError("invalid token")
    return text


def parse_accounts(raw: str) -> List[Account]:
    accounts: List[Account] = []
    for index, entry in enumerate(_split_entries(raw), 1):
        if entry.startswith("#"):
            continue
        label = f"CROLI-{index}"
        token = entry
        if "|" in entry:
            candidate_label, candidate_token = entry.split("|", 1)
            if candidate_label.strip() and candidate_token.strip():
                label, token = candidate_label.strip(), candidate_token.strip()
        try:
            token = _clean_token(token)
        except ValueError as exc:
            raise ValueError(f"{label}: {exc}") from exc
        accounts.append(Account(label or f"CROLI-{index}", token))
    return accounts


def load_accounts() -> List[Account]:
    raw = _env("CROLI_TOKENS") or _env("CROLI_TOKEN")
    return parse_accounts(raw) if raw else []


def make_session(account: Account) -> requests.Session:
    session = requests.Session()
    session.headers.update(
        {
            "Authorization": f"Bearer {account.token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        }
    )
    return session


def _message(payload: Any) -> str:
    if isinstance(payload, dict):
        for key in ("message", "msg", "error", "hint"):
            if payload.get(key):
                return _sanitize(payload[key])
    return ""


def request_json(
    session: requests.Session,
    method: str,
    path: str,
    *,
    body: Optional[Dict[str, Any]] = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> Any:
    url = CREDITS_BASE + path
    try:
        response = session.request(method, url, json=body, timeout=timeout)
    except requests.RequestException as exc:
        raise NetworkError(_sanitize(f"网络请求失败：{exc}")) from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise ProtocolError(f"服务端返回非 JSON（HTTP {response.status_code}）") from exc
    if response.status_code in (401, 403):
        raise AuthError(_sanitize(_message(payload) or "Croli 登录态已失效"))
    if not 200 <= response.status_code < 300:
        raise ApiError(
            _sanitize(f"HTTP {response.status_code}：{_message(payload) or '请求失败'}"),
            status=response.status_code,
            code=str(payload.get("code") or "") if isinstance(payload, dict) else None,
        )
    return payload


def _home_data(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    if isinstance(payload, dict):
        return payload
    raise ProtocolError("Croli home 响应不是对象")


def find_task_by_key(home: Dict[str, Any], key: str) -> Optional[Dict[str, Any]]:
    programs = home.get("programs")
    if not isinstance(programs, list):
        raise ProtocolError("Croli home 缺少 programs")
    for program in programs:
        if not isinstance(program, dict):
            continue
        tasks = program.get("tasks")
        if not isinstance(tasks, list):
            continue
        for task in tasks:
            if isinstance(task, dict) and str(task.get("key") or "") == key:
                return task
    return None


def find_task(home: Dict[str, Any]) -> Dict[str, Any]:
    task = find_task_by_key(home, CHECKIN_KEY)
    if task is None:
        raise ProtocolError("Croli home 没有 daily-checkin 任务")
    return task


def task_done(task: Dict[str, Any]) -> bool:
    status = str(task.get("status") or "").lower()
    if status in DONE_STATUSES:
        return True
    milestones = task.get("milestones")
    if isinstance(milestones, list):
        for milestone in milestones:
            if isinstance(milestone, dict) and str(milestone.get("status") or "").lower() in DONE_STATUSES:
                return True
    return False


def task_claimable(task: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """返回可领取的里程碑（milestoneIndex + periodKey）；不可领返回 None。"""
    milestones = task.get("milestones")
    if isinstance(milestones, list):
        for milestone in milestones:
            if isinstance(milestone, dict) and str(milestone.get("status") or "").lower() == "claimable":
                index = milestone.get("index")
                return {
                    "milestoneIndex": int(index) if isinstance(index, (int, float)) else 0,
                    "periodKey": str(task.get("periodKey") or "").strip(),
                }
    if str(task.get("status") or "").lower() == "claimable":
        return {"milestoneIndex": 0, "periodKey": str(task.get("periodKey") or "").strip()}
    return None


def claim_task(session: requests.Session, task_id: Any, milestone_index: int = 0,
               period_key: str = "") -> Any:
    """POST /v1/ops/tasks/<taskId>/claim {milestoneIndex, periodKey?}。"""
    path = "%s/%s/claim" % (OPS_TASKS_PATH, urllib.parse.quote(str(task_id), safe=""))
    body: Dict[str, Any] = {"milestoneIndex": milestone_index}
    if period_key:
        body["periodKey"] = period_key
    return request_json(session, "POST", path, body=body)


def _payload_data(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    return payload if isinstance(payload, dict) else {}


def submit_first_chat_event(session: requests.Session, event_id: Optional[str] = None) -> Any:
    """POST /v1/ops/events：上报 agent_turn_completed（每日首次对话奖励的事件协议）。"""
    return request_json(session, "POST", OPS_EVENTS_PATH, body={
        "eventKey": FIRST_CHAT_EVENT_KEY,
        "eventId": event_id or str(uuid.uuid4()),
        "metadata": {"source": "task_center"},
    })


def first_chat_credit(payload: Any) -> float:
    data = _payload_data(payload)
    for key in ("autoGrantedCredits", "auto_granted_credits", "creditsAwarded", "credits_awarded"):
        value = _number(data.get(key))
        if value is not None:
            return value
    return 0.0


def run_first_chat(session: requests.Session, home: Dict[str, Any]) -> Optional[AccountResult]:
    """每日首次对话奖励（daily-first-chat）：上报事件 → 回读 → 领取里程碑。"""
    task = find_task_by_key(home, FIRST_CHAT_KEY)
    if task is None:
        return None
    if task_done(task):
        return AccountResult(account=None, ok=True, outcome="done", message="今日首次对话奖励已领取",
                             detail={"task": task})
    status = str(task.get("status") or "").lower()
    if status in ("inactive", "ended", "expired", "disabled", "paused"):
        return AccountResult(account=None, ok=True, outcome="inactive", message="每日首次对话活动当前未开放",
                             detail={"task": task})
    if status in ("ineligible", "not_eligible", "blocked"):
        return AccountResult(account=None, ok=True, outcome="ineligible", message="账号不能参加每日首次对话奖励",
                             detail={"task": task})
    if status in ("captcha", "challenge", "verification_required"):
        return AccountResult(account=None, ok=True, outcome="inactive", message="每日首次对话需要验证码",
                             detail={"task": task})

    credit = 0.0
    claimable = task_claimable(task)
    if claimable:
        claim_response = claim_task(session, task.get("id"), claimable["milestoneIndex"], claimable["periodKey"])
        credit += first_chat_credit(claim_response)
    else:
        response = submit_first_chat_event(session)
        credit += first_chat_credit(response)
        data = _payload_data(response)
        if data.get("pendingVerification") is True:
            return AccountResult(account=None, ok=True, outcome="inactive", message="首次对话奖励验证中，稍后自动到账",
                                 detail={"pending_verification": True, "task": task})

    home_after = get_home(session)
    task_after = find_task_by_key(home_after, FIRST_CHAT_KEY)
    if task_after is not None and task_claimable(task_after):
        claim = task_claimable(task_after)
        claim_response = claim_task(session, task_after.get("id"), claim["milestoneIndex"], claim["periodKey"])
        credit += first_chat_credit(claim_response)
        home_after = get_home(session)
        task_after = find_task_by_key(home_after, FIRST_CHAT_KEY)
    if task_after is not None and task_done(task_after):
        outcome = "claimed" if credit > 0 else "done"
        message = ("每日首次对话奖励已领取，+%g" % credit) if credit > 0 else "今日首次对话奖励已领取"
        return AccountResult(account=None, ok=True, outcome=outcome, message=message, credit=credit,
                             detail={"task_before": task, "task_after": task_after})
    if credit > 0:
        return AccountResult(account=None, ok=True, outcome="claimed",
                             message="每日首次对话奖励已领取，+%g" % credit, credit=credit,
                             detail={"task_before": task, "task_after": task_after})
    raise ApiError("每日首次对话事件已上报，但服务端任务状态未变为已领取")


def claim_other_tasks(session: requests.Session, home: Dict[str, Any]) -> List[Dict[str, Any]]:
    """领取任务中心里其他处于 claimable 状态的任务（通用里程碑领取）。"""
    done: List[Dict[str, Any]] = []
    programs = home.get("programs") if isinstance(home.get("programs"), list) else []
    for program in programs:
        if not isinstance(program, dict):
            continue
        for task in program.get("tasks") or []:
            if not isinstance(task, dict):
                continue
            key = str(task.get("key") or "")
            if key in (CHECKIN_KEY, FIRST_CHAT_KEY):
                continue
            claimable = task_claimable(task)
            if not claimable:
                continue
            response = claim_task(session, task.get("id"), claimable["milestoneIndex"], claimable["periodKey"])
            done.append({"key": key, "id": task.get("id"), "response": _payload_data(response)})
    return done


def get_home(session: requests.Session) -> Dict[str, Any]:
    return _home_data(request_json(session, "GET", OPS_HOME_PATH))


def get_balance(session: requests.Session) -> Optional[float]:
    try:
        payload = request_json(session, "GET", BALANCE_PATH)
    except CroliError:
        return None
    data = (
        payload.get("data")
        if isinstance(payload, dict) and isinstance(payload.get("data"), dict)
        else payload
    )
    if not isinstance(data, dict):
        return None
    for key in ("balance", "credits", "total_balance"):
        try:
            value = float(data.get(key))
            if value >= 0:
                return value
        except (TypeError, ValueError):
            continue
    return None


def _number(value: Any) -> Optional[float]:
    try:
        number = float(value)
        return number if number >= 0 else None
    except (TypeError, ValueError):
        return None


def _attach_task_center(session: requests.Session, account: Account,
                        result: AccountResult, home: Dict[str, Any]) -> AccountResult:
    """在签到结果上追加每日首次对话奖励 + 其他可领里程碑任务。"""
    extra_results: List[AccountResult] = []
    try:
        first_chat = run_first_chat(session, home)
        if first_chat is not None:
            extra_results.append(first_chat)
    except CroliError as exc:
        extra_results.append(AccountResult(account=account, ok=False, outcome="failed",
                                           message=_sanitize("每日首次对话奖励失败：%s" % exc)))
    try:
        others = claim_other_tasks(session, home)
        if others:
            extra_results.append(AccountResult(
                account=account, ok=True, outcome="claimed",
                message="已领取其他任务 %d 个" % len(others),
                credit=0, detail={"other_tasks": others}))
    except CroliError as exc:
        extra_results.append(AccountResult(account=account, ok=False, outcome="failed",
                                           message=_sanitize("其他任务领取失败：%s" % exc)))

    if not extra_results:
        return result
    credit = result.credit + sum(item.credit for item in extra_results)
    messages = [result.message] + [item.message for item in extra_results if item.message]
    any_claimed = result.outcome == "claimed" or any(item.outcome == "claimed" for item in extra_results)
    all_ok = result.ok and all(item.ok for item in extra_results)
    outcome = ("claimed" if any_claimed else result.outcome) if all_ok else "failed"
    detail = dict(result.detail)
    detail["task_center"] = [
        {"outcome": item.outcome, "message": item.message, "credit": item.credit, **item.detail}
        for item in extra_results
    ]
    return AccountResult(
        account=account,
        ok=all_ok,
        outcome=outcome,
        message="；".join(messages),
        credit=credit,
        detail=detail,
    )


def run_account(
    account: Account,
    *,
    session: Optional[requests.Session] = None,
) -> AccountResult:
    owns_session = session is None
    session = session or make_session(account)
    try:
        home_before = get_home(session)
        task_before = find_task(home_before)
        if task_done(task_before):
            result = AccountResult(
                account=account,
                ok=True,
                outcome="done",
                message="服务端确认今日已签到",
                detail={"task": task_before},
            )
            return _attach_task_center(session, account, result, home_before)

        balance_before = get_balance(session)
        task_id = task_before.get("id")
        if task_id is None or str(task_id).strip() == "":
            raise ProtocolError("daily-checkin 任务缺少 id")
        response = request_json(
            session,
            "POST",
            OPS_CHECKIN_PATH,
            body={"taskId": task_id},
        )
        if not isinstance(response, dict):
            raise ProtocolError("签到响应不是对象")
        awarded = _number(response.get("creditsAwarded", 0))
        already = response.get("alreadyCheckedIn") is True
        if awarded is None:
            raise ProtocolError("签到响应缺少有效 creditsAwarded")

        home_after = get_home(session)
        task_after = find_task(home_after)
        if not task_done(task_after):
            raise ApiError("签到提交后，服务端任务回读仍未完成")
        balance_after = get_balance(session)
        delta = (
            balance_after - balance_before
            if balance_after is not None and balance_before is not None
            else None
        )
        if already:
            outcome = "done"
            message = "服务端确认今日已签到"
            credit = 0
        elif delta is not None and delta > 0:
            outcome = "claimed"
            message = f"服务端确认签到，余额 +{delta:g}"
            credit = delta
        elif awarded > 0:
            outcome = "claimed"
            message = f"服务端确认签到，奖励 +{awarded:g}"
            credit = awarded
        else:
            outcome = "claimed"
            message = "服务端确认签到"
            credit = 0
        result = AccountResult(
            account=account,
            ok=True,
            outcome=outcome,
            message=message,
            credit=credit,
            detail={
                "task_before": task_before,
                "task_after": task_after,
                "already_checked_in": already,
                "credits_awarded": awarded,
                "balance_before": balance_before,
                "balance_after": balance_after,
            },
        )
        return _attach_task_center(session, account, result, home_after)
    finally:
        if owns_session:
            session.close()


def append_jsonl(path: str, result: AccountResult) -> None:
    if not path:
        return
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "provider": "croli",
        "label": result.account.label,
        "outcome": result.outcome,
        "ok": result.ok,
        "credit": result.credit,
        "message": _sanitize(result.message),
        "detail": result.detail,
    }
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def format_summary(results: Sequence[AccountResult]) -> str:
    lines = [f"🟪 Croli Daily v{VERSION}", f"账号数: {len(results)}"]
    for result in results:
        icon = "✅" if result.ok else "❌"
        lines.append(
            f"{icon} {result.account.label} · {result.outcome} · "
            f"{result.message} · credit={result.credit:g}"
        )
    lines.append(f"结果: {sum(1 for item in results if item.ok)}/{len(results)} 成功")
    return "\n".join(lines)


def _notify_enabled(results: Sequence[AccountResult]) -> bool:
    mode = _env("CROLI_NOTIFY").lower()
    if mode in ("0", "off", "false", "none"):
        return False
    if mode in ("fail", "failure", "failed"):
        return any(not result.ok for result in results)
    return True


def _post(url: str, **kwargs: Any) -> None:
    try:
        response = requests.post(url, timeout=DEFAULT_TIMEOUT, **kwargs)
        if response.status_code >= 400:
            print(f"⚠️ 推送失败 HTTP {response.status_code}", file=sys.stderr)
    except requests.RequestException as exc:
        print(f"⚠️ 推送异常：{_sanitize(exc)}", file=sys.stderr)


def notify(text: str, results: Sequence[AccountResult]) -> None:
    if not _notify_enabled(results):
        return
    title = "Croli Daily 签到报告"
    pushplus = _env("PUSHPLUS_TOKEN")
    if pushplus:
        _post(
            "https://www.pushplus.plus/send",
            json={"token": pushplus, "title": title, "content": text, "template": "markdown"},
        )
    bark = _env("BARK_URL")
    if bark:
        _post(bark.rstrip("/"), json={"title": title, "body": text})
    serverchan = _env("SERVERCHAN_SENDKEY")
    if serverchan:
        _post(f"https://sctapi.ftqq.com/{serverchan}.send", data={"title": title, "desp": text})
    wxpusher = _env("WXPUSHER_APP_TOKEN")
    wx_uids = [item.strip() for item in re.split(r"[,;]", _env("WXPUSHER_UID")) if item.strip()]
    if wxpusher and wx_uids:
        _post(
            "https://wxpusher.zjiecode.com/api/send/message",
            json={
                "appToken": wxpusher,
                "content": text,
                "summary": title,
                "contentType": 1,
                "uids": wx_uids,
            },
        )
    wecom = _env("WECOM_WEBHOOK")
    if wecom:
        _post(wecom, json={"msgtype": "markdown", "markdown": {"content": text}})
    dingtalk = _env("DINGTALK_WEBHOOK")
    if dingtalk:
        secret = _env("DINGTALK_SECRET")
        url = dingtalk
        if secret:
            timestamp = str(int(time.time() * 1000))
            string_to_sign = f"{timestamp}\n{secret}"
            sign = base64.b64encode(
                hmac.new(secret.encode(), string_to_sign.encode(), hashlib.sha256).digest()
            ).decode()
            separator = "&" if "?" in url else "?"
            url += f"{separator}timestamp={timestamp}&sign={urllib.parse.quote(sign)}"
        _post(url, json={"msgtype": "markdown", "markdown": {"title": title, "text": text}})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Croli multi-account daily check-in")
    parser.add_argument("--only", type=int, default=0, help="only run the 1-based account index")
    parser.add_argument("--no-notify", action="store_true")
    parser.add_argument(
        "--jsonl",
        default=os.getenv("CROLI_JSONL") or "croli_results.jsonl",
        help="append one JSON object per account",
    )
    parser.add_argument("--version", action="version", version=VERSION)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    _configure_stdio()
    args = build_parser().parse_args(argv)
    try:
        accounts = load_accounts()
    except ValueError as exc:
        print(f"❌ 账号配置错误：{_sanitize(exc)}", file=sys.stderr)
        return 2
    if args.only:
        if args.only < 1 or args.only > len(accounts):
            print(f"❌ --only 超出范围：{args.only}", file=sys.stderr)
            return 2
        accounts = [accounts[args.only - 1]]
    if not accounts:
        print("❌ 未配置 CROLI_TOKENS 或 CROLI_TOKEN", file=sys.stderr)
        return 2

    results: List[AccountResult] = []
    for account in accounts:
        try:
            result = run_account(account)
        except Exception as exc:
            result = AccountResult(
                account=account,
                ok=False,
                outcome="failed",
                message=_sanitize(exc),
            )
        results.append(result)
        append_jsonl(args.jsonl, result)

    summary = format_summary(results)
    print("\n" + summary)
    if not args.no_notify:
        notify(summary, results)
    return 0 if all(result.ok for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
