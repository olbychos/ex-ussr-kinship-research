"""Synthetic Nyshporka responses. Fields follow nysh 0.66.1 search.run (decode)."""

import contextlib
import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts import nyshporka, register_search

HIT = {"name": "run-1", "page": "0007", "line_no": 3, "score": 91, "stem": "test", "matched": "Тестовъ",
       "line": "Иванъ Тестовъ", "shifra": "ТЕСТ 1-2-3", "context": {"before": ["а"], "after": ["б"]}}
ENVELOPE = {"ok": True, "v": 1, "warnings": [], "data": {
    "hits": [HIT], "total": 1, "coverage": {"runs": 1, "pages": 40, "unindexed": 0, "thresh": 80,
                                            "scope": "case", "shifra": "ТЕСТ 1-2-3", "stems": ["test"]}}}


class NyshporkaTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def call(self, envelope, *extra):
        path = self.root / "hits.json"
        path.write_text(json.dumps(envelope, ensure_ascii=False), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = nyshporka.main(["--hits", str(path), "--query", "Тестов", *extra])
        return code, (json.loads(out.getvalue()) if out.getvalue() else None), err.getvalue()

    def test_candidate_keeps_reference_and_page(self):
        code, result, _ = self.call(ENVELOPE)
        self.assertEqual(code, 0)
        self.assertEqual(result["coverage"]["flags"], [])
        self.assertFalse(result["coverage"]["complete"])
        self.assertEqual(result["candidates"][0]["archival_reference"], "ТЕСТ 1-2-3, 0007")

    def test_refusal_is_not_zero(self):
        code, result, error = self.call({"ok": False, "v": 1, "error": "x", "warnings": []})
        self.assertEqual((code, result), (1, None))
        self.assertIn("not an empty result", error)

    def test_limits_are_flagged(self):
        envelope = copy.deepcopy(ENVELOPE)
        envelope["data"].update(hits=[], total=0)
        envelope["data"]["coverage"].update(runs=0, pages=0, unindexed=5)
        envelope["warnings"] = [{"code": "case_not_read", "text": "x"}]
        envelope["stale"] = {"is": True}
        flags = self.call(envelope)[1]["coverage"]["flags"]
        self.assertEqual(set(flags), {"case_not_read", "stale", "partial_index", "nothing-searched"})
        envelope = copy.deepcopy(ENVELOPE)
        envelope["data"]["total"] = 300
        self.assertIn("possibly-truncated", self.call(envelope)[1]["coverage"]["flags"])

    def test_other_areas_and_missing_reference_stop(self):
        envelope = copy.deepcopy(ENVELOPE)
        envelope["data"]["coverage"] = {"areas": {}, "scope": "all"}
        self.assertEqual(self.call(envelope)[0], 1)
        envelope = copy.deepcopy(ENVELOPE)
        del envelope["data"]["hits"][0]["shifra"]
        self.assertEqual(self.call(envelope)[0], 1)
        self.assertEqual(self.call(envelope, "--reference", "ТЕСТ 9")[1]["candidates"][0]["archival_reference"],
                         "ТЕСТ 9, 0007")

    def register(self, envelope):
        result = self.call(envelope, "--manual")[1]
        path = self.root / "manual.json"
        path.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        return register_search.register(self.root / "case", path, "test goal")

    def test_register_leads_and_log_empty_search_as_partial(self):
        subprocess.run([sys.executable, str(Path(nyshporka.__file__).with_name("init_case.py")), "--case-dir",
                        str(self.root / "case"), "--research-question", "q", "--subject-label", "s"],
                       check=True, capture_output=True)
        first = self.register(ENVELOPE)
        self.assertEqual((first["added_artifacts"], first["result_status"], first["persons_created"]),
                         (1, "partial", 0))
        self.assertEqual(self.register(ENVELOPE)["added_artifacts"], 0)
        empty = copy.deepcopy(ENVELOPE)
        empty["data"].update(hits=[], total=0)
        self.assertEqual(self.register(empty)["result_status"], "partial")


if __name__ == "__main__":
    unittest.main()
