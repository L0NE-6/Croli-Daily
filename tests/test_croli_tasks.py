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

    def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, "json": kwargs.get("json")})
        if not self.responses:
            raise AssertionError("unexpected request %s %s" % (method, url))
        return self.responses.pop(0)

    def close(self):
        pass


def account():
    return daily.Account("主号", "jwt-token")


def task(key, task_id, status="available", milestones=None, period_key="2026-12-18"):
    return {
        "id": task_id,
        "key": key,
        "status": status,
        "periodKey": period_key,
        "milestones": milestones if milestones is not None else [],
    }


def home(*tasks):
    return {"programs": [{"tasks": list(tasks)}]}


class CroliTaskCenterTests(unittest.TestCase):
    def test_first_chat_event_then_claim(self):
        checkin_done = task("daily-checkin", "task-1", "claimed",
                            [{"index": 0, "credits": 100, "status": "claimed"}])
        first_chat_open = task("daily-first-chat", "task-fc", "available",
                               [{"index": 0, "credits": 200, "status": "in_progress"}])
        first_chat_claimable = task("daily-first-chat", "task-fc", "claimable",
                                    [{"index": 0, "credits": 200, "status": "claimable"}])
        first_chat_done = task("daily-first-chat", "task-fc", "claimed",
                               [{"index": 0, "credits": 200, "status": "claimed"}])
        session = FakeSession([
            FakeResponse(home(checkin_done, first_chat_open)),
            FakeResponse({"autoGrantedCredits": 200}),
            FakeResponse(home(checkin_done, first_chat_claimable)),
            FakeResponse({"autoGrantedCredits": 0}),
            FakeResponse(home(checkin_done, first_chat_done)),
        ])

        result = daily.run_account(account(), session=session)

        self.assertTrue(result.ok)
        self.assertEqual("claimed", result.outcome)
        self.assertEqual(200, result.credit)
        self.assertIn("每日首次对话奖励已领取", result.message)

        event_call = next(call for call in session.calls if call["url"].endswith(daily.OPS_EVENTS_PATH))
        self.assertEqual(daily.FIRST_CHAT_EVENT_KEY, event_call["json"]["eventKey"])
        self.assertEqual({"source": "task_center"}, event_call["json"]["metadata"])
        self.assertRegex(
            event_call["json"]["eventId"],
            r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        )
        claim_call = next(call for call in session.calls if call["url"].endswith("/v1/ops/tasks/task-fc/claim"))
        self.assertEqual({"milestoneIndex": 0, "periodKey": "2026-12-18"}, claim_call["json"])

    def test_first_chat_claimable_milestone_claims_directly(self):
        checkin_done = task("daily-checkin", "task-1", "claimed")
        first_chat_claimable = task("daily-first-chat", "task-fc", "claimable",
                                    [{"index": 2, "credits": 200, "status": "claimable"}],
                                    period_key="period-x")
        first_chat_done = task("daily-first-chat", "task-fc", "claimed",
                               [{"index": 2, "credits": 200, "status": "claimed"}], period_key="period-x")
        session = FakeSession([
            FakeResponse(home(checkin_done, first_chat_claimable)),
            FakeResponse({"autoGrantedCredits": 200}),
            FakeResponse(home(checkin_done, first_chat_done)),
        ])

        result = daily.run_account(account(), session=session)

        self.assertTrue(result.ok)
        self.assertEqual("claimed", result.outcome)
        self.assertEqual(200, result.credit)
        self.assertFalse(any(call["url"].endswith(daily.OPS_EVENTS_PATH) for call in session.calls))
        claim_call = next(call for call in session.calls if call["url"].endswith("/v1/ops/tasks/task-fc/claim"))
        self.assertEqual({"milestoneIndex": 2, "periodKey": "period-x"}, claim_call["json"])

    def test_first_chat_already_done_skips_event(self):
        checkin_done = task("daily-checkin", "task-1", "claimed")
        first_chat_done = task("daily-first-chat", "task-fc", "claimed")
        session = FakeSession([FakeResponse(home(checkin_done, first_chat_done))])

        result = daily.run_account(account(), session=session)

        self.assertTrue(result.ok)
        self.assertEqual("done", result.outcome)
        self.assertEqual(1, len(session.calls))
        self.assertIn("今日首次对话奖励已领取", result.message)

    def test_other_claimable_task_is_claimed(self):
        checkin_done = task("daily-checkin", "task-1", "claimed")
        other = task("survey-feedback", "task-2", "claimable",
                     [{"index": 0, "credits": 200, "status": "claimable"}], period_key="p1")
        session = FakeSession([
            FakeResponse(home(checkin_done, other)),
            FakeResponse({"creditsAwarded": 200}),
        ])

        result = daily.run_account(account(), session=session)

        self.assertTrue(result.ok)
        self.assertIn("已领取其他任务 1 个", result.message)
        claim_call = next(call for call in session.calls if call["url"].endswith("/v1/ops/tasks/task-2/claim"))
        self.assertEqual({"milestoneIndex": 0, "periodKey": "p1"}, claim_call["json"])

    def test_task_claimable_helper(self):
        self.assertEqual(
            {"milestoneIndex": 1, "periodKey": "p"},
            daily.task_claimable(task("k", "id", "available",
                                      [{"index": 1, "status": "claimable"}], period_key="p")),
        )
        self.assertEqual(
            {"milestoneIndex": 0, "periodKey": ""},
            daily.task_claimable({"key": "k", "status": "claimable"}),
        )
        self.assertIsNone(daily.task_claimable(task("k", "id", "available")))


if __name__ == "__main__":
    unittest.main()
