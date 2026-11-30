"""Проверки всех команд, ошибок и разрядности полей варианта 13."""

from pathlib import Path
import unittest

from src.instructions import (
    AssemblyError, MAX_CONSTANT, MAX_REGISTER, Opcode,
)
from src.parser import parse_program, parse_statement


PROJECT = Path(__file__).resolve().parent.parent


class ParserTests(unittest.TestCase):
    """Проверить перевод присваиваний в поля спецификации."""

    def test_specification_examples(self):
        """Все четыре команды дают поля, указанные в PDF, в нужном порядке."""
        path = PROJECT / "examples/specification.asm"
        source = path.read_text(encoding="utf-8")
        instructions = parse_program(source)
        fields = [(int(item.a), item.b, item.c) for item in instructions]
        self.assertEqual(fields, [(107, 712, 15), (50, 8, 8),
                                  (21, 14, 1), (37, 10, 13)])

    def test_operand_direction(self):
        """Источник попадает в B, а приёмник в C, даже если номера разные."""
        cases = [
            ("R[2] = M[R[3]]", Opcode.READ_MEMORY),
            ("M[R[2]] = R[3]", Opcode.WRITE_MEMORY),
            ("M[R[2]] = sqrt(M[R[3]])", Opcode.SQUARE_ROOT),
        ]
        for source, opcode in cases:
            with self.subTest(source=source):
                result = parse_statement(source)
                self.assertEqual((result.a, result.b, result.c), (opcode, 3, 2))

    def test_constant_boundaries(self):
        """Нулевая и максимальная 18-битные константы допустимы."""
        for value in (0, MAX_CONSTANT):
            result = parse_statement(f"R[{MAX_REGISTER}] = {value}")
            self.assertEqual(result.b, value)
            self.assertEqual(result.c, MAX_REGISTER)

    def test_register_boundaries(self):
        """Крайние 4-битные номера источника и приёмника допустимы."""
        for b, c in ((0, MAX_REGISTER), (MAX_REGISTER, 0)):
            statement = f"M[R[{c}]] = sqrt(M[R[{b}]])"
            result = parse_statement(statement)
            self.assertEqual((result.b, result.c), (b, c))

    def test_invalid_constant(self):
        """Отрицательная или превышающая 18 бит константа отклоняется."""
        for value in (-1, MAX_CONSTANT + 1):
            with self.assertRaisesRegex(AssemblyError, "Поле B"):
                parse_statement(f"R[0] = {value}")

    def test_invalid_registers(self):
        """Диапазоны регистров проверяются для каждой команды."""
        templates = ["R[{c}] = 1", "R[{c}] = M[R[0]]",
                     "M[R[{c}]] = R[0]", "M[R[{c}]] = sqrt(M[R[0]])"]
        for template in templates:
            for value in (-1, MAX_REGISTER + 1):
                with self.assertRaisesRegex(AssemblyError, "Поле C"):
                    parse_statement(template.format(c=value))
        for value in (-1, MAX_REGISTER + 1):
            for statement in (f"R[0] = M[R[{value}]]",
                              f"M[R[0]] = R[{value}]",
                              f"M[R[0]] = sqrt(M[R[{value}]] )"):
                with self.assertRaisesRegex(AssemblyError, "Поле B"):
                    parse_statement(statement)

    def test_whitespace_and_comments(self):
        """Пустые строки, комментарии и пробелы не меняют команды."""
        source = "# comment\n\n R [ 15 ] = 712 # constant\n"
        self.assertEqual(parse_program(source)[0].as_fields(),
                         "A=107, B=712, C=15")
        result = parse_program("M [ R [ 13 ] ] = sqrt ( M [ R [ 10 ] ] )")
        self.assertEqual(result[0].as_fields(), "A=37, B=10, C=13")

    def test_invalid_syntax(self):
        """Чужие операции, недописанные команды и лишний текст отклоняются."""
        cases = ["R[0] = R[1]", "R[0] = 1.5", "R[0] = 0x10",
                 "R[0] = 1 trailing", "M[0] = R[1]", "R[0] = sqrt(R[1])",
                 "r[0] = 1", "R[0] =", "R[0] = 1; R[1] = 2"]
        for source in cases:
            with self.subTest(source=source):
                with self.assertRaises(AssemblyError):
                    parse_statement(source)

    def test_error_line_number(self):
        """Номер ошибки относится к исходному файлу, включая комментарии."""
        with self.assertRaisesRegex(AssemblyError, "Строка 4:"):
            parse_program("# comment\n\nR[0] = 1\nR[16] = 2")

    def test_empty_program(self):
        """Файл без команд превращается в пустой список."""
        self.assertEqual(parse_program("# comment\n\n"), [])


if __name__ == "__main__":
    unittest.main()
