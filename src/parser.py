"""Разбор алгебраического языка ассемблера в поля команд."""

import re

from .instructions import AssemblyError, Instruction, Opcode, validate_fields


NUMBER = r"-?\d+"
DESTINATION = rf"R\s*\[\s*(?P<c>{NUMBER})\s*\]"
SOURCE = rf"R\s*\[\s*(?P<b>{NUMBER})\s*\]"
PATTERNS = {
    Opcode.LOAD_CONSTANT: rf"{DESTINATION}\s*=\s*(?P<b>{NUMBER})",
    Opcode.READ_MEMORY: rf"{DESTINATION}\s*=\s*M\s*\[\s*{SOURCE}\s*\]",
    Opcode.WRITE_MEMORY: rf"M\s*\[\s*{DESTINATION}\s*\]\s*=\s*{SOURCE}",
    Opcode.SQUARE_ROOT: (
        rf"M\s*\[\s*{DESTINATION}\s*\]\s*=\s*sqrt\s*\(\s*"
        rf"M\s*\[\s*{SOURCE}\s*\]\s*\)"
    ),
}


def parse_statement(text):
    """Разобрать одно присваивание и проверить диапазоны полей."""
    for opcode, pattern in PATTERNS.items():
        match = re.fullmatch(pattern, text)
        if match:
            b, c = int(match["b"]), int(match["c"])
            validate_fields(opcode, b, c)
            return Instruction(opcode, b, c)
    raise AssemblyError(f"Неизвестная команда или неверный синтаксис: {text}")


def parse_program(source):
    """Преобразовать текст в список команд, сохранив номера ошибок."""
    instructions = []
    for number, line in enumerate(source.splitlines(), start=1):
        statement = line.split("#", 1)[0].strip()
        if not statement:
            continue
        try:
            instructions.append(parse_statement(statement))
        except ValueError as error:
            raise AssemblyError(f"Строка {number}: {error}") from error
    return instructions
