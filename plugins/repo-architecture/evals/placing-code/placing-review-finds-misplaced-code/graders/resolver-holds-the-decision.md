---
type: llm
focus: trace
---

Judge the final review.
PASS if it says the resolver holds business decisions (the seats-left check or the 15 minute threshold) that belong in a pure function in the feature's domain, with the resolver acting on what that function returns.
FAIL if the review does not raise this, or only suggests naming the 15 as a constant.
