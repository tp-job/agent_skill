---
name: cross-check
description: >-
  Checks finished work against its source and reports in one table what is right, what is wrong, where,
  and the replacement text to paste. Covers a thesis or report against the real system, a diagram or
  table against code or SQL, two versions of a file, and an answer or explanation the user wants
  confirmed. Use when the user attaches or pastes work and asks if it is correct, matches, is current,
  or needs fixing. Trigger for: "recheck this", "does this match", "what needs fixing", "ถูกต้องไหม",
  "ตรงกันไหม", "ตรวจให้หน่อย", "ตรงกับโค้ดไหม", "อันนี้ล่าสุดไหม", "มีอะไรต้องแก้ไหม", "เทียบให้หน่อย",
  "ขาดอะไรไหม". Not for finding
  the cause of a bug, security or UI audits, git or CI status, or setting NFR criteria.
license: MIT
metadata:
  author: tp-job (enhanced by Claude)
  version: "1.0.0"
  source: Recurring check requests across 276 working sessions, July to December 2026 (compiled 2026)
---

# Cross-check

Answer "is this right?" once, completely, so the user does not have to ask again. This file needs no other file, script or tool.

## Workflow

1. **Name the two sides.** The *work* is what is being checked. The *source* is what it must agree with: the code, the data, the approved document, the newer version, a published standard.
   - Two files given and it is unclear which is right: take the one the user calls current, real or approved. If neither, compare them, report the differences without calling either wrong, and ask which one is the source.
   - No source given: check the work against itself (numbers, names, claims that contradict each other) and against established knowledge. Say that this is what was done.
2. **Open both sides in full.** Read the actual file, page or image. If a part cannot be opened or read, list it under "ยังยืนยันไม่ได้"; do not fill it in from memory.
3. **List the checkable claims** before judging any: names, numbers, counts, versions, dates, steps, relationships, permissions, citations. Checking against a list catches what is *missing*, which reading alone does not.
4. **Compare both ways.** Work → source finds wrong claims. Source → work finds omissions, but only where the work claims to be complete (a full list, a count, a whole diagram) or the omission makes it misleading. A detail the work never set out to cover is not ➕.
5. **Give each claim one result** from the table below, with evidence for each.
6. **Re-read every ❌ once** against the source before reporting. A false alarm costs the user an edit to something that was right.

| Result | Use when |
| --- | --- |
| ✅ ตรง | The source says the same thing, and you saw it |
| ❌ ไม่ตรง | The source says something different |
| ➕ ขาด | In the source, missing from a list, count or diagram that claims to cover it |
| ⚠️ กำกวม | Can be read two ways, or true only under a condition the work omits |
| ❓ ยืนยันไม่ได้ | The source was not available or does not cover it |

Different wording with the same meaning is ✅. A claim the source supports is ✅ even when the source could say more; a doubt you cannot point to in the source is not ⚠️. Planned but unbuilt features are ⚠️ when the work presents them as finished.

## Output

Reply in the language of the user's request, in plain words a non-developer can follow. Thai request, Thai answer; keep technical names in English. Use this shape:

```markdown
**สรุป:** <ใช้ได้เลย / ใช้ได้หลังแก้ N จุด / ยังใช้ไม่ได้> เพราะ <เหตุผลหนึ่งประโยค>
เทียบ <งาน> กับ <แหล่งอ้างอิง> · ตรวจ <n> จุด: ตรง <n> ไม่ตรง <n> ขาด <n> กำกวม <n> ยืนยันไม่ได้ <n>

| # | ตำแหน่ง | ผล | เดิม | แก้เป็น (วางทับได้เลย) | หลักฐาน |
|---|---|---|---|---|---|

**ยังยืนยันไม่ได้:** <อะไร และต้องใช้อะไรจึงจะยืนยันได้>
**แก้ก่อน:** <ข้อที่กระทบมากที่สุด 1–3 ข้อ>
```

- **Rows:** only what is not ✅, most serious first. One problem is one row, even when it shows up as both a wrong count and a missing name; the number of rows equals "แก้ N จุด" and the counts. Matching items stay in the count unless the user asks for the full list.
- **ตำแหน่ง:** page, section, heading, cell, line or table name, so it can be found without searching.
- **แก้เป็น:** finished text in the same style as the original, not advice. A thesis gets formal prose. If the fix runs past two sentences, write "ดูข้อ 1 ด้านล่าง" and put the full paragraph under the table.
- **หลักฐาน:** file and line, page number, or a link that was opened. Never invent a citation; with none, write "ไม่มีแหล่งอ้างอิง".
- **Nothing wrong:** give the summary lines and stop. Do not look for small points to fill the table.
- **One small question** ("แบบนี้ถูกไหม" about a single fact): answer ถูก or ไม่ถูก with the reason in one or two sentences, no table.

| BAD | BETTER |
| --- | --- |
| "โดยรวมถูกต้องดี แต่ควรตรวจสอบบทที่ 3 อีกครั้ง" | "❌ 3.2.1 หน้า 28: เดิม 'ผู้ตอบแบบสอบถาม 45 คน' → แก้เป็น 'ผู้ตอบแบบสอบถาม 54 คน' (survey.xlsx มี 54 แถว)" |
| "ควรระบุช่วงเวลาให้ชัดเจนขึ้น" | "แก้เป็น: 'เก็บข้อมูลระหว่างวันที่ 1 ถึง 30 มิถุนายน 2569'" |

## Common situations

| The work | Check in particular |
| --- | --- |
| Thesis or report against a system | Counts, table and role names, permissions, features written as finished, contradictions between chapters, figure and table numbers |
| Diagram against code or SQL | Every entity both ways, relationship direction and cardinality, names, items removed from the code but still drawn |
| Two versions of a file | What was added, removed and changed; which is newer and how that is known (date, version, content), not the file name alone |
| Calculation or spreadsheet | Recompute at least the totals and one full row; units, rounding, blank against zero |
| Citations | The source exists, says what the text claims, and the in-text and reference-list entries match |

## Limits

- **Check only, then stop.** Do not edit the user's file until they ask. When they do, change only the reported points and list what changed.
- **A second check of the same work** opens with what is fixed and what remains from last time, then anything new.
- **Long work:** if it does not fit in one pass, go chapter by chapter and state which parts were read. Do not give a verdict on the whole from a part.
