"""Проверки декодирования, базовых команд, копирования и JSON-дампа."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from src.codec import decode_instruction, encode_program
from src.instructions import AssemblyError
from src.interpreter import main
from src.machine import DATA_MEMORY_SIZE, Machine, MachineError
from src.parser import parse_program


PROJECT = Path(__file__).resolve().parent.parent


def assemble(source):
    """Получить машинные байты тестовой программы."""
    return encode_program(parse_program(source))


class MachineTests(unittest.TestCase):
    """Проверять выполнение бинарной программы и выбранный дамп."""

    def test_decode_specification(self):
        """Декодирование независимо заданных байтов даёт поля PDF."""
        data = bytes.fromhex("6b64011e3244150f256d")
        expected = [(107, 712, 15), (50, 8, 8), (21, 14, 1), (37, 10, 13)]
        offset = 0
        for fields in expected:
            item, offset = decode_instruction(data, offset)
            self.assertEqual((int(item.a), item.b, item.c), fields)
        self.assertEqual(offset, len(data))

    def test_malformed_commands(self):
        """Неизвестные, обрезанные и ненулевые резервные биты отклоняются."""
        for data in (b"\x00", b"\x6b", b"\x32", b"\x6b\x00\x00\x20",
                     b"\x32\x80"):
            with self.assertRaises(AssemblyError):
                decode_instruction(data, 0)

    def test_load_store_and_read(self):
        """Косвенные адреса и загрузка регистра-приёмника выполняются."""
        source = "R[0] = 7\nR[1] = 49\nM[R[0]] = R[1]\nR[2] = M[R[0]]"
        machine = Machine(assemble(source))
        machine.run()
        self.assertEqual(machine.memory[7], 49)
        self.assertEqual(machine.registers[2], 49)

    def test_same_source_and_target_register(self):
        """При B=C чтение использует прежний адрес, затем меняет регистр."""
        machine = Machine(assemble("R[8] = M[R[8]]"))
        machine.registers[8] = 100
        machine.memory[100] = 17
        machine.run()
        self.assertEqual(machine.registers[8], 17)

    def test_copy_array(self):
        """Программа копирует три значения и сохраняет исходный массив."""
        source = (PROJECT / "examples/copy.asm").read_text(encoding="utf-8")
        machine = Machine(assemble(source))
        machine.run()
        self.assertEqual(machine.memory[100:103], [4, 9, 16])
        self.assertEqual(machine.memory[200:203], [4, 9, 16])

    def test_separate_memories(self):
        """Запись данных по адресу 0 не меняет байты команды по адресу 0."""
        program = assemble("R[0] = 0\nR[1] = 123\nM[R[0]] = R[1]")
        machine = Machine(program)
        machine.run()
        self.assertEqual(machine.program, program)
        self.assertEqual(machine.memory[0], 123)

    def test_invalid_data_addresses(self):
        """Отрицательные, слишком большие и дробные адреса отклоняются."""
        for address in (-1, DATA_MEMORY_SIZE, 1.5):
            machine = Machine(assemble("R[1] = M[R[0]]"))
            machine.registers[0] = address
            with self.assertRaises(MachineError):
                machine.run()

    def test_empty_program_and_dump_bounds(self):
        """Пустая программа сохраняет нулевые данные, диапазон включительный."""
        machine = Machine(b"")
        machine.run()
        self.assertEqual(machine.dump(0, 0),
                         {"start": 0, "end": 0, "memory": {"0": 0}})
        for start, end in ((-1, 0), (5, 4), (0, DATA_MEMORY_SIZE)):
            with self.assertRaises(MachineError):
                machine.dump(start, end)

    def test_sqrt_uses_indirect_memory(self):
        """sqrt берёт исходное число и сохраняет результат по адресам из R."""
        machine = Machine(assemble("M[R[1]] = sqrt(M[R[0]])"))
        machine.registers[0], machine.registers[1] = 100, 200
        machine.memory[100] = 81
        machine.run()
        self.assertEqual(machine.memory[200], 9.0)
        self.assertEqual(machine.memory[100], 81)
        self.assertEqual(machine.registers[:2], [100, 200])

    def test_cli_json_dump(self):
        """CLI читает бинарный файл и сохраняет ровно выбранные адреса."""
        source = (PROJECT / "examples/copy.asm").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as directory:
            program, dump = Path(directory) / "in.bin", Path(directory) / "out"
            program.write_bytes(assemble(source))
            with contextlib.redirect_stdout(io.StringIO()):
                result = main(["--program", str(program), "--dump", str(dump),
                               "--start", "200", "--end", "202"])
            self.assertEqual(result, 0)
            data = json.loads(dump.read_text(encoding="utf-8"))
            self.assertEqual(data, {"start": 200, "end": 202,
                                   "memory": {"200": 4, "201": 9, "202": 16}})

    def test_cli_error_does_not_replace_dump(self):
        """При обрезанной программе прежний дамп не заменяется."""
        with tempfile.TemporaryDirectory() as directory:
            program, dump = Path(directory) / "in.bin", Path(directory) / "out"
            program.write_bytes(b"\x6b")
            dump.write_text("old")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                result = main(["--program", str(program), "--dump", str(dump),
                               "--start", "0", "--end", "0"])
            self.assertEqual(result, 2)
            self.assertEqual(dump.read_text(encoding="utf-8"), "old")
            self.assertNotIn("Traceback", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
