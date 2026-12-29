# Changelog

## v1.0.1 - 2026-12-29

- Task center (carried over from the 2026-12-18 code commit): report the
  `agent_turn_completed` event and claim the `daily-first-chat` reward, then
  claim any other `claimable` task milestones via `POST /v1/ops/tasks/{id}/claim`
  (`milestoneIndex` + `periodKey`).
- Outbound User-Agent aligned with the web client
  (`Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:140.0) Gecko/20100101 Firefox/140.0`)
  instead of the custom `Croli/1.0` string.
- Tests cover the browser UA; 12 offline tests pass.

## v1.0.0 - 2026-11-24

- Added multi-account Croli daily check-in.
- Added `programs[].tasks[]` discovery, `daily-checkin` task selection, and `{taskId}` claim submission.
- Added `alreadyCheckedIn` / `creditsAwarded` handling and strict home/balance readback.
- Added JSONL results, GitHub Actions, offline tests, and six-language docs.
