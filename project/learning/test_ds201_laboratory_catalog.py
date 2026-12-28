"""Pure unittest coverage for development-only DS201 lab specifications."""
import unittest
from statistics import mean, median
from .ds201_laboratory_catalog import catalogue, pilot_specifications, validate_catalogue

class DS201LaboratoryCatalogueTests(unittest.TestCase):
    def test_catalogue_matches_teaching_versions_and_is_not_active(self):
        self.assertEqual(validate_catalogue(),dict(total=61,pilot_specified=6,planned=55,activated=0))
        rows=catalogue()["labs"]
        self.assertEqual(len({row["id"] for row in rows}),61)
        self.assertEqual(rows[0]["legacy_label"],"LAB 00.01")
        self.assertEqual(rows[-1]["id"],"DS201-LAB-07.07")

    def test_synthetic_pilot_data(self):
        labs={p["id"]:p["fixture"] for p in pilot_specifications()["labs"]}
        pop=labs["DS201-LAB-00.02"]
        scores=pop["population"]
        self.assertEqual(len(scores),12)
        self.assertAlmostEqual(mean(scores),66.6666666667)
        for key in ("balanced_sample_indices","high_sample_indices"):
            inds=pop[key]
            self.assertEqual(len(set(inds)),4)
            self.assertTrue(all(1<=i<=len(scores) for i in inds))
        self.assertAlmostEqual(mean(scores[i-1] for i in pop["balanced_sample_indices"]),66.25)
        self.assertAlmostEqual(mean(scores[i-1] for i in pop["high_sample_indices"]),85.0)
        groups=labs["DS201-LAB-00.04"]["groups"]
        self.assertTrue(all(len(g)==6 and all(0<=x<=100 for x in g) for g in groups.values()))
        self.assertEqual(mean(groups["Mentored"])-mean(groups["Standard"]),8)
        rec=labs["DS201-LAB-00.06"]["records"]
        self.assertEqual(len({r[0] for r in rec}),12)
        self.assertEqual(sum(r[-1] for r in rec),9)
        self.assertTrue(all(0<=r[3]<=100 and r[-1] in (0,1) for r in rec))
        self.assertEqual({r[1]:sum(x[1]==r[1] for x in rec) for r in rec},{"DS":4,"DE":4,"DevOps":4})
