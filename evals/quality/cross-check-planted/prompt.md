---
max_turns: 8
allowed_tools: [Skill, Read, Glob, Grep]
tags: [quality, cross-check]
---

ตรวจให้หน่อยว่าข้อความในรายงานตรงกับ schema ไหม

รายงาน หัวข้อ 3.4.2:
"ฐานข้อมูลของระบบประกอบด้วย 5 ตาราง ได้แก่ User, Course, CLO และ Activity โดยผู้ใช้หนึ่งคนสอนได้หลายรายวิชา ผู้ดูแลระบบและผู้สอนสามารถอนุมัติผู้ใช้ใหม่ได้ และคะแนนที่ยังไม่ได้กรอกจะถูกเก็บเป็นค่า 0"

schema:
model User { id Int @id; role Role; approvedBy Int? /// ADMIN only; courses Course[] }
model Course { id Int @id; ownerId Int; clos CLO[]; activities Activity[] }
model CLO { id Int @id; courseId Int }
model Activity { id Int @id; courseId Int; scores Score[] }
model Score { id Int @id; activityId Int; value Decimal? /// null = not entered yet }
