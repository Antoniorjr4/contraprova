"""Check the SMT translation against exhaustive enumeration on small instruments."""
import itertools
import tempfile
import unittest
from pathlib import Path
import importlib.util
import contraprova as app
from probe import audit, distinguish
from reference import step


@unittest.skipUnless(importlib.util.find_spec("z3"), "instale requirements-probe.txt para o ensaio SMT")
class Symbolic(unittest.TestCase):
    def test_audit_finds_omitted_lane_before_publication(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = {"manuals":["copied A","copied A"], "allow_wrap":False,
                    "samples":[[0,12],[4,16],[7,19],[12,27]], "anchors":{"1":4,"2":3}}
            same = {"UnknownDrop":{"lane":0,"gain":1}}
            job = app.prepare(root,data,scripts=[same,same])
            result = audit(root,job,0,root/"audit")
            self.assertEqual(result["relation"],"underdetermined")
            self.assertEqual(result["series"],[4,3,8])
            self.assertEqual(result["interval"],3)
            self.assertEqual(app.version(root/"catalog.sqlite")[0],0)

    def test_audit_covers_moduli_and_gains(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = {"manuals":["finite A","finite A"], "allow_wrap":True,
                    "samples":[[6,0],[7,0],[2,0],[1,0]], "anchors":{"1":7,"2":35}}
            rule = {"Rollover":{"lane":0,"gain":7,"modulus":10}}
            job = app.prepare(root,data,scripts=[rule,rule])
            result = audit(root,job,0,root/"audit")
            self.assertEqual(result["relation"],"identified_on_batch")
            self.assertEqual(result["expected"],[7,35,63])
            self.assertEqual([q["result"] for q in result["queries"]],["unsat"]*8)

    def test_calculated_minimum_matches_exhaustive_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            data=app.load(app.ROOT/"examples/restart.json")
            data["allow_wrap"]=True
            modes=[{"Restart":{"gain":1,"lane":0}},{"UnknownDrop":{"gain":1,"lane":0}},
                   {"Interval":{"gain":2,"lane":1}},{"Rollover":{"gain":1,"lane":0,"modulus":3}}]
            for n,(a,b) in enumerate(itertools.combinations_with_replacement(modes,2)):
                job=app.prepare(root,data,scripts=[a,b])
                for monotone in (False,True):
                    result=distinguish(root,job,None,3,monotone,root/f"{n}-{monotone}")
                    differences=[max(c) for c in itertools.product(range(4),repeat=4)
                                 if (not monotone or (c[0]<=c[1] and c[2]<=c[3])) and step(a,*c)!=step(b,*c)]
                    if differences:self.assertEqual(result["minimum_peak"],min(differences))
                    else:self.assertEqual(result["relation"],"equivalent_on_domain")


if __name__=="__main__":unittest.main()
