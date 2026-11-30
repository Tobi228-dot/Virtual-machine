"""CLI интерпретатора: выполнение бинарного файла и JSON-дамп памяти."""

import argparse
import json
from pathlib import Path
import sys

if __package__:
    from .instructions import AssemblyError
    from .machine import Machine, MachineError, validate_range
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from src.instructions import AssemblyError
    from src.machine import Machine, MachineError, validate_range


def parse_arguments(argv):
    """Прочитать пути программы, JSON-дампа и границы диапазона."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", required=True, type=Path,
                        help="путь к машинной программе")
    parser.add_argument("--dump", required=True, type=Path,
                        help="путь к JSON-дампу данных")
    parser.add_argument("--start", required=True, type=int,
                        help="первый адрес дампа, включительно")
    parser.add_argument("--end", required=True, type=int,
                        help="последний адрес дампа, включительно")
    return parser.parse_args(argv)


def validate_paths(program, dump):
    """Не допустить перезаписи машинной программы дампом."""
    if program.resolve() == dump.resolve():
        raise MachineError("Программа и дамп должны быть разными файлами")
    if not dump.parent.is_dir():
        raise MachineError("Каталог дампа не существует")


def main(argv=None):
    """Выполнить программу и записать выбранный диапазон данных в JSON."""
    arguments = parse_arguments(argv)
    try:
        validate_paths(arguments.program, arguments.dump)
        validate_range(arguments.start, arguments.end)
        machine = Machine(arguments.program.read_bytes())
        machine.run()
        data = machine.dump(arguments.start, arguments.end)
        arguments.dump.write_text(json.dumps(data, indent=2, allow_nan=False),
                                  encoding="utf-8")
    except (OSError, AssemblyError, MachineError, ValueError) as error:
        print(f"Ошибка интерпретатора: {error}", file=sys.stderr)
        return 2
    print(f"Дамп памяти: {arguments.dump}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
