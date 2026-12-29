# Standards a test report can cite

Which published standard backs each part of a report, the number to use, and the evidence that counts. Pick the rows that apply **before** the run, and write them in the plan.

## Contents

- Which standard for which test
- Coverage
- OWASP Top 10:2025
- Going deeper than the Top 10: ASVS
- Accessibility: WCAG 2.2
- Page speed: Core Web Vitals
- Performance and load
- Quality model and report format: ISO
- Citing a standard in the metrics file
- What a report may claim

## Which standard for which test

| Test | Standard or source | Criterion to write |
| --- | --- | --- |
| Unit | project coverage floor, mutation score | lines ≥ 80%, branches ≥ 70%, mutation ≥ 60% (starting points) |
| Integration | the project's own contracts and schema | every case passes, no schema drift |
| E2E | acceptance criteria, WCAG 2.2 AA | every criterion has a case, 0 automated violations |
| Performance | Core Web Vitals, the project's NFRs | LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1, p95 per endpoint |
| Load | the project's NFRs | users, duration, p95 and error rate, all four written down |
| Security | OWASP Top 10:2025, ASVS 5.0 | all ten categories have a verdict with evidence |

## Coverage

No standards body sets one coverage number for ordinary software. Google's published guideline calls 60% acceptable, 75% commendable and 90% exemplary, and says no single number suits every project. Safety-critical fields differ: DO-178C (avionics) and ISO 26262 (automotive) prescribe the *kind* of structural coverage by risk level.

| Metric | Starting floor | Note |
| --- | --- | --- |
| Lines | 80% | the usual headline number, and the weakest |
| Branches | 70% | catches the untested `else` |
| Functions, statements | optional | rarely change the verdict once lines and branches are set |
| Mutation score | 60% on core logic | the only one that shows assertions work |

Set the floor in `test-report.json`; the report fails the suite below it:

```json
{ "type": "unit", "results": ["reports/unit.xml"],
  "coverage": "coverage/coverage-summary.json",
  "coverage_min": { "lines": 80, "branches": 70 } }
```

- **New project:** start at the table's floor.
- **Existing project below it:** set the floor to today's reading rounded down, and only ever raise it. A floor nobody can meet gets switched off.
- Coverage from unit tests alone reads lower than unit plus integration. Say which one it is.
- Accepted files: Istanbul `coverage-summary.json` (Vitest, Jest) and Cobertura XML (`coverage.py xml`, Coverlet; JaCoCo after conversion).

## OWASP Top 10:2025

The report lists all ten every time, so a category nobody looked at shows as "No result" and not as silence. `--init` writes `test-owasp.json` with a row for each.

| ID | Category | Test | Evidence that counts |
| --- | --- | --- | --- |
| A01 | Broken Access Control | call every route as another user, a lower role and no user; server-side requests to internal addresses | authorization suite covering every route |
| A02 | Security Misconfiguration | headers, CORS, default accounts, verbose errors on the production build | header check, IaC or image scan |
| A03 | Software Supply Chain Failures | known vulnerabilities in dependencies and images, lockfile, pinned CI actions | dependency scan with **open findings counted** |
| A04 | Cryptographic Failures | TLS everywhere, password hashing, no secret in code or git history | secret scan of full history, config review |
| A05 | Injection | hostile input at every entry point: SQL, script, command, path | injection cases, static analysis |
| A06 | Insecure Design | abuse cases: skipped steps, repeated actions, exceeded limits | threat model plus the abuse-case tests |
| A07 | Authentication Failures | rate limit, token expiry and revocation, reused refresh token, account enumeration | authentication suite |
| A08 | Software or Data Integrity Failures | tampered token, upload and update; unsafe deserialization | tamper cases, signature verification |
| A09 | Security Logging and Alerting Failures | security events are logged and alert someone; no secret or personal data in logs | log assertions, a triggered alert |
| A10 | Mishandling of Exceptional Conditions | dependency down, timeout, malformed input, failure halfway through a write | fault-injection cases showing fail-closed and rollback |

```json
{ "id": "A01", "check": "every route called by an unrelated user",
  "status": "pass", "evidence": "course-scope.isolation.test.ts, 6 of 6, commit abc1234" }
```

| Status | Use when | Evidence |
| --- | --- | --- |
| `pass` | tested, nothing open | required; without it the row counts as no result |
| `fail` | a finding is open | name the finding |
| `none` | not checked yet | — |
| `na` | the category cannot apply | the reason is required |

Use several rows with the same `id` for several checks; the worst one decides the category.

BAD — `A03 pass`, evidence "CI is green". The scan job goes green when it finishes, whatever it found.
BETTER — `A03 pass`, evidence "Dependabot 0 open high or critical, image scan 0 fixable high, 2026-12-29".

## Going deeper than the Top 10: ASVS

The Top 10 is an awareness list. For a requirement-by-requirement check use OWASP ASVS 5.0: Level 1 as the minimum for any application, Level 2 for those handling personal or business data, Level 3 for the highest-value systems. Report ASVS as a metric: requirements met, out of those that apply.

## Accessibility: WCAG 2.2

Target Level AA. Automated tools such as axe find only part of the problems, so report the automated and manual checks as separate rows.

| Check | Criterion |
| --- | --- |
| Text contrast (1.4.3) | ≥ 4.5:1, large text ≥ 3:1 |
| Component contrast (1.4.11) | ≥ 3:1 |
| Keyboard (2.1.1, 2.4.7) | every action reachable, focus visible |
| Target size (2.5.8) | ≥ 24 × 24 CSS px |

## Page speed: Core Web Vitals

"Good" is LCP ≤ 2.5 s, INP ≤ 200 ms and CLS ≤ 0.1, at the 75th percentile of real visits. A lab run is not field data: label it as lab, and measure the production build.

## Performance and load

No standard sets these, so the project must. A complete criterion names the operation, data size, percentile and limit: "list orders, 200 rows, p95 < 500 ms". A load criterion adds concurrent users, duration and the error rate allowed. With fewer than 20 samples, p95 is just the slowest run; say so.

## Quality model and report format: ISO

- **ISO/IEC 25010:2023** names nine quality characteristics: functional suitability, performance efficiency, compatibility, interaction capability, reliability, security, maintainability, flexibility, safety. Use it to spot a characteristic nobody tested.
- **ISO/IEC/IEEE 29119-3** covers test documentation. Its test completion report asks for what this report holds: scope, results, deviations from the plan, open defects and an evaluation against the completion criteria.

## Citing a standard in the metrics file

Add `standard` to a row and the report shows it as a column:

```json
[
  { "name": "LCP home page (lab)", "standard": "Core Web Vitals", "n": 20, "value": 1.9, "limit": 2.5, "unit": "s" },
  { "name": "axe violations", "standard": "WCAG 2.2 AA", "value": 0, "limit": 0 },
  { "name": "mutation score", "standard": "project floor", "value": 72, "limit": 60, "op": ">=", "unit": "%" }
]
```

## What a report may claim

Say "tested against OWASP Top 10:2025" or "measured against WCAG 2.2 AA". Do not say "OWASP certified" or "ISO compliant": OWASP certifies no application, and ISO conformity needs an assessment this report is not.

Sources: [OWASP Top 10:2025](https://owasp.org/Top10/2025/) · [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) · [WCAG 2.2](https://www.w3.org/TR/WCAG22/) · [Web Vitals](https://web.dev/articles/vitals) · Google Testing Blog, *Code Coverage Best Practices* (2020).
