"""Команды и ограничения полей учебной виртуальной машины."""

from dataclasses import dataclass
from enum import IntEnum


REGISTER_BITS = 4
CONSTANT_BITS = 18
MIN_FIELD = 0
MAX_REGISTER = (1 << REGISTER_BITS) - 1
MAX_CONSTANT = (1 << CONSTANT_BITS) - 1


class Opcode(IntEnum):
    """Значения поля A согласно спецификации варианта 13."""

    LOAD_CONSTANT = 107
    READ_MEMORY = 50
    WRITE_MEMORY = 21
    SQUARE_ROOT = 37


class AssemblyError(ValueError):
    """Ошибка синтаксиса или значения поля исходной программы."""


@dataclass(frozen=True)
class Instruction:
    """Промежуточное представление команды: поля A, B и C."""

    a: Opcode
    b: int
    c: int

    def as_fields(self):
        """Представить команду полями в формате тестов спецификации."""
        return f"A={int(self.a)}, B={self.b}, C={self.c}"


def validate_fields(opcode, b, c):
    """Проверить разрядность константы и номеров регистров."""
    maximum = MAX_CONSTANT if opcode == Opcode.LOAD_CONSTANT else MAX_REGISTER
    if not MIN_FIELD <= b <= maximum:
        raise AssemblyError(f"Поле B должно быть в диапазоне 0..{maximum}")
    if not MIN_FIELD <= c <= MAX_REGISTER:
        raise AssemblyError(f"Поле C должно быть в диапазоне 0..{MAX_REGISTER}")
