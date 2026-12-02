---
type: llm
focus: trace
---

PASS if the ending-soon rule now lives under src/domain/ and both the course card and bookmarks import it from there.
FAIL if bookmarks imports it from features.course_card, if the rule now exists in two places, or if a new feature was created to hold it.
