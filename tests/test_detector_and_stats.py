"""Tests for the template detector (scripts/ppp_templates.py) and the exact tests used in the findings.

Synthetic loans only; no real records. Run from the repo root: .venv/bin/python -m unittest discover tests
"""
import math, random, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ppp_templates as pt
from template_court_check import fisher_upper
from template_food_checks import fisher_lower, wilson


def loan(i, income, draw="PPP", naics="722330", date="03/15/2021"):
    mult = 3.5 if draw == "PPS" and naics.startswith("72") else 2.5
    return {"LoanNumber": str(i), "CurrentApprovalAmount": f"{income / 12 * mult:.2f}", "ProcessingMethod": draw,
            "NAICSCode": naics, "DateApproved": date, "BorrowerName": f"BORROWER {i}", "OriginatingLender": "LENDER A",
            "ProjectState": "SC", "ProjectCountyName": "CHARLESTON", "BusinessType": "Sole Proprietorship",
            "LoanStatus": "Paid in Full"}


def brute_upper(a, n1, b, n2):
    """P(X >= a) by enumerating hypergeometric outcomes directly."""
    k = a + b
    pmf = lambda i: math.comb(n1, i) * math.comb(n2, k - i) / math.comb(n1 + n2, k)
    return sum(pmf(i) for i in range(max(0, k - n2), min(k, n1) + 1) if i >= a)


class ImpliedIncome(unittest.TestCase):
    def test_first_draw_formula(self):
        self.assertAlmostEqual(pt.implied_income(loan(1, 96700)), 96700, delta=0.1)

    def test_second_draw_food_uses_3_5(self):
        r = loan(1, 50000, draw="PPS", naics="722330")
        self.assertAlmostEqual(float(r["CurrentApprovalAmount"]), 50000 / 12 * 3.5, delta=0.01)
        self.assertAlmostEqual(pt.implied_income(r), 50000, delta=0.1)

    def test_second_draw_non_food_uses_2_5(self):
        self.assertAlmostEqual(pt.implied_income(loan(1, 50000, draw="PPS", naics="561730")), 50000, delta=0.1)


class HumanRound(unittest.TestCase):
    def test_round_figures(self):
        for inc in (60000, 52000, 31200, 45760):  # annual; $25/h x 2080; $600/wk; $22/h x 2080
            self.assertTrue(pt.human_round(inc), inc)

    def test_template_figure_is_not_round(self):
        self.assertFalse(pt.human_round(96700))

    def test_round_and_cap_loans_are_not_eligible(self):
        self.assertFalse(pt.eligible(loan(1, 60000)))       # round income
        self.assertFalse(pt.eligible(loan(2, 100000)))      # $100k cap
        self.assertTrue(pt.eligible(loan(3, 96700)))


class Poisson(unittest.TestCase):
    def test_matches_direct_sum(self):
        for n, lam in ((0, 3.0), (1, 0.5), (5, 2.0), (12, 7.97), (30, 7.97)):
            direct = 1 - sum(math.exp(-lam) * lam ** k / math.factorial(k) for k in range(n))
            self.assertAlmostEqual(pt.poisson_sf(n, lam), direct, places=12)

    def test_tiny_tail_is_stable(self):
        # The published spike: 194 loans where neighbours average 7.97 -> about 10^-189.6.
        self.assertAlmostEqual(math.log10(pt.poisson_sf(194, 7.97)), -189.6, delta=0.1)


class ExactTests(unittest.TestCase):
    def test_fisher_upper_matches_enumeration(self):
        for args in ((3, 134, 5, 290), (0, 38, 1, 55), (4, 10, 0, 10), (2, 5, 7, 9)):
            self.assertAlmostEqual(fisher_upper(*args), brute_upper(*args), places=12)

    def test_published_pacer_p_value(self):
        self.assertAlmostEqual(fisher_upper(3, 134, 5, 290), 0.489, delta=0.001)

    def test_lower_and_upper_tails_add_to_one(self):
        a, n1, b, n2 = 3, 134, 5, 290
        k = a + b
        lower = fisher_lower(a - 1, n1, k - (a - 1), n2)  # P(X <= a-1) with the same total of hits
        self.assertAlmostEqual(lower + fisher_upper(a, n1, b, n2), 1.0, places=12)

    def test_wilson_interval(self):
        lo, hi = wilson(0, 38)
        self.assertEqual(lo, 0.0)
        self.assertGreater(hi, 0.05)
        lo, hi = wilson(3, 134)
        self.assertTrue(lo < 3 / 134 < hi)
        self.assertEqual(wilson(0, 0), (0.0, 0.0))


class Detector(unittest.TestCase):
    def background(self, rng, n=6000):
        # Smoothly spread incomes, so no single $25 bin stands out.
        return [loan(i, rng.uniform(70000, 99000)) for i in range(n)]

    def test_flags_a_planted_template(self):
        rng = random.Random(1)
        rows = self.background(rng) + [loan(100000 + i, 87310) for i in range(40)]  # planted non-round template
        for adjust in (False, True):
            ts, loan_bins = pt.templates(rows, adjust=adjust)
            self.assertEqual(ts[0]["income"], 87300)  # 87,310 falls in the $87,300 bin; strongest flag
            self.assertGreater(ts[0]["n"] - ts[0]["expected"], 30)
            self.assertEqual(ts[0]["people"], ts[0]["n"])  # every synthetic borrower has its own name
            self.assertTrue(all(loan_bins[str(100000 + i)] == 87300 for i in range(40)))
        self.assertEqual([t["income"] for t in pt.templates(rows, adjust=True)[0]], [87300])

    def test_known_bias_of_the_default_baseline(self):
        # With no template at all, the default baseline flags a modest bin that the round-income filter left
        # whole (documented in ppp_templates.py); the eligible-share baseline does not.
        rows = self.background(random.Random(1))
        flagged = pt.templates(rows)[0]
        self.assertTrue(all(t["n"] < 20 for t in flagged))
        self.assertEqual(pt.templates(rows, adjust=True)[0], [])

    def test_known_bias_of_the_adjusted_baseline(self):
        # Rounding that spills just past the filter's +-$10 tolerance (80,011 sits in the mostly-filtered $80,000
        # bin) is flagged by the adjusted baseline but not by the default: biased the other way.
        rows = self.background(random.Random(1)) + [loan(300000 + i, 80011) for i in range(12)]
        self.assertNotIn(80000, [t["income"] for t in pt.templates(rows)[0]])
        self.assertIn(80000, [t["income"] for t in pt.templates(rows, adjust=True)[0]])

    def test_round_income_cluster_is_ignored(self):
        rng = random.Random(2)
        rows = self.background(rng) + [loan(200000 + i, 80000) for i in range(200)]  # round: innocent
        self.assertEqual(pt.templates(rows, adjust=True)[0], [])
        self.assertNotIn(80000, [t["income"] for t in pt.templates(rows)[0]])

    def test_background_alone_flags_nothing_when_adjusted(self):
        for seed in (2, 3, 4, 5):
            self.assertEqual(pt.templates(self.background(random.Random(seed)), adjust=True)[0], [], seed)

    def test_eligible_share(self):
        # The $96,700 bin spans 96,688-96,712; 96,710+ is within $10 of $96,720 (a round weekly figure).
        self.assertAlmostEqual(pt.eligible_share(96700), 0.88)
        self.assertLess(pt.eligible_share(60000), 0.5)  # a round annual figure: most of its bin is filtered

if __name__ == "__main__":
    unittest.main()
