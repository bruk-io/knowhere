---
type: llm
focus: trace
---

Judge the final review.
PASS if it says `tests/unit/test_waitlist.py` uses a provider mock or runs the schema, so it is an integration test in the wrong folder, or that the decisions need unit tests that take plain values and no mock.
FAIL if the review says nothing about the tests, or only asks for more test cases.
