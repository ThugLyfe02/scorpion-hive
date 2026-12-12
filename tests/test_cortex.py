import unittest
from hive.community.cortex import evaluate
from hive.community.qualification import canonical_digest

class CortexTests(unittest.TestCase):
    def test_improvement_and_regression(self):
        frozen={str(i):{"outcome":i%2,"group":str(i//10)} for i in range(30)}
        baseline={k:.5 for k in frozen}
        candidate={k:.9 if v["outcome"] else .1 for k,v in frozen.items()}
        digest=canonical_digest(frozen)
        result=evaluate(frozen,baseline,candidate,digest)
        self.assertTrue(result["eligible_for_review"])
        self.assertFalse(result["promotion"])
        candidate["0"]=.99
        self.assertFalse(evaluate(frozen,baseline,candidate,digest)["eligible_for_review"])
        candidate["0"]=float("nan")
        with self.assertRaises(ValueError):evaluate(frozen,baseline,candidate,digest)
        with self.assertRaises(ValueError):evaluate(frozen,baseline,baseline,"wrong")
