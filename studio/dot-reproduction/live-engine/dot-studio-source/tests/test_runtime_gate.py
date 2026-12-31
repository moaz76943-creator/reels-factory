import unittest
from qa.runtime_gate import evaluate

class RuntimeGateTest(unittest.TestCase):
    def test_actual_undefined_reference(self):
        self.assertFalse(evaluate({"ok":False,"errors":1,"issues":[{"severity":"error","code":"script-error","message":"ReferenceError: c is not defined"}]})["pass"])
    def test_ordinary_warning_allowed(self):
        self.assertTrue(evaluate({"ok":True,"errors":0,"issues":[{"severity":"warning","code":"pace"}]})["pass"])
    def test_console_error_not_allowed(self):
        self.assertFalse(evaluate({"ok":True,"errors":0,"issues":[{"severity":"warning","code":"console-error"}]})["pass"])
    def test_missing_fail_closed(self):
        self.assertFalse(evaluate({})["pass"])
