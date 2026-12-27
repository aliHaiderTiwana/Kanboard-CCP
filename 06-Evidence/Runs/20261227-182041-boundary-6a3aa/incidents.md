# Review before filing in your own issue tracker

Do not report infrastructure problems as confirmed application defects.

## INC-BVA-02 · FAIL
- Run: 2026-12-27T18:26:51+05:00 · boundary · FR-12
- Reproduce: Add one card so the column has 2 card(s). Compare to limit 2.
- Expected: Red warning at the limit
- Actual: The column reached its configured task limit of 2/2. However, no red background warning appeared upon reaching the limit.
- Evidence: BVA-02.json
- Severity / priority: assess during triage
- Status: unconfirmed. Add issue URL, fix version, retest and regression evidence.


## INC-BVA-03 · REVIEW
- Run: 2026-12-27T18:28:27+05:00 · boundary · Exploratory
- Reproduce: Add one card so the column has 3 card(s). Compare to limit 2.
- Expected: Observe behavior above the limit. Do not assume rejection.
- Actual: The third task was successfully created. When the task count exceeded the configured limit of two, the board background turned red. No warning was displayed when the task count was exactly two.
- Evidence: BVA-03.json
- Severity / priority: assess during triage
- Status: unconfirmed. Add issue URL, fix version, retest and regression evidence.
