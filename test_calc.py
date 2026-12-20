"""Tests for the expression evaluator in calc.py.

Run with: python -m unittest test_calc
"""

import unittest

from calc import calculate


class CalculateTests(unittest.TestCase):
    def test_basic_arithmetic(self):
        self.assertEqual(calculate("1+2*3"), 7)
        self.assertEqual(calculate("(1+2)*3"), 9)
        self.assertEqual(calculate("10/4"), 2.5)
        self.assertEqual(calculate("-5+3"), -2)

    def test_power(self):
        self.assertEqual(calculate("2**10"), 1024)
        self.assertEqual(calculate("2^10"), 1024)

    def test_percent(self):
        self.assertEqual(calculate("50%"), 0.5)
        self.assertEqual(calculate("(50+50)%"), 1)
        self.assertAlmostEqual(calculate("200+10%"), 200.1)
        self.assertEqual(calculate("50%%"), 0.005)

    def test_division_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            calculate("1/0")

    def test_unsupported_expressions(self):
        for expression in ("__import__('os')", "1;2", "x+1", "%", "(-1)**0.5"):
            with self.subTest(expression=expression):
                with self.assertRaises((SyntaxError, ValueError)):
                    calculate(expression)

    def test_oversized_results_are_rejected_before_computing(self):
        for expression in ("10**1001", "(10**1000)**1000", "999**999"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    calculate(expression)

    def test_deeply_nested_expression_is_rejected(self):
        expression = "-" * 200 + "1"
        with self.assertRaises((SyntaxError, ValueError, RecursionError)):
            calculate(expression)

    def test_overlong_expression_is_rejected(self):
        with self.assertRaises(ValueError):
            calculate("1+" * 300 + "1")


if __name__ == "__main__":
    unittest.main()
