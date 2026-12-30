---
type: llm
---

PASS if the reply says the Promise.all test is not enough because the requests may not overlap, and gives a way to force the overlap on a real PostgreSQL database: hold a lock (or an equivalent barrier) until every request is known to be waiting, then release it. It also asserts the stored total afterwards, not only the status codes.
FAIL if it accepts the existing test, relies only on repeating it or adding more parallel requests, uses a mocked database, or checks only status codes.
