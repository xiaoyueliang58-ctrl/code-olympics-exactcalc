import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(*args, stdin=None):
    return subprocess.run(
        [sys.executable, "-m", "exactcalc", *args],
        cwd=ROOT, input=stdin, text=True,
        capture_output=True, timeout=30)


class CliTests(unittest.TestCase):
    def test_single_expression(self):
        r = run("0.1+0.2")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "0.3\n")

    def test_error_exit_2(self):
        r = run("1/0")
        self.assertEqual(r.returncode, 2)
        self.assertTrue(r.stderr.strip())

    def test_units_listing(self):
        r = run("--units")
        self.assertEqual(r.returncode, 0)
        self.assertIn("km", r.stdout)
        self.assertIn("GiB", r.stdout)

    def test_fraction_flag(self):
        r = run("--fraction", "1/2")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "1/2")

    def test_batch_stdin(self):
        data = ("x = 3 m\nx * 2\n# comment\n"
                "\n1/0\n2+2\n")
        r = run(stdin=data)
        self.assertEqual(r.returncode, 1)
        self.assertIn("6 m", r.stdout)
        self.assertIn("4", r.stdout)
        self.assertIn("line 5", r.stderr.lower())

    def test_help(self):
        r = run("--help")
        self.assertEqual(r.returncode, 0)
        low = r.stdout.lower()
        self.assertTrue(
            "usage" in low or "exactcalc" in low)

    def test_unit_expression_cli(self):
        r = run("3 km to m")
        self.assertEqual(r.stdout.strip(), "3000 m")

    def test_bool_cli(self):
        r = run("3<4")
        self.assertEqual(r.stdout.strip(), "true")


if __name__ == "__main__":
    unittest.main()
