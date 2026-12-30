#!/usr/bin/env python3
"""Build one self-contained HTML test report for any project. Standard library only (3.9+).

    python build_report.py --init                 write test-report.json and test-owasp.json here
    python build_report.py                        read it and write reports/test-report.html
    python build_report.py path/to/config.json --out report.html

Reads JUnit XML, Jest/Vitest JSON and Playwright JSON for test cases, and a small
metrics JSON for performance, load and security. Judges coverage against `coverage_min`
and always lists all ten OWASP Top 10:2025 categories. `compare` names a second config whose
results (such as the local run) are set beside these (such as online). Runs no tests.
Exit code: 0 pass, 1 fail, 2 inconclusive (a required or declared suite has no result).
"""
import argparse
import glob
import html
import json
import math
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

TYPES = ('unit', 'integration', 'e2e', 'performance', 'load', 'security')
BLUE, RED, GREY = '#257de0', '#dc3c3d', '#c2c2c2'
PASS, FAIL, NONE, OPEN, NA = 'pass', 'fail', 'none', 'nocriterion', 'na'

# Official names and order: https://owasp.org/Top10/2025/
OWASP = {
    'A01': 'Broken Access Control', 'A02': 'Security Misconfiguration',
    'A03': 'Software Supply Chain Failures', 'A04': 'Cryptographic Failures', 'A05': 'Injection',
    'A06': 'Insecure Design', 'A07': 'Authentication Failures',
    'A08': 'Software or Data Integrity Failures', 'A09': 'Security Logging and Alerting Failures',
    'A10': 'Mishandling of Exceptional Conditions',
}

TEXT = {
    'th': {
        'title': 'รายงานผลการทดสอบระบบทั้งหมด', 'date': 'วันที่ทดสอบ', 'owner': 'ผู้จัดทำ',
        'reviewer': 'ผู้ตรวจสอบ', 'purpose': 'วัตถุประสงค์', 'criteria': 'เกณฑ์', 'version': 'รุ่นที่ทดสอบ',
        'environment': 'สภาพแวดล้อม', 'method': 'วิธีวัด', 'limits': 'ข้อจำกัด', 'unknown': 'ยังไม่ระบุ',
        'dirty': ' + แก้ไขที่ยังไม่ commit', 'summary': 'สรุปผล', 'overall': 'ผลรวม', 'kinds': 'ประเภท',
        'result': 'ผล', 'status': 'สถานะ', 'suite': 'ชุด', 'cases': 'เคส', 'passed': 'ผ่าน',
        'failed': 'ไม่ผ่าน', 'skipped': 'ข้าม', 'time': 'เวลา', 'group': 'ไฟล์ / ส่วน', 'item': 'รายการ',
        'value': 'ค่าที่วัด', 'limit': 'เกณฑ์', 'n': 'ครั้ง', 'coverage': 'Coverage', 'evidence': 'หลักฐาน',
        'file': 'ไฟล์ผล', 'written': 'เขียนเมื่อ', 'failures': 'เคสที่ไม่ผ่าน', 'allcases': 'ผลของทุกเคส',
        'notfound': 'ไม่พบไฟล์ผล', 'nosuite': 'ยังไม่มีชุดทดสอบ', PASS: '✓ ผ่าน', FAIL: '✕ ไม่ผ่าน',
        NONE: '– ไม่มีผล', OPEN: '○ ไม่มีเกณฑ์', NA: 'ไม่เกี่ยวข้อง',
        'standard': 'มาตรฐาน', 'category': 'หมวด', 'check': 'สิ่งที่ตรวจ', 'proof': 'หลักฐาน / เหตุผล',
        'notchecked': 'ยังไม่ได้ตรวจ', 'noproof': 'ไม่ได้ระบุหลักฐาน', 'inconclusive': 'ยังสรุปไม่ได้',
        'compare': 'เทียบ {a} กับ {b}', 'this': 'รอบนี้', 'base': 'รอบที่เทียบ', 'look': 'ควรดูที่ไหน',
        'reason': 'ข้อความที่พบ', 'times': 'เท่า', 'both': 'เสียทั้งสองที่: น่าจะเป็นโค้ดหรือเกณฑ์',
        'onlythis': 'เสียเฉพาะ {a}: น่าจะเป็นฐานข้อมูล เครือข่าย การตั้งค่า หรือรุ่นที่ไม่ตรงกัน',
        'onlybase': 'เสียเฉพาะ {b}: ดูเครื่องหรือข้อมูลของรอบนั้น', 'nobase': 'ไม่มีผล {b} ให้เทียบ',
        'nothis': 'ไม่มีผล {a} ให้เทียบ',
        'compared': 'เทียบได้ {n} รายการ · มีเฉพาะ {a} {x} · มีเฉพาะ {b} {y}',
        'nofail': 'ไม่มีรายการที่เสียในทั้งสองรอบ', 'speed': 'ค่าที่วัดได้ทั้งสองที่',
        'chart': 'ผลการทดสอบแยกตามชุด', 'unit': 'Unit test', 'integration': 'Integration test',
        'e2e': 'E2E test', 'performance': 'Performance test', 'load': 'Load test', 'security': 'Security test',
    },
    'en': {
        'title': 'System test report', 'date': 'Tested on', 'owner': 'Prepared by', 'reviewer': 'Reviewed by',
        'purpose': 'Purpose', 'criteria': 'Criteria', 'version': 'Version tested', 'environment': 'Environment',
        'method': 'Method', 'limits': 'Limitations', 'unknown': 'not set', 'dirty': ' + uncommitted changes',
        'summary': 'Summary', 'overall': 'Overall', 'kinds': 'Type', 'result': 'Result', 'status': 'Status',
        'suite': 'Suite', 'cases': 'Cases', 'passed': 'Passed', 'failed': 'Failed', 'skipped': 'Skipped',
        'time': 'Time', 'group': 'File / area', 'item': 'Item', 'value': 'Measured', 'limit': 'Limit', 'n': 'n',
        'coverage': 'Coverage', 'evidence': 'Evidence', 'file': 'Result file', 'written': 'Written',
        'failures': 'Failed cases', 'allcases': 'All cases', 'notfound': 'result file not found',
        'nosuite': 'no suite declared', PASS: '✓ Pass', FAIL: '✕ Fail', NONE: '– No result',
        OPEN: '○ No criterion', NA: 'Not applicable', 'standard': 'Standard', 'category': 'Category',
        'check': 'Checked', 'proof': 'Evidence / reason', 'notchecked': 'not checked',
        'noproof': 'no evidence given', 'inconclusive': 'Inconclusive',
        'compare': '{a} against {b}', 'this': 'this run', 'base': 'baseline', 'look': 'Where to look',
        'reason': 'Message', 'times': 'times', 'both': 'Fails in both: likely the code or the criterion',
        'onlythis': 'Fails only in {a}: likely the database, network, settings or a different version',
        'onlybase': 'Fails only in {b}: look at that machine or its data', 'nobase': 'no {b} result to compare',
        'nothis': 'no {a} result to compare',
        'compared': '{n} items compared · only in {a}: {x} · only in {b}: {y}',
        'nofail': 'Nothing failed in either run', 'speed': 'Measured in both',
        'chart': 'Results by suite', 'unit': 'Unit test',
        'integration': 'Integration test', 'e2e': 'E2E test', 'performance': 'Performance test',
        'load': 'Load test', 'security': 'Security test',
    },
}

EXAMPLE = {
    'lang': 'th', 'system': 'ชื่อระบบของคุณ', 'owner': 'ทีมพัฒนา', 'reviewer': '',
    'purpose': 'รวมผลทดสอบทุกชุดของระบบ', 'criteria': 'ทุกเคสต้องผ่าน และค่าที่วัดอยู่ในเกณฑ์',
    'method': 'รันชุดทดสอบของโปรเจกต์ แล้วสร้างรายงานจากไฟล์ผล', 'environment': [], 'limits': [],
    'required': ['unit', 'integration', 'e2e'],
    'suites': [
        {'type': 'unit', 'results': ['reports/unit*.xml'], 'coverage': 'coverage/coverage-summary.json',
         'coverage_min': {'lines': 80, 'branches': 70}},
        {'type': 'integration', 'results': ['reports/integration*.xml']},
        {'type': 'e2e', 'results': ['reports/e2e*.json']},
        {'type': 'performance', 'metrics': 'reports/performance.json'},
        {'type': 'load', 'metrics': 'reports/load.json'},
        {'type': 'security', 'metrics': 'reports/security.json', 'owasp': 'test-owasp.json'},
    ],
}

# Written by --init. Every row starts unchecked: fill in status and evidence after checking.
OWASP_CHECKS = {
    'A01': 'เรียก API ด้วย id ของผู้อื่น และด้วยบทบาทที่ไม่มีสิทธิ์ ต้องถูกปฏิเสธทุก route',
    'A02': 'security header, CORS, ค่าเริ่มต้น และหน้า error ของ production ไม่เปิดเผยข้อมูลภายใน',
    'A03': 'สแกน dependency และ image, ใช้ lockfile, ตรวจที่มาของแพ็กเกจและขั้นตอน CI',
    'A04': 'ใช้ TLS, เก็บรหัสผ่านด้วย Argon2id หรือเทียบเท่า, ไม่มีความลับในโค้ดหรือประวัติ git',
    'A05': 'ส่งอินพุตอันตราย (SQL, HTML/script, คำสั่ง, path) ทุกช่องทางที่รับข้อมูล',
    'A06': 'ทำ threat model ของขั้นตอนสำคัญ และทดสอบการใช้งานผิดทาง เช่น ข้ามขั้นหรือเกินขีดจำกัด',
    'A07': 'จำกัดการลองเข้าสู่ระบบ, token หมดอายุและเพิกถอนได้, ข้อความไม่บอกว่ามีบัญชีนี้อยู่',
    'A08': 'ตรวจลายเซ็นหรือ checksum ของสิ่งที่ดาวน์โหลด, pin เวอร์ชันของ CI, ตรวจข้อมูลก่อน deserialize',
    'A09': 'เหตุการณ์สำคัญถูกบันทึกและแจ้งเตือน และ log ไม่มีรหัสผ่าน token หรือข้อมูลส่วนบุคคล',
    'A10': 'เมื่อบริการภายนอกล่ม หมดเวลา หรือข้อมูลผิดรูป ระบบปฏิเสธอย่างปลอดภัยและไม่ค้างครึ่งทาง',
}


def esc(value):
    return html.escape(str(value))


# ── readers ─────────────────────────────────────────────────────

def case(group, name, status, ms=0, error=''):
    return {'group': group, 'name': name, 'status': status, 'ms': ms, 'error': error}


def read_junit(path):
    cases = []
    for node in ET.parse(path).getroot().iter('testcase'):
        bad = node.find('failure')
        bad = node.find('error') if bad is None else bad
        status = 'failed' if bad is not None else 'skipped' if node.find('skipped') is not None else 'passed'
        error = '' if bad is None else (bad.text or bad.get('message') or '')
        cases.append(case(node.get('file') or node.get('classname') or path.stem, node.get('name', ''),
                          status, float(node.get('time') or 0) * 1000, error))
    return cases


def read_jest(data):
    cases = []
    for suite in data['testResults']:
        group = '/'.join(suite['name'].replace('\\', '/').split('/')[-3:])
        found = suite.get('assertionResults') or []
        if not found and suite.get('status') == 'failed':
            cases.append(case(group, '(file did not load)', 'failed', error=suite.get('message', '')))
        for a in found:
            status = a['status'] if a['status'] in ('passed', 'failed') else 'skipped'
            cases.append(case(group, ' › '.join([*a.get('ancestorTitles', []), a['title']]), status,
                              a.get('duration') or 0, '\n'.join(a.get('failureMessages') or [])))
    return cases


def read_playwright(data):
    cases = []

    def walk(suite, file, trail):
        for spec in suite.get('specs', []):
            for test in spec['tests']:
                last = test['results'][-1] if test.get('results') else {}
                status = {'expected': 'passed', 'skipped': 'skipped'}.get(test['status'], 'failed')
                name = ' › '.join([*trail, spec['title']])
                if test.get('projectName'):
                    name += f' [{test["projectName"]}]'
                if test['status'] == 'flaky':
                    name += ' (flaky)'
                cases.append(case(file, name, status, last.get('duration', 0),
                                  '\n'.join(e.get('message', '') for e in last.get('errors', []))))
        for sub in suite.get('suites', []):
            walk(sub, file, [*trail, sub['title']])

    for top in data['suites']:
        walk(top, top.get('file') or top.get('title'), [])
    cases += [case('Playwright', 'run error', 'failed', error=e.get('message', '')) for e in data.get('errors', [])]
    return cases


def read_cases(path):
    if path.suffix.lower() == '.xml':
        return read_junit(path)
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if 'testResults' in data:
        return read_jest(data)
    if 'suites' in data:
        return read_playwright(data)
    raise ValueError('not JUnit XML, Jest/Vitest JSON or Playwright JSON')


def judge_metric(row):
    """A metric with no limit is reported, never judged."""
    value, limit = row.get('value'), row.get('limit')
    if value is None:
        return NONE
    if limit is None:
        return OPEN
    op = row.get('op', '<=')
    ok = {'<': value < limit, '<=': value <= limit, '>': value > limit, '>=': value >= limit,
          '=': value == limit}[op]
    return PASS if ok else FAIL


def read_coverage(path):
    if path.suffix.lower() == '.xml':  # Cobertura
        root = ET.parse(path).getroot()
        rates = (('lines', 'line-rate'), ('branches', 'branch-rate'))
        return {k: float(root.get(a)) * 100 for k, a in rates if root.get(a)}
    total = json.loads(path.read_text(encoding='utf-8-sig'))['total']
    return {k: total[k]['pct'] for k in ('lines', 'statements', 'functions', 'branches') if k in total}


def read_owasp(path):
    """All ten categories, always. A verdict without evidence does not count."""
    rows = json.loads(path.read_text(encoding='utf-8-sig'))
    for row in rows:
        if row['id'] not in OWASP:
            raise ValueError(f'unknown OWASP id "{row["id"]}" (use A01 to A10)')
        if row.get('status', NONE) not in (PASS, FAIL, NONE, NA):
            raise ValueError(f'{row["id"]}: status must be pass, fail, none or na')
    checked = []
    for key in OWASP:
        for row in [x for x in rows if x['id'] == key] or [{'id': key}]:
            status, proof = row.get('status', NONE), str(row.get('evidence') or '').strip()
            unproved = status in (PASS, NA) and not proof
            checked.append({'id': key, 'check': row.get('check', ''), 'proof': proof,
                            'status': NONE if unproved else status, 'unproved': unproved})
    return checked


# ── judging ─────────────────────────────────────────────────────

def judge_coverage(suite):
    """[(metric, measured, minimum, status)] · no minimum = shown, not judged"""
    names = [*suite['coverage'], *(k for k in suite['coverage_min'] if k not in suite['coverage'])]
    return [(k, suite['coverage'].get(k), suite['coverage_min'].get(k),
             judge_metric({'value': suite['coverage'].get(k), 'limit': suite['coverage_min'].get(k), 'op': '>='}))
            for k in names]


def worst(statuses):
    """One failure fails the lot; a missing result outranks a pass."""
    for status in (FAIL, NONE, PASS, OPEN):
        if status in statuses:
            return status
    return NONE


def load_suite(spec, base, t):
    suite = {'type': spec['type'], 'name': spec.get('name') or t[spec['type']], 'note': spec.get('note', ''),
             'cases': [], 'metrics': [], 'coverage': {}, 'coverage_min': spec.get('coverage_min', {}),
             'owasp': [], 'files': [], 'problems': []}
    patterns = [*spec.get('results', []), *([spec['metrics']] if spec.get('metrics') else [])]
    for pattern in patterns:
        found = sorted(glob.glob(str(base / pattern), recursive=True))
        if not found:
            suite['problems'].append(f'{t["notfound"]}: {pattern}')
        for name in found:
            path = Path(name)
            try:
                if pattern == spec.get('metrics'):
                    suite['metrics'] += json.loads(path.read_text(encoding='utf-8-sig'))
                else:
                    suite['cases'] += read_cases(path)
                suite['files'].append(path)
            except (ValueError, KeyError, TypeError, ET.ParseError) as error:
                suite['problems'].append(f'{path.name}: {error}')
    if spec.get('coverage'):
        path = base / spec['coverage']
        try:
            suite['coverage'] = read_coverage(path)
            suite['files'].append(path)
        except FileNotFoundError:
            suite['problems'].append(f'{t["notfound"]}: {spec["coverage"]}')
        except (ValueError, KeyError, TypeError, ET.ParseError) as error:
            suite['problems'].append(f'{path.name}: {error}')
    if spec.get('owasp'):
        path = base / spec['owasp']
        try:
            suite['owasp'] = read_owasp(path)
            suite['files'].append(path)
        except FileNotFoundError:
            suite['problems'].append(f'{t["notfound"]}: {spec["owasp"]}')
        except (ValueError, KeyError, TypeError) as error:
            suite['problems'].append(f'{path.name}: {error}')
    statuses = {judge_metric(m) for m in suite['metrics']} | {o['status'] for o in suite['owasp']}
    statuses |= {status for *_, status in judge_coverage(suite)}
    if suite['cases']:
        seen = {c['status'] for c in suite['cases']}
        statuses.add(FAIL if 'failed' in seen else PASS if 'passed' in seen else NONE)
    if suite['problems']:
        statuses.add(NONE)
    suite['status'] = worst(statuses)
    return suite


def result_text(suite, t):
    parts = []
    if suite['cases']:
        good = sum(c['status'] == 'passed' for c in suite['cases'])
        skipped = sum(c['status'] == 'skipped' for c in suite['cases'])
        parts.append(f'{good:,} / {len(suite["cases"]):,}' + (f' · {t["skipped"]} {skipped}' if skipped else ''))
    if suite['metrics']:
        good = sum(judge_metric(m) == PASS for m in suite['metrics'])
        judged = sum(judge_metric(m) in (PASS, FAIL) for m in suite['metrics'])
        parts.append(f'{good} / {judged}' if judged else f'{len(suite["metrics"])} {t["item"]}')
    if suite['owasp']:
        by_id = {}
        for o in suite['owasp']:
            by_id.setdefault(o['id'], set()).add(o['status'])
        good = sum(FAIL not in v and NONE not in v for v in by_id.values())
        parts.append(f'OWASP {good} / {len(OWASP)}')
    if suite['coverage_min']:
        parts.append(f'{t["coverage"]} {t[worst({x for *_, x in judge_coverage(suite)})]}')
    return ' · '.join(parts) or '—'


# ── one run beside another ──────────────────────────────────────

def comparable(suites):
    """{(type, suite, item): result} · of two rows with one name, the worse is kept"""
    found = {}
    for s in suites:
        rows = [(c['group'] + ' › ' + c['name'].replace(' (flaky)', ''),
                 {'passed': PASS, 'failed': FAIL}.get(c['status'], NONE), c['error'], None) for c in s['cases']]
        rows += [(m['name'], judge_metric(m), '', m) for m in s['metrics']]
        for name, status, error, metric in rows:
            key = (s['type'], s['name'], name)
            if key not in found or worst({status, found[key]['status']}) != found[key]['status']:
                found[key] = {'status': status, 'error': error, 'metric': metric}
    return found


def compare_section(number, suites, other, names, t):
    mine, base = comparable(suites), comparable(other)
    shared = [k for k in mine if k in base]
    text = {k: t[k].format(**names) for k in ('compare', 'both', 'onlythis', 'onlybase', 'nobase', 'nothis')}
    body = (f'<section><h2>{number}. {esc(text["compare"])}</h2><p>'
            + esc(t['compared'].format(n=len(shared), x=len(mine) - len(shared), y=len(base) - len(shared), **names))
            + '</p>')
    rows = []
    for key in [*mine, *(k for k in base if k not in mine)]:
        a, b = (side[key]['status'] if key in side else NONE for side in (mine, base))
        if FAIL not in (a, b):
            continue
        look = ('both' if a == b else 'nobase' if b in (NONE, OPEN) else 'nothis' if a in (NONE, OPEN)
                else 'onlythis' if a == FAIL else 'onlybase')
        found = (mine if a == FAIL else base)[key]
        lines = [x.strip() for x in found['error'].splitlines() if x.strip()]
        metric = found['metric']
        reason = lines[0][:220] if lines else (
            f'{metric["value"]:,} {metric.get("unit", "")} (limit {metric.get("op", "<=")} {metric["limit"]:,})'
            if metric else '—')
        rows.append((('both', 'onlythis', 'nobase', 'onlybase', 'nothis').index(look),
                     [f'{esc(key[2])}<br>{esc(key[1])}', badge(a, t), badge(b, t), esc(text[look]), esc(reason)]))
    body += table([t['item'], names['a'], names['b'], t['look'], t['reason']],
                  [r for _, r in sorted(rows, key=lambda r: r[0])]) if rows else f'<p>{esc(t["nofail"])}</p>'

    def with_unit(m, key='value'):
        return esc(f'{m[key]:,} {m.get("unit", "")}'.strip())
    speed = []
    for key in shared:
        a, b = mine[key]['metric'], base[key]['metric']
        if a and b and a.get('value') is not None and b.get('value') is not None:
            speed.append([esc(key[2]), with_unit(b), with_unit(a),
                          f'{a["value"] / b["value"]:.1f} {esc(t["times"])}' if b['value'] else '—',
                          '—' if a.get('limit') is None else f'{esc(a.get("op", "<="))} {with_unit(a, "limit")}'])
    if speed:
        body += f'<h3>{esc(t["speed"])}</h3>' + table(
            [t['item'], names['b'], names['a'], f'{names["a"]} / {names["b"]}', t['limit']], speed)
    return body + '</section>'


# ── page ────────────────────────────────────────────────────────

def donut(slices, caption):
    """Inline SVG, so the file needs no images and no chart library."""
    total = sum(v for _, v, _ in slices)
    if not total:
        return ''
    shown = [s for s in slices if s[1]]
    arcs, angle = '', -math.pi / 2
    for _, value, color in shown:
        if value == total:
            arcs = f'<circle cx="80" cy="80" r="56" fill="none" stroke="{color}" stroke-width="34"/>'
            break
        end = angle + 2 * math.pi * value / total
        x1, y1 = 80 + 56 * math.cos(angle), 80 + 56 * math.sin(angle)
        x2, y2 = 80 + 56 * math.cos(end), 80 + 56 * math.sin(end)
        arcs += (f'<path d="M{x1:.2f} {y1:.2f}A56 56 0 {int(value / total > 0.5)} 1 {x2:.2f} {y2:.2f}" '
                 f'fill="none" stroke="{color}" stroke-width="34"/>')
        angle = end
    legend = ''.join(f'<li><i style="background:{c}"></i>{esc(n)} <b>{v:,}</b> ({v / total:.0%})</li>'
                     for n, v, c in shown)
    return (f'<figure><div class="chart"><svg viewBox="0 0 160 160" width="190" height="190" role="img" '
            f'aria-label="{esc(caption)}">{arcs}</svg><ul>{legend}</ul></div>'
            f'<figcaption>{esc(caption)}</figcaption></figure>')


def table(head, rows):
    def line(tag, cells):
        return '<tr>' + ''.join(f'<{tag}>{c}</{tag}>' for c in cells) + '</tr>'
    return ('<div class="scroll"><table>' + line('th', [esc(h) for h in head])
            + ''.join(line('td', r) for r in rows) + '</table></div>')


def badge(status, t):
    return f'<span class="{status}">{esc(t[status])}</span>'


def seconds(ms):
    return f'{ms / 1000:,.2f} s' if ms >= 1000 else f'{ms:,.0f} ms'


def suite_section(number, suite, t):
    body = f'<section><h2>{number}. {esc(suite["name"])} {badge(suite["status"], t)}</h2>'
    if suite['note']:
        body += f'<p>{esc(suite["note"])}</p>'
    body += ''.join(f'<p class="fail">{esc(p)}</p>' for p in suite['problems'])
    cases = suite['cases']
    if cases:
        count = {s: sum(c['status'] == s for c in cases) for s in ('passed', 'failed', 'skipped')}
        body += donut([(t['passed'], count['passed'], BLUE), (t['failed'], count['failed'], RED),
                       (t['skipped'], count['skipped'], GREY)], f'{suite["name"]} · {len(cases):,} {t["cases"]}')
        groups = {}
        for c in cases:
            groups.setdefault(c['group'], []).append(c)
        body += table([t['group'], t['cases'], t['passed'], t['failed'], t['skipped'], t['time']], [
            [esc(g), len(rows), *(sum(c['status'] == s for c in rows) for s in ('passed', 'failed', 'skipped')),
             seconds(sum(c['ms'] for c in rows))] for g, rows in sorted(groups.items())])
        failed = [c for c in cases if c['status'] == 'failed']
        if failed:
            body += f'<h3>{esc(t["failures"])}</h3>' + ''.join(
                f'<p><b>{esc(c["name"])}</b><br>{esc(c["group"])}</p><pre>{esc(c["error"][-4000:])}</pre>'
                for c in failed)
        words = {'passed': t['passed'], 'failed': '✕ ' + t['failed'], 'skipped': t['skipped']}
        body += (f'<details><summary>{esc(t["allcases"])}</summary>'
                 + table([t['group'], t['item'], t['result'], t['time']],
                         [[esc(c['group']), esc(c['name']), esc(words[c['status']]), seconds(c['ms'])]
                          for c in cases]) + '</details>')
    if suite['metrics']:
        def with_unit(m, key):
            return '—' if m.get(key) is None else esc(f'{m[key]:,} {m.get("unit", "")}'.strip())
        named = any(m.get('standard') for m in suite['metrics'])
        body += table([t['item'], *([t['standard']] if named else []), t['n'], t['value'], t['limit'],
                       t['status']], [
            [esc(m['name']), *([esc(m.get('standard', '—'))] if named else []), esc(m.get('n', '—')), with_unit(m, 'value'),
             '—' if m.get('limit') is None else f'{esc(m.get("op", "<="))} {with_unit(m, "limit")}',
             badge(judge_metric(m), t)] for m in suite['metrics']])
    if suite['coverage'] or suite['coverage_min']:
        body += f'<h3>{esc(t["coverage"])}</h3>' + table([t['item'], t['value'], t['limit'], t['status']], [
            [esc(k), '—' if v is None else f'{v:.1f}%', '—' if low is None else f'&gt;= {low}%', badge(status, t)]
            for k, v, low, status in judge_coverage(suite)])
    if suite['owasp']:
        def proof(o):
            return o['proof'] or (t['noproof'] if o['unproved'] else t['notchecked'] if o['status'] == NONE else '—')
        body += '<h3>OWASP Top 10:2025</h3>' + table(
            [t['category'], t['check'], t['proof'], t['status']],
            [[f'{o["id"]} {esc(OWASP[o["id"]])}', esc(o['check'] or '—'), esc(proof(o)), badge(o['status'], t)]
             for o in suite['owasp']])
    return body + '</section>'


def git(base, *args):
    try:
        done = subprocess.run(['git', *args], cwd=base, capture_output=True, text=True, encoding='utf-8')
    except OSError:
        return ''
    return done.stdout.strip() if not done.returncode else ''


def build(config, base, out):
    t = TEXT[config.get('lang', 'th')]
    for spec in config['suites']:
        if spec['type'] not in TYPES:
            sys.exit(f'unknown suite type "{spec["type"]}" (use one of: {", ".join(TYPES)})')
    suites = [load_suite(spec, base, t) for spec in config['suites']]
    other = names = None
    if config.get('compare'):
        path = (base / config['compare']).resolve()
        if not path.exists():
            sys.exit(f'compare: {path} not found')
        against = json.loads(path.read_text(encoding='utf-8-sig'))
        other = [load_suite(spec, path.parent, t) for spec in against['suites']]
        names = {'a': config.get('label') or t['this'], 'b': against.get('label') or t['base']}
    declared = {s['type'] for s in suites}
    for kind in config.get('required', ['unit', 'integration', 'e2e']):
        if kind not in declared:
            suites.append({'type': kind, 'name': t[kind], 'note': '', 'cases': [], 'metrics': [],
                           'coverage': {}, 'coverage_min': {}, 'owasp': [], 'files': [],
                           'problems': [t['nosuite']], 'status': NONE})
    suites.sort(key=lambda s: TYPES.index(s['type']))

    statuses = [s['status'] for s in suites]
    overall = FAIL if FAIL in statuses else NONE if NONE in statuses else PASS
    head = git(base, 'rev-parse', '--short', 'HEAD')
    version = config.get('version') or (
        f'commit {head}' + (t['dirty'] if git(base, 'status', '--porcelain') else '') if head else t['unknown'])

    def value(v):
        if isinstance(v, list):
            return '<ul>' + ''.join(f'<li>{esc(x)}</li>' for x in v) + '</ul>' if v else esc(t['unknown'])
        return esc(v or t['unknown'])

    facts = [(t['date'], f'{datetime.now():%Y-%m-%d %H:%M}')] + [
        (t[k], version if k == 'version' else config.get(k))
        for k in ('owner', 'reviewer', 'purpose', 'criteria', 'version', 'environment', 'method', 'limits')]
    title = config.get('title') or t['title']
    overall_text = t['inconclusive'] if overall == NONE else t[overall]
    summary = (f'<section><h2>1. {esc(t["summary"])}</h2>'
               f'<p><b>{esc(t["overall"])}: <span class="{overall}">{esc(overall_text)}</span></b></p>'
               + donut([(t[PASS], statuses.count(PASS), BLUE), (t[FAIL], statuses.count(FAIL), RED),
                        (t[NONE], statuses.count(NONE), GREY), (t[OPEN], statuses.count(OPEN), '#c99700')],
                       t['chart'])
               + table([t['kinds'], t['suite'], t['result'], t['status']],
                       [[esc(t[s['type']]), esc(s['name']), esc(result_text(s, t)), badge(s['status'], t)]
                        for s in suites]) + '</section>')
    first = 2
    body = ''
    if other is not None:
        body, first = compare_section(2, suites, other, names, t), 3
    body += ''.join(suite_section(n, s, t) for n, s in enumerate(suites, first))
    evidence = [[esc(f.relative_to(base) if f.is_relative_to(base) else f),
                 f'{datetime.fromtimestamp(f.stat().st_mtime):%Y-%m-%d %H:%M}'] for s in [*suites, *(other or [])] for f in s['files']]
    body += (f'<section><h2>{len(suites) + first}. {esc(t["evidence"])}</h2>'
             + table([t['file'], t['written']], evidence) + '</section>')

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f'''<!DOCTYPE html>
<html lang="{esc(config.get("lang", "th"))}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>{esc(title)}</title><style>
body{{font:16px/1.65 "Leelawadee UI","Noto Sans Thai",system-ui,sans-serif;color:#191919;background:#fff;
max-width:960px;margin:0 auto;padding:48px 24px}}
header{{border-bottom:2px solid #191919;padding-bottom:16px}}header p{{margin:4px 0 0;color:#666}}
h1{{font-size:30px;line-height:1.35;margin:0}}h2{{font-size:21px;margin:48px 0 8px}}h3{{font-size:16px;margin:24px 0 4px}}
table{{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}}
th,td{{text-align:left;padding:7px 10px;border-bottom:1px solid #e7e7e7;vertical-align:top;overflow-wrap:anywhere}}
.facts{{margin-top:20px;font-size:15px}}.facts th{{width:190px}}ul{{margin:0;padding-left:20px}}
.scroll{{overflow-x:auto;margin-bottom:12px}}.scroll tr:first-child th{{border-bottom:1px solid #191919}}
figure{{margin:16px 0}}figcaption{{font-size:14px;color:#666}}
.chart{{display:flex;gap:32px;align-items:center;flex-wrap:wrap}}.chart ul{{list-style:none;padding:0}}
.chart i{{display:inline-block;width:12px;height:12px;margin-right:8px}}
details{{border-bottom:1px solid #e7e7e7}}summary{{cursor:pointer;padding:8px 0;font-size:14px}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12.5px;background:#f6f6f6;padding:12px;
max-height:420px;overflow:auto}}
.fail{{color:#b32425;font-weight:600}}.none,.nocriterion,.na{{color:#666}}h2 span{{font-size:14px;margin-left:8px}}td span{{white-space:nowrap}}
@media(max-width:600px){{body{{padding:24px 16px}}.facts th{{width:110px}}}}
@media print{{@page{{size:A4;margin:16mm}}body{{padding:0;max-width:none}}
details::details-content{{content-visibility:visible;height:auto}}pre{{max-height:none}}
h2{{break-after:avoid}}figure,tr{{break-inside:avoid}}}}
</style></head><body>
<header><h1>{esc(title)}</h1><p>{esc(config.get("system", ""))}</p></header>
<table class="facts">{"".join(f"<tr><th>{esc(k)}</th><td>{value(v)}</td></tr>" for k, v in facts)}</table>
{summary}{body}</body></html>
''', encoding='utf-8')
    for s in suites:
        print(f'{t[s["status"]]:16} {s["name"]}: {result_text(s, t)}')
        for problem in s['problems']:
            print(f'    {problem}')
    print(f'{t["overall"]}: {overall_text}\n{out}')
    return {PASS: 0, FAIL: 1, NONE: 2}[overall]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('config', nargs='?', default='test-report.json', type=Path)
    ap.add_argument('--out', type=Path, help='default: reports/test-report.html beside the config')
    ap.add_argument('--init', action='store_true', help='write an example config and stop')
    args = ap.parse_args()
    if args.init:
        checks = [{'id': k, 'check': v, 'status': NONE, 'evidence': ''} for k, v in OWASP_CHECKS.items()]
        files = {args.config: EXAMPLE, args.config.parent / 'test-owasp.json': checks}
        for path in files:
            if path.exists():
                sys.exit(f'{path} already exists; not overwriting')
        for path, content in files.items():
            path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            print(f'wrote {path}')
        return 0
    if not args.config.exists():
        sys.exit(f'{args.config} not found; run with --init to create it')
    base = args.config.resolve().parent
    config = json.loads(args.config.read_text(encoding='utf-8-sig'))
    return build(config, base, (args.out or base / 'reports' / 'test-report.html').resolve())


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
