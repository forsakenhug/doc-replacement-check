import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from doc_replacement_check import check_plan

CLI = Path(__file__).resolve().parent / "doc_replacement_check.py"
OLD = "# Project\n" + "\n".join(f"Work note {i}" for i in range(60))


def entry(proposed, *, old=OLD, auto=True):
    return {"auto_fixable": auto, "current_content": old, "proposed_content": proposed}


class Contract(unittest.TestCase):
    def test_placeholder_overwrite(self):
        self.assertEqual(check_plan([entry("<!-- Add missing documentation -->")]),
                         [{"index": 0, "reason": "replacement discards visible document content"}])

    def test_multiple_comments_and_whitespace(self):
        self.assertTrue(check_plan([entry(" \n<!-- first -->\r\n<!-- second\nline -->\t")]))

    def test_empty_new_document(self):
        self.assertEqual(check_plan([entry(" ", old="")]),
                         [{"index": 0, "reason": "replacement supplies no visible document content"}])

    def test_manual_review(self):
        self.assertEqual(check_plan([{"auto_fixable": False}]), [])

    def test_real_content_even_if_short(self):
        self.assertEqual(check_plan([entry("# Quick start")]), [])
        self.assertEqual(check_plan([entry("<!-- review -->\nUse npm test.")]), [])

    def test_code_example(self):
        self.assertEqual(check_plan([entry("```html\n<!-- example -->\n```")]), [])

    def test_indices_are_original(self):
        self.assertEqual([b["index"] for b in check_plan([
            entry("ok"), entry("<!-- later -->"), entry("", auto=False), entry("")
        ])], [1, 3])

    def test_bad_schema(self):
        for invalid in ({}, [None], [{}], [{"auto_fixable": "true"}],
                        [{"auto_fixable": True, "current_content": OLD}],
                        [entry(None)]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                check_plan(invalid)


class CLIContract(unittest.TestCase):
    def run_cli(self, plan):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            original = parent / "CLAUDE.md"
            original.write_text(OLD, encoding="utf-8")
            source_before = original.read_bytes()
            plan_path = parent / "plan.json"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            before = plan_path.read_bytes()
            result = subprocess.run([sys.executable, str(CLI), str(plan_path)],
                                    capture_output=True, text=True)
            self.assertEqual(original.read_bytes(), source_before)
            self.assertEqual(plan_path.read_bytes(), before)
            return result

    def test_read_only_cli_blocks(self):
        report = self.run_cli([dict(entry("<!-- placeholder -->"), file_path="CLAUDE.md")])
        self.assertEqual(report.returncode, 1)
        self.assertEqual(json.loads(report.stdout)["blocked"][0]["index"], 0)
        self.assertNotIn(OLD, report.stdout)

    def test_read_only_cli_accepts_real_content(self):
        report = self.run_cli([entry("# Getting started\nRun the tests.")])
        self.assertEqual(report.returncode, 0)
        self.assertEqual(json.loads(report.stdout), {"blocked":[]})

    def test_cli_bad_schema_fails_closed(self):
        report = self.run_cli([{"auto_fixable": True}])
        self.assertEqual(report.returncode, 2)

    def test_cli_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text("[", encoding="utf-8")
            result = subprocess.run([sys.executable, str(CLI), str(path)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
