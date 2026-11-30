"""CLI ассемблера: перевод исходной программы в промежуточные команды."""

import argparse
from pathlib import Path
import sys

if __package__:
    from .instructions import AssemblyError
    from .parser import parse_program
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.instructions import AssemblyError
    from src.parser import parse_program


def parse_arguments(argv):
    """Прочитать пути исходника, будущего бинарного файла и тестовый флаг."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True,
                        help="путь к исходному файлу UTF-8")
    parser.add_argument("--output", type=Path, required=True,
                        help="путь к двоичному результату (запись на этапе 2)")
    parser.add_argument("--test", action="store_true",
                        help="вывести поля A, B и C каждой команды")
    return parser.parse_args(argv)


def validate_paths(source, output):
    """Проверить разные пути и существование каталога результата."""
    if source.resolve() == output.resolve():
        message = "Исходник и результат должны быть разными файлами"
        raise AssemblyError(message)
    if not output.parent.is_dir():
        raise AssemblyError("Каталог выходного файла не существует")
    if output.exists() and not output.is_file():
        raise AssemblyError("Выходной путь указывает не на обычный файл")


def read_program(path):
    """Прочитать исходник UTF-8, в том числе с BOM из Windows-редактора."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as error:
        message = f"Не удалось прочитать исходник: {error}"
        raise AssemblyError(message) from error


def main(argv=None):
    """Разобрать программу; в тестовом режиме вывести внутренние поля."""
    arguments = parse_arguments(argv)
    try:
        validate_paths(arguments.source, arguments.output)
        instructions = parse_program(read_program(arguments.source))
    except (AssemblyError, OSError) as error:
        print(f"Ошибка ассемблера: {error}", file=sys.stderr)
        return 2
    if arguments.test:
        for instruction in instructions:
            print(instruction.as_fields())
    return 0


if __name__ == "__main__":
    sys.exit(main())
