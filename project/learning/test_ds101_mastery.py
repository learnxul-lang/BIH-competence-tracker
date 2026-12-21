import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace
from django.test import SimpleTestCase
from .ds101_competency import catalogue
from .ds101_mastery import evidence_for, fresh_cases, mastery_questions, mark_number

class DS101MasteryContracts(SimpleTestCase):
    def test_generated_assessor_cases_against_trusted_references(self):
        user=SimpleNamespace(pk=842)
        for module in range(1,7):
            revision,bank=catalogue(module)
            # Only the CI reference environment has NumPy. No production dependency.
            if module==4:
                try:
                    import numpy
                except ImportError:
                    continue
            path=Path(__file__).with_name("ds101_reference.py" if module==1 else f"ds101_module{module:02}_reference.json")
            refs=json.loads(path.read_text()) if module!=1 else None
            for lab in bank["labs"]:
                with self.subTest(module=module,lab=lab["id"]):
                    cases=fresh_cases(user,revision,module,lab,lab["id"])
                    self.assertGreater(len(cases),len(lab["assessor_tests"]))
                    self.assertTrue(evidence_for(module,lab["id"]))
                    self.assertEqual(cases,fresh_cases(user,revision,module,lab,lab["id"]))
                    for case in cases[len(lab["assessor_tests"]):]:
                        if lab.get("language")=="sql":
                            with sqlite3.connect(":memory:") as db:
                                db.executescript(case["setup"])
                                self.assertEqual([list(row) for row in db.execute(refs[lab["id"]])],case["expected"])
                        elif module==1:
                            from . import ds101_reference
                            self.assertEqual(getattr(ds101_reference,case["function"])(*case["args"]),case["expected"])
                        else:
                            ns={}
                            exec(compile(refs[lab["id"]],"<trusted CI reference>","exec"),ns)
                            self.assertEqual(ns[case["function"]](*case["args"]),case["expected"])
    def test_parameterised_practice(self):
        user=SimpleNamespace(pk=17)
        for module in range(1,7):
            revision,_=catalogue(module)
            qs=mastery_questions(user,revision,module,0)
            self.assertEqual(len(qs),3)
            self.assertNotEqual(qs,mastery_questions(user,revision,module,1))
            for q in qs:
                self.assertTrue(mark_number(str(q["expected"]),q["expected"]))
                self.assertFalse(mark_number("NaN",q["expected"]))
                self.assertFalse(mark_number("inf",q["expected"]))
