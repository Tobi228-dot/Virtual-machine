"""Сборка и исполнение трёх тестовых задач для вектора длины 5."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from src.codec import encode_program
from src.machine import Machine
from src.parser import parse_program


PROJECT = Path(__file__).resolve().parent.parent
CASES = {
    "vector1": ([0, 1, 4, 9, 16], [0.0, 1.0, 2.0, 3.0, 4.0]),
    "vector2": ([25, 36, 49, 64, 81], [5.0, 6.0, 7.0, 8.0, 9.0]),
    "vector3": ([2, 3, 5, 7, 10], [1.4142135623730951, 1.7320508075688772,
                                    2.23606797749979, 2.6457513110645907,
                                    3.1622776601683795]),
}


class VectorTests(unittest.TestCase):
    """Проверить новый вектор и сохранность всех исходных элементов."""

    def test_three_vector_programs(self):
        """Каждый исходник проходит полный цикл сборки и интерпретации."""
        for name, (values, expected) in CASES.items():
            with self.subTest(name=name):
                path = PROJECT / f"examples/{name}.asm"
                source = path.read_text(encoding="utf-8")
                machine = Machine(encode_program(parse_program(source)))
                machine.run()
                self.assertEqual(machine.memory[100:105], values)
                for actual, wanted in zip(machine.memory[200:205], expected):
                    self.assertAlmostEqual(actual, wanted, places=12)

    def test_cli_compiles_and_dumps_all_vectors(self):
        """Оба отдельных CLI дают JSON с пятью ожидаемыми результатами."""
        environment = dict(os.environ, PYTHONIOENCODING="utf-8")
        with tempfile.TemporaryDirectory(prefix="vm vector ") as directory:
            for name, (_, expected) in CASES.items():
                binary = Path(directory) / f"{name}.bin"
                dump = Path(directory) / f"{name}.dump.json"
                commands = [
                    [str(PROJECT / "src/main.py"), "--source",
                     str(PROJECT / f"examples/{name}.asm"), "--output",
                     str(binary)],
                    [str(PROJECT / "src/interpreter.py"), "--program",
                     str(binary), "--dump", str(dump), "--start", "200",
                     "--end", "204"],
                ]
                for command in commands:
                    result = subprocess.run(
                        [sys.executable, *command], cwd=directory,
                        capture_output=True, encoding="utf-8", check=False,
                        env=environment,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                data = json.loads(dump.read_text(encoding="utf-8"))
                self.assertEqual(set(data["memory"]),
                                 {"200", "201", "202", "203", "204"})
                for index, value in enumerate(expected, start=200):
                    self.assertAlmostEqual(data["memory"][str(index)], value,
                                           places=12)


if __name__ == "__main__":
    unittest.main()
