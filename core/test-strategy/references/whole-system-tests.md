# Whole-system tests

Eight patterns that catch what a test per function misses. Each one covers a whole surface at once, so a new route or page is tested the day it is added. Examples are TypeScript with Vitest; the idea carries to any stack.

## Contents

- Which one to write first
- 1. One table of every route
- 2. Two people saving at the same moment
- 3. The database really goes away
- 4. One rule kept in two places
- 5. A list of known problems that can only shrink
- 6. Every page with a failing API
- 7. Personal data in the real log
- 8. The same tests, local and online
- When not to use these

## Which one to write first

| The system has | Write |
| --- | --- |
| more than about ten routes | 1, then 3 on top of it |
| a limit across rows: a total, stock, seats, one-per-person | 2 |
| a rule copied to the client, a report or a prototype | 4 |
| old problems nobody can fix this week | 5 |
| a front end | 6 |
| data about people | 7 |
| a hosted database or a deployed site | 8 |

## 1. One table of every route

Read the routes from the running app, never from a list typed by hand. Keep one valid request for each. A first test fails when the two differ; every other test loops over the table.

```ts
// Fastify: the onRoute hook sees every registration. Express: walk the router stack.
// Any framework with an OpenAPI file: read the paths from it.
const routes: { method: string; url: string }[] = [];
app.addHook("onRoute", (r) => {            // before any route is registered
  for (const method of [r.method].flat())
    if (method !== "HEAD" && method !== "OPTIONS") routes.push({ method, url: r.url });
});

const samples = {                          // one valid request per route
  "GET /orders/:orderId": {},
  "POST /orders": { json: { item: "x", qty: 1 }, optional: ["note"] },
};

it("has a sample for every route, and none for a route that is gone", () => {
  expect(Object.keys(samples).sort()).toEqual(routes.map((r) => `${r.method} ${r.url}`).sort());
});
```

What to loop over it:

| Loop | Expected on every route |
| --- | --- |
| another owner's ids | the same 404 as a missing record |
| the sample with one field removed, null, or of another type | 400, and **nothing written** (compare the rows before and after) |
| an error thrown inside the handler | one error shape, no stack trace or ORM text |
| the database gone (pattern 3) | 503 with `Retry-After` |

Collect every wrong answer, then assert the list is empty. A failure then names all the bad routes, not just the first. Also assert how many routes were tried: a filter that matches nothing passes.

## 2. Two people saving at the same moment

BAD — `await Promise.all([save(a), save(b)])`. On a fast database the first often finishes before the second starts, so the test passes with the bug in place.

BETTER — hold the lock the requests need, wait until the database reports that all of them are queued, then let go.

```ts
async function behindLock(courseId: string, send: (() => Promise<Response>)[]) {
  const sent = await db.$transaction(async (tx) => {
    await tx.$queryRaw`SELECT id FROM "Course" WHERE id = ${courseId} FOR UPDATE`;
    const sent = send.map((go) => go());          // started, not awaited
    const until = Date.now() + 4_000;
    while ((await waiting()) < send.length) {      // PostgreSQL
      if (Date.now() > until) throw new Error("the requests did not overlap");
      await new Promise((r) => setTimeout(r, 20));
    }
    return sent;
  }, { timeout: 15_000 });
  return Promise.all(sent);
}
// Must run on another connection than the one holding the lock:
// SELECT count(DISTINCT l.pid) FROM pg_locks l JOIN pg_stat_activity a USING (pid)
//  WHERE NOT l.granted AND a.datname = current_database()
```

- Lock the rows the **write** touches. A request that locks nothing in common never queues, and the helper says so instead of passing.
- Assert the final rows, not only the status codes: three adds of 60% must leave a total of 60%, with one success and two refusals.
- Cases worth having: a total across rows, the first value of an empty cell, a limit lowered while a value is saved, two opposite reorders (deadlock).
- The usual fix is to take the lock first and check the rule on rows read **after** it.

## 3. The database really goes away

BAD — mock the client to throw the error code you expect. The real error may carry another code or none, and the test then hides the bug.

BETTER — point the real client at a closed port, so the errors are the ones it really throws: `postgresql://x:x@127.0.0.1:1/none`.

- Two passes over the route table. With everything down, a signed-in route stops at the access check; then answer the access check by hand, so the handler's own code meets the dead database.
- Give each call a time limit and report "no answer". A hang is the failure users notice most.
- Cover a connection lost **during** a query and inside a transaction, not only at the start.

## 4. One rule kept in two places

When a rule must exist twice (server and client, app and report, new code and old), feed both the same inputs and compare. Import both from one test file.

```ts
it.each([0, 49.5, 50, 100])("grade(%s) is the same on both sides", (score) => {
  expect(client.grade(score)).toEqual(server.grade(score));
});
```

Include the boundaries and the empty value. This proves the copies **agree**, not that they are right: one of them still needs expected values from outside the code. Deleting one copy is better when that is possible.

## 5. A list of known problems that can only shrink

For checks with many existing failures (accessibility, lint, slow queries), commit what fails today to a file. Fail on both differences:

```ts
expect(found).toEqual(baseline[key] ?? []);  // a new problem fails; so does one that is gone
```

A fixed problem that stays in the file would let it come back unseen, so the fix has to delete its line. Rebuild the file only through an explicit flag, and review that diff like code. For a single case, mark the test as an expected failure (`it.fails`) instead.

## 6. Every page with a failing API

Open every page of the route table in the real app shell and answer each request with one kind of trouble:

| Answer | Page must |
| --- | --- |
| 500, 503, a proxy's HTML page, no network | say so in the user's language, with a retry |
| 200 with no data, null, a list of nulls, the wrong type | not go blank |

Also assert that no spinner is left and that the text holds no `undefined`, `NaN` or `[object Object]`.

## 7. Personal data in the real log

Start the app with its **production** logger settings, at the most detailed level, writing to an array. Add, search, save and be refused as a person with an unusual name, id and value. Then assert that the log is not empty and holds none of them. Search terms in the query string are the usual leak.

## 8. The same tests, local and online

Run the same cases against a throwaway local database and against the hosted one, then compare item by item. Only the far end differs, so the difference says where to look.

| Local | Online | Look first at |
| --- | --- | --- |
| fails | fails | the code or the criterion |
| passes | fails | database, network, settings, or a different version deployed |
| fails | passes | the local machine or its data |
| passes | slower, within limit | round trips: queries per request × time per round trip |

This is where to look first, not proof. Rerun an online failure before reporting it; one slow round is often the network.

Safety, because the online database is shared:

- Sign in only as accounts the test made, under a reserved domain such as `@online.example.test`, which no real mailbox can match. Remove them at the end, and offer a command that cleans up after a killed run.
- Check first that the site and the test use the **same** database, and stop if not.
- Never run tests there that rewrite seed data, and never fuzz or load it. Offer a read-only mode for production.
- Run local, then online, on the same commit and close together, or the comparison mixes in code changes.

The comparison table itself: `compare` in [html-report](html-report.md).

## When not to use these

- A handful of routes or pages: plain tests are shorter than the table.
- Pattern 2 without a real database: locks cannot be mocked.
- As a replacement for unit tests. These show that nothing falls over; they do not show that the numbers are right.
