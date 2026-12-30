"""python -m unittest core/test-strategy/scripts/test_build_report.py"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_report as br  # noqa: E402

JUNIT = '<testsuite><testcase classname="cart" name="adds" time="0.01"/>{}</testsuite>'


class ReportTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)

    def put(self, name, content):
        text = content if isinstance(content, str) else json.dumps(content)
        (self.base / name).write_text(text, encoding='utf-8')
        return name

    def run_report(self, *suites, required=()):
        out = self.base / 'out.html'
        with contextlib.redirect_stdout(io.StringIO()):
            code = br.build({'lang': 'en', 'required': list(required), 'suites': list(suites)}, self.base, out)
        return code, out.read_text(encoding='utf-8')

    def unit(self, extra='', **more):
        return {'type': 'unit', 'results': [self.put('unit.xml', JUNIT.format(extra))], **more}

    def owasp(self, rows):
        return {'type': 'security', 'owasp': self.put('owasp.json', rows)}

    def test_passing_failing_and_missing_results(self):
        self.assertEqual(self.run_report(self.unit())[0], 0)
        code, page = self.run_report(self.unit('<testcase name="&lt;b&gt;"><failure>boom</failure></testcase>'))
        self.assertEqual(code, 1)
        self.assertIn('&lt;b&gt;', page)
        self.assertNotIn('<b>&lt;b&gt;</b><script', page)
        self.assertEqual(self.run_report({'type': 'e2e', 'results': ['none.xml']})[0], 2)
        self.assertEqual(self.run_report(self.unit(), required=['unit', 'integration'])[0], 2)

    def test_everything_skipped_is_not_a_pass(self):
        self.put('s.xml', '<testsuite><testcase name="a"><skipped/></testcase></testsuite>')
        self.assertEqual(self.run_report({'type': 'unit', 'results': ['s.xml']})[0], 2)

    def test_playwright_flaky_fails(self):
        run = {'suites': [{'file': 'a.spec.ts', 'specs': [
            {'title': 't', 'tests': [{'status': 'flaky', 'projectName': 'chromium', 'results': [{'duration': 5}]}]}]}]}
        self.assertEqual(self.run_report({'type': 'e2e', 'results': [self.put('e2e.json', run)]})[0], 1)

    def test_coverage_is_judged_at_the_boundary(self):
        cover = self.put('c.json', {'total': {'lines': {'pct': 80}, 'branches': {'pct': 69.9}}})
        self.assertEqual(self.run_report(self.unit(coverage=cover, coverage_min={'lines': 80}))[0], 0)
        self.assertEqual(self.run_report(self.unit(coverage=cover, coverage_min={'branches': 70}))[0], 1)
        self.assertEqual(self.run_report(self.unit(coverage=cover))[0], 0)

    def test_missing_coverage_is_inconclusive(self):
        self.assertEqual(self.run_report(self.unit(coverage='gone.json'))[0], 2)
        self.assertEqual(self.run_report(self.unit(coverage_min={'lines': 80}))[0], 2)

    def test_cobertura(self):
        cover = self.put('c.xml', '<coverage line-rate="0.85" branch-rate="0.5"/>')
        code, page = self.run_report(self.unit(coverage=cover, coverage_min={'lines': 80, 'branches': 70}))
        self.assertEqual(code, 1)
        self.assertIn('85.0%', page)

    def test_owasp_lists_all_ten_and_needs_evidence(self):
        code, page = self.run_report(self.owasp([{'id': 'A01', 'status': 'pass', 'evidence': 'authz.test 6/6'}]))
        self.assertEqual(code, 2)
        for key, name in br.OWASP.items():
            self.assertIn(f'{key} {name}', page)
        full = [{'id': k, 'status': 'pass', 'evidence': 'x'} for k in br.OWASP]
        self.assertEqual(self.run_report(self.owasp(full))[0], 0)
        self.assertEqual(self.run_report(self.owasp([{**full[0], 'evidence': ' '}, *full[1:]]))[0], 2)
        self.assertEqual(self.run_report(self.owasp([{**full[0], 'status': 'na'}, *full[1:]]))[0], 0)
        self.assertEqual(self.run_report(self.owasp([{**full[0], 'status': 'fail'}, *full[1:]]))[0], 1)

    def test_owasp_rejects_unknown_rows(self):
        for row in ({'id': 'A11'}, {'id': 'A01', 'status': 'ok'}):
            self.assertEqual(self.run_report(self.owasp([row]))[0], 2)

    def compare(self, here, there, label='Local'):
        """The page of `here` (online) set beside `there` (the local run)."""
        self.put('local.json', {'label': label, 'suites': there})
        out = self.base / 'out.html'
        config = {'lang': 'en', 'required': [], 'label': 'Online', 'compare': 'local.json', 'suites': here}
        with contextlib.redirect_stdout(io.StringIO()):
            code = br.build(config, self.base, out)
        page = out.read_text(encoding='utf-8')
        return code, page.split('2. Online against')[1].split('</section>')[0]

    def cases(self, name, **results):
        rows = ''.join(f'<testcase classname="a" name="{k}">{"" if ok else "<failure>P1001 boom</failure>"}</testcase>'
                       for k, ok in results.items())
        return [{'type': 'e2e', 'results': [self.put(name, f'<testsuite>{rows}</testsuite>')]}]

    def test_compare_says_where_to_look(self):
        code, part = self.compare(self.cases('on.xml', signin=False, save=False, fine=True, extra=False, ok=True),
                                  self.cases('off.xml', signin=True, save=False, fine=False, ok=True))
        self.assertEqual(code, 1)
        look = {row.split('<')[0].split('› ')[1]: row for row in part.split('<tr><td>')[1:]}
        self.assertIn('Fails only in Online', look['signin'])
        self.assertIn('P1001 boom', look['signin'])
        self.assertIn('Fails in both', look['save'])
        self.assertIn('Fails only in Local', look['fine'])
        self.assertIn('no Local result', look['extra'])
        self.assertNotIn('ok', look)
        self.assertIn('4 items compared', part)

    def test_compare_never_changes_the_verdict(self):
        self.assertEqual(self.compare(self.cases('on.xml', a=True), self.cases('off.xml', a=False))[0], 0)
        code, part = self.compare(self.cases('on.xml', a=True), [{'type': 'e2e', 'results': ['gone.xml']}])
        self.assertEqual(code, 0)
        self.assertIn('0 items compared', part)
        with self.assertRaises(SystemExit):
            br.build({'lang': 'en', 'compare': 'gone.json', 'suites': []}, self.base, self.base / 'x.html')

    def test_compare_measurements(self):
        def speed(name, value):
            return [{'type': 'performance', 'metrics': self.put(name, [
                {'name': 'list p95', 'value': value, 'limit': 500, 'unit': 'ms'}])}]
        code, part = self.compare(speed('on.json', 900), speed('off.json', 300))
        self.assertEqual(code, 1)
        self.assertIn('3.0 times', part)
        self.assertIn('Fails only in Online', part)
        self.assertIn('—', self.compare(speed('on.json', 100), speed('off.json', 0))[1])

    def test_metrics(self):
        def run(row):
            return self.run_report({'type': 'load', 'metrics': self.put('m.json', [row])})[0]
        self.assertEqual(run({'name': 'p95', 'value': 500, 'limit': 500, 'op': '<'}), 1)
        self.assertEqual(run({'name': 'p95', 'value': 499, 'limit': 500, 'op': '<', 'standard': 'NFR-01'}), 0)
        self.assertEqual(run({'name': 'p95', 'value': 900}), 0)


if __name__ == '__main__':
    unittest.main()
