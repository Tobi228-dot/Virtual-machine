"""Проверки машинных кодов по независимым примерам спецификации."""

import unittest

from src.codec import encode_instruction, encode_program
from src.instructions import (
    AssemblyError, Instruction, MAX_CONSTANT, MAX_REGISTER, Opcode,
)
from src.parser import parse_program


class CodecTests(unittest.TestCase):
    """Сравнить байты с PDF, проверить границы и порядок команд."""

    def test_specification_bytes(self):
        """Четыре независимых эталона из PDF совпадают побайтово."""
        cases = [
            ("R[15] = 712", bytes([0x6B, 0x64, 0x01, 0x1E])),
            ("R[8] = M[R[8]]", bytes([0x32, 0x44])),
            ("M[R[1]] = R[14]", bytes([0x15, 0x0F])),
            ("M[R[13]] = sqrt(M[R[10]])", bytes([0x25, 0x6D])),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                actual = encode_program(parse_program(source))
                self.assertEqual(actual, expected)

    def test_concatenation(self):
        """Команды разных размеров записываются подряд без разделителей."""
        source = "R[15] = 712\nR[8] = M[R[8]]"
        self.assertEqual(encode_program(parse_program(source)),
                         bytes([0x6B, 0x64, 0x01, 0x1E, 0x32, 0x44]))
        self.assertEqual(encode_program([]), b"")

    def test_upper_boundary(self):
        """Максимальные поля не занимают зарезервированные биты."""
        item = Instruction(Opcode.LOAD_CONSTANT, MAX_CONSTANT, MAX_REGISTER)
        self.assertEqual(encode_instruction(item), b"\xeb\xff\xff\x1f")

    def test_invalid_fields(self):
        """Даже ручное промежуточное представление проходит валидацию."""
        for item in (Instruction(Opcode.LOAD_CONSTANT, MAX_CONSTANT + 1, 0),
                     Instruction(Opcode.READ_MEMORY, MAX_REGISTER + 1, 0),
                     Instruction(127, 0, 0)):
            with self.assertRaises(AssemblyError):
                encode_instruction(item)


if __name__ == "__main__":
    unittest.main()
