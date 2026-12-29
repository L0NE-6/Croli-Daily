import json
import os
import tempfile
import unittest

import croli_daily as daily


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self.payload = payload
        self.status_code = status_code

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.headers = {}
        self.closed = False

    def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, "json": kwargs.get("json")})
        if not self.responses:
            raise AssertionError("unexpected request")
        return self.responses.pop(0)

    def close(self):
        self.closed = True


def home(status="incomplete", task_id="task-1"):
    return {
        "programs": [
            {
                "tasks": [
                    {
                        "id": task_id,
                        "key": "daily-checkin",
                        "status": status,
                        "milestones": [{"index": 0, "credits": 10, "status": status}],
                    }
                ]
            }
        ]
    }


def account():
    return daily.Account("主号", "jwt-token")


class CroliDailyTests(unittest.TestCase):
    def test_parse_label_and_bearer(self):
        accounts = daily.parse_accounts("主号|Bearer jwt-a\njwt-b")
        self.assertEqual(accounts[0].label, "主号")
        self.assertEqual(accounts[0].token, "jwt-a")
        self.assertEqual(accounts[1].token, "jwt-b")

    def test_already_claimed_is_done(self):
        session = FakeSession([FakeResponse(home("claimed"))])
        result = daily.run_account(account(), session=session)
        self.assertTrue(result.ok)
        self.assertEqual(result.outcome, "done")
        self.assertEqual(len(session.calls), 1)

    def test_full_checkin_uses_task_id_and_readback(self):
        session = FakeSession(
            [
                FakeResponse(home()),
                FakeResponse({"data": {"balance": 100}}),
                FakeResponse({"creditsAwarded": 10, "alreadyCheckedIn": False}),
                FakeResponse(home("claimed")),
                FakeResponse({"data": {"balance": 110}}),
            ]
        )
        result = daily.run_account(account(), session=session)
        self.assertTrue(result.ok)
        self.assertEqual(result.outcome, "claimed")
        self.assertEqual(result.credit, 10)
        self.assertEqual(session.calls[2]["json"], {"taskId": "task-1"})
        self.assertEqual(session.calls[3]["url"], daily.CREDITS_BASE + daily.OPS_HOME_PATH)

    def test_already_checked_response_still_requires_readback(self):
        session = FakeSession(
            [
                FakeResponse(home()),
                FakeResponse({"data": {"balance": 100}}),
                FakeResponse({"creditsAwarded": 0, "alreadyCheckedIn": True}),
                FakeResponse(home("incomplete")),
                FakeResponse({"data": {"balance": 100}}),
            ]
        )
        with self.assertRaises(daily.ApiError):
            daily.run_account(account(), session=session)

    def test_missing_daily_task_is_protocol_error(self):
        session = FakeSession([FakeResponse({"programs": [{"tasks": []}]})])
        with self.assertRaises(daily.ProtocolError):
            daily.run_account(account(), session=session)

    def test_jsonl_has_no_token(self):
        result = daily.AccountResult(account(), True, "done", "ok", detail={"task": "done"})
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "result.jsonl")
            daily.append_jsonl(path, result)
            with open(path, encoding="utf-8") as handle:
                line = handle.readline()
        self.assertNotIn("jwt-token", line)
        self.assertEqual(json.loads(line)["provider"], "croli")

    def test_session_user_agent_matches_browser(self):
        session = daily.make_session(account())
        ua = session.headers["User-Agent"]
        self.assertIn("Firefox/140.0", ua)
        self.assertNotIn("Croli/1.0", ua)
        session.close()


if __name__ == "__main__":
    unittest.main()
