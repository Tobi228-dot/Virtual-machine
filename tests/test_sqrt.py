"""Проверки АЛУ: квадратный корень и сохранение результата в память."""

import math
from pathlib import Path
import unittest

from src.codec import encode_program
from src.machine import Machine, MachineError
from src.parser import parse_program


PROJECT = Path(__file__).resolve().parent.parent


class SqrtTests(unittest.TestCase):
    """Проверить целые и дробные результаты, самозапись и ошибки sqrt."""

    def test_assembled_example(self):
        """Собранный пример даёт корень квадрата и иррациональный результат."""
        source = (PROJECT / "examples/sqrt.asm").read_text(encoding="utf-8")
        machine = Machine(encode_program(parse_program(source)))
        machine.run()
        self.assertEqual(machine.memory[200], 9.0)
        self.assertAlmostEqual(machine.memory[201], math.sqrt(2))
        self.assertEqual(machine.memory[100:102], [81, 2])

    def test_zero_and_in_place(self):
        """Самозапись использует прежнее число и допускает ноль."""
        program = encode_program(parse_program("M[R[0]] = sqrt(M[R[0]])"))
        for value, expected in ((0, 0.0), (16, 4.0), (0.25, 0.5)):
            machine = Machine(program)
            machine.memory[0] = value
            machine.run()
            self.assertEqual(machine.memory[0], expected)

    def test_invalid_values_do_not_replace_target(self):
        """Отрицательные и нечисловые значения не повреждают приёмник."""
        program = encode_program(parse_program("M[R[1]] = sqrt(M[R[0]])"))
        for value in (-1, float("inf"), float("nan"), "bad"):
            machine = Machine(program)
            machine.registers[1] = 1
            machine.memory[0], machine.memory[1] = value, 99
            with self.assertRaises(MachineError):
                machine.run()
            self.assertEqual(machine.memory[1], 99)


if __name__ == "__main__":
    unittest.main()
