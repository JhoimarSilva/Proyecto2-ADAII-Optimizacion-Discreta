
import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "Proyecto.mzn"
INSTANCE = ROOT / "Pruebas" / "MinPol1.dzn"

# Ruta de MiniZinc instalada en tu computador.
MINIZINC = r"C:\Program Files\MiniZinc\minizinc.exe"


class TestMinizincIntegration(unittest.TestCase):

    def test_minpol1_official_result(self):
        """Verify MinPol1 using the real MiniZinc solver."""

        result = subprocess.run(
            [
                MINIZINC,
                "--solver", "highs",
                str(MODEL),
                str(INSTANCE),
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

        match = re.search(
            r"POLARIZACION_MINIMA=([0-9.]+)",
            result.stdout,
        )

        self.assertIsNotNone(
            match,
            msg=f"Polarization not found:\n{result.stdout}",
        )

        polarization = float(match.group(1))

        self.assertAlmostEqual(
            polarization,
            0.090,
            places=3,
            msg="MinPol1 does not match the official result.",
        )


if __name__ == "__main__":
    unittest.main()
