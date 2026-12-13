
import ast
import re
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "Proyecto.mzn"
INSTANCE = ROOT / "Pruebas" / "MinPol1.dzn"


def find_minizinc():
    """Find MiniZinc in PATH or common Windows installation folders."""
    executable = shutil.which("minizinc")
    if executable:
        return executable

    windows_path = Path(r"C:\Program Files\MiniZinc\minizinc.exe")
    if windows_path.is_file():
        return str(windows_path)

    raise FileNotFoundError(
        "MiniZinc was not found. Install MiniZinc or configure PATH."
    )


def read_parameter(content, name):
    """Read a numeric or array parameter from a DZN file."""
    match = re.search(
        rf"\b{re.escape(name)}\s*=\s*(\[[^\]]*\]|[^;]+)\s*;",
        content,
    )
    if not match:
        raise ValueError(f"Missing DZN parameter: {name}")

    return ast.literal_eval(match.group(1).strip())


def read_cost_matrix(content):
    """Read the two-dimensional cost matrix from a DZN file."""
    match = re.search(
        r"\bcosto\s*=\s*\[\|(.*?)\|\]\s*;",
        content,
        re.DOTALL,
    )

    if not match:
        raise ValueError("Cost matrix not found in DZN file.")

    return [
        [float(value.strip()) for value in row.split(",")]
        for row in match.group(1).split("|")
        if row.strip()
    ]


def read_output_number(output, name):
    match = re.search(
        rf"^{re.escape(name)}=([0-9.]+)",
        output,
        re.MULTILINE,
    )
    if not match:
        raise ValueError(f"Missing output value: {name}")

    return float(match.group(1))


class TestMinizincIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Execute the official MinPol1 instance once."""
        cls.data = INSTANCE.read_text(encoding="utf-8-sig")

        cls.n = read_parameter(cls.data, "n")
        cls.p = read_parameter(cls.data, "p")
        cls.budget = read_parameter(cls.data, "ct")
        cls.max_movs = read_parameter(cls.data, "MaxMovs")
        cls.costs = read_cost_matrix(cls.data)
        cls.extra_costs = read_parameter(cls.data, "ce")

        result = subprocess.run(
            [
                find_minizinc(),
                "--solver", "highs",
                str(MODEL),
                str(INSTANCE),
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

        if result.returncode != 0:
            raise RuntimeError(
                f"MiniZinc execution failed:\n{result.stderr}"
            )

        cls.output = result.stdout

        cls.polarization = read_output_number(
            cls.output, "POLARIZACION_MINIMA"
        )
        cls.cost_used = read_output_number(
            cls.output, "COSTO_USADO"
        )
        cls.moves_used = read_output_number(
            cls.output, "MOVIMIENTOS_USADOS"
        )

        final_match = re.search(
            r"DISTRIBUCION_FINAL=(\[[^\n]+\])",
            cls.output,
        )
        if not final_match:
            raise ValueError("Final distribution not found.")

        cls.final = ast.literal_eval(final_match.group(1))

        matrix_text = cls.output.split(
            "MATRIZ_MOVIMIENTOS=", 1
        )[-1]

        cls.matrix = [
            ast.literal_eval(line.strip())
            for line in matrix_text.splitlines()
            if line.strip().startswith("[")
        ]

    def test_minpol1_official_result(self):
        """Check the official MinPol1 objective value."""
        self.assertAlmostEqual(
            self.polarization,
            0.090,
            places=3,
        )

    def test_population_is_conserved(self):
        """The final population must equal the initial population."""
        self.assertEqual(sum(self.final), self.n)
        self.assertTrue(all(value >= 0 for value in self.final))

    def test_movement_matrix_is_consistent(self):
        """Movements must agree with the final distribution."""
        m = len(self.p)

        self.assertEqual(len(self.matrix), m)
        self.assertTrue(
            all(len(row) == m for row in self.matrix)
        )

        for i in range(m):
            outgoing = sum(self.matrix[i])
            incoming = sum(self.matrix[j][i] for j in range(m))

            self.assertTrue(
                all(
                    isinstance(value, int) and value >= 0
                    for value in self.matrix[i]
                )
            )

            self.assertLessEqual(outgoing, self.p[i])

            expected_final = self.p[i] - outgoing + incoming

            self.assertEqual(
                self.final[i],
                expected_final,
            )

    def test_budget_is_respected(self):
        """The total cost must not exceed the available budget."""
        self.assertGreaterEqual(self.cost_used, 0)
        self.assertLessEqual(
            self.cost_used,
            self.budget + 0.0001,
        )

    
    def test_calculated_cost_matches_solver(self):
        """Recalculate movement cost using the official input data."""
        m = len(self.p)

        self.assertEqual(len(self.costs), m)
        self.assertTrue(
            all(len(row) == m for row in self.costs)
        )
        self.assertEqual(len(self.extra_costs), m)

        calculated_cost = sum(
            self.matrix[i][j] * (
                self.costs[i][j] * (1 + self.p[i] / self.n)
                + (
                    self.extra_costs[j]
                    if self.p[j] == 0
                    else 0
                )
            )
            for i in range(m)
            for j in range(m)
            if i != j
        )

        self.assertAlmostEqual(
            calculated_cost,
            self.cost_used,
            delta=0.0001,
            msg="Calculated cost differs from MiniZinc output.",
        )

        self.assertLessEqual(
            calculated_cost,
            self.budget + 1e-7,
        )

    def test_movement_limit_is_respected(self):
        """The weighted number of movements must respect MaxMovs."""
        calculated_moves = sum(
            abs(j - i) * self.matrix[i][j]
            for i in range(len(self.p))
            for j in range(len(self.p))
            if i != j
        )

        self.assertEqual(calculated_moves, int(self.moves_used))
        self.assertLessEqual(
            calculated_moves,
            self.max_movs,
        )


    def test_minpol2_official_result(self):
        """Verify the official MinPol2 objective value."""
        instance = ROOT / "Pruebas" / "MinPol2.dzn"

        result = subprocess.run(
            [
                find_minizinc(),
                "--solver", "highs",
                str(MODEL),
                str(instance),
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=f"MiniZinc failed:\n{result.stderr}",
        )

        polarization = read_output_number(
            result.stdout,
            "POLARIZACION_MINIMA",
        )

        self.assertAlmostEqual(polarization, 0.0, places=3)


if __name__ == "__main__":
    unittest.main()
