"""Проверки CLI и отсутствия записи машинного кода на первом этапе."""

import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from src.main import main


PROJECT = Path(__file__).resolve().parent.parent
SPECIFICATION = PROJECT / "examples/specification.asm"
EXPECTED = (
    "A=107, B=712, C=15\n"
    "A=50, B=8, C=8\n"
    "A=21, B=14, C=1\n"
    "A=37, B=10, C=13\n"
)


def capture_main(arguments):
    """Запустить CLI, перехватив стандартные потоки."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output):
        with contextlib.redirect_stderr(errors):
            code = main(arguments)
    return code, output.getvalue(), errors.getvalue()


class CliTests(unittest.TestCase):
    """Проверить аргументы, пути, вывод тестов и пользовательские ошибки."""

    def test_testing_output(self):
        """Тестовый режим воспроизводит поля всех примеров спецификации."""
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "program.bin"
            code, output, errors = capture_main(
                ["--source", str(SPECIFICATION), "--output", str(target),
                 "--test"],
            )
            self.assertEqual((code, output, errors), (0, EXPECTED, ""))
            self.assertFalse(target.exists())

    def test_normal_mode_preserves_output(self):
        """Первый этап не перезаписывает существующий двоичный файл."""
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "program.bin"
            target.write_bytes(b"original")
            result = capture_main(["--source", str(SPECIFICATION),
                                   "--output", str(target)])
            self.assertEqual(result, (0, "", ""))
            self.assertEqual(target.read_bytes(), b"original")

    def test_invalid_source(self):
        """Ошибочный исходник не даёт частичного вывода и traceback."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.asm"
            source.write_text("R[0] = 1\nR[16] = 2", encoding="utf-8")
            code, output, errors = capture_main(
                ["--source", str(source), "--output",
                 str(Path(directory) / "out.bin"), "--test"],
            )
            self.assertEqual(code, 2)
            self.assertEqual(output, "")
            self.assertIn("Строка 2", errors)
            self.assertNotIn("Traceback", errors)

    def test_missing_source(self):
        """Отсутствующий исходный файл даёт код 2 и сообщение."""
        with tempfile.TemporaryDirectory() as directory:
            code, _, errors = capture_main(
                ["--source", str(Path(directory) / "missing.asm"),
                 "--output", str(Path(directory) / "out.bin")],
            )
            self.assertEqual(code, 2)
            self.assertIn("Не удалось прочитать исходник", errors)

    def test_invalid_encoding(self):
        """Неверная кодировка исходника обрабатывается без traceback."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.asm"
            source.write_bytes(b"\xff")
            code, _, errors = capture_main(
                ["--source", str(source), "--output",
                 str(Path(directory) / "out.bin")],
            )
            self.assertEqual(code, 2)
            self.assertIn("Не удалось прочитать исходник", errors)

    def test_windows_bom(self):
        """Исходник UTF-8 с BOM из редактора Windows принимается."""
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.asm"
            source.write_text("R[15] = 712", encoding="utf-8-sig")
            code, output, _ = capture_main(
                ["--source", str(source), "--output",
                 str(Path(directory) / "out.bin"), "--test"],
            )
            self.assertEqual(code, 0)
            self.assertEqual(output, "A=107, B=712, C=15\n")

    def test_invalid_output_paths(self):
        """Нельзя выбрать каталог, исходник или отсутствующую папку."""
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            for target in (base, base / "missing/out.bin", SPECIFICATION):
                code, output, errors = capture_main(
                    ["--source", str(SPECIFICATION), "--output", str(target)],
                )
                self.assertEqual(code, 2)
                self.assertEqual(output, "")
                self.assertIn("Ошибка ассемблера", errors)

    def test_required_arguments_and_unknown_options(self):
        """CLI требует оба пути и отклоняет неизвестные параметры."""
        cases = [[], ["--source", str(SPECIFICATION)],
                 ["--output", "out.bin"], ["--unknown"]]
        for arguments in cases:
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    main(arguments)
            self.assertEqual(error.exception.code, 2)

    def test_real_entry_points(self):
        """Скрипт и модуль работают с путями, содержащими пробелы."""
        with tempfile.TemporaryDirectory(prefix="vm stage 1 ") as directory:
            for entry in ([str(PROJECT / "src/main.py")], ["-m", "src.main"]):
                result = subprocess.run(
                    [sys.executable, *entry, "--source", str(SPECIFICATION),
                     "--output", str(Path(directory) / "program.bin"),
                     "--test"], cwd=PROJECT, capture_output=True,
                    encoding="utf-8", check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, EXPECTED)


if __name__ == "__main__":
    unittest.main()
