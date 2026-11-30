"""Интерпретация команд с раздельной памятью программы и данных."""

import math

from .codec import decode_instruction
from .instructions import MAX_REGISTER, Opcode


REGISTER_COUNT = MAX_REGISTER + 1
DATA_MEMORY_SIZE = 1 << 18
MIN_ADDRESS = 0


class MachineError(ValueError):
    """Ошибка исполнения или диапазона памяти учебной машины."""


class Machine:
    """Машина с байтами команд, регистрами и отдельным массивом данных."""

    def __init__(self, program):
        """Создать нулевые регистры и память данных, сохранить байты команд."""
        self.program = bytes(program)
        self.registers = [0] * REGISTER_COUNT
        self.memory = [0] * DATA_MEMORY_SIZE
        self.operations = {
            Opcode.LOAD_CONSTANT: self.load_constant,
            Opcode.READ_MEMORY: self.read_memory,
            Opcode.WRITE_MEMORY: self.write_memory,
            Opcode.SQUARE_ROOT: self.square_root,
        }

    def address(self, register):
        """Получить адрес данных из регистра и проверить границы."""
        value = self.registers[register]
        if not isinstance(value, int):
            raise MachineError(f"Регистр {register} содержит нецелый адрес")
        if not MIN_ADDRESS <= value < DATA_MEMORY_SIZE:
            raise MachineError(f"Адрес данных вне памяти: {value}")
        return value

    def load_constant(self, instruction):
        """Загрузить поле B в регистр C."""
        self.registers[instruction.c] = instruction.b

    def read_memory(self, instruction):
        """Прочитать M[R[B]] в R[C]."""
        self.registers[instruction.c] = self.memory[self.address(instruction.b)]

    def write_memory(self, instruction):
        """Записать R[B] в M[R[C]]."""
        self.memory[self.address(instruction.c)] = self.registers[instruction.b]

    def square_root(self, instruction):
        """Записать sqrt(M[R[B]]) в M[R[C]], сохранив исходные регистры."""
        value = self.memory[self.address(instruction.b)]
        target = self.address(instruction.c)
        try:
            result = math.sqrt(value)
        except (ValueError, TypeError, OverflowError) as error:
            message = "sqrt требует неотрицательного конечного числа"
            raise MachineError(message) from error
        if not math.isfinite(result):
            raise MachineError("sqrt не может сохранить бесконечность или NaN")
        self.memory[target] = result

    def run(self):
        """Декодировать и выполнять команды последовательно до конца файла."""
        offset = 0
        while offset < len(self.program):
            instruction, offset = decode_instruction(self.program, offset)
            operation = self.operations.get(instruction.a)
            if operation is None:
                message = f"Операция {instruction.a.name} не реализована"
                raise MachineError(message)
            operation(instruction)

    def dump(self, start, end):
        """Сформировать дамп включительного диапазона адресов данных."""
        validate_range(start, end)
        return {"start": start, "end": end, "memory": {
            str(address): self.memory[address]
            for address in range(start, end + 1)
        }}


def validate_range(start, end):
    """Проверить включительный диапазон дампа без отрицательных индексов."""
    if not MIN_ADDRESS <= start <= end < DATA_MEMORY_SIZE:
        raise MachineError(
            f"Диапазон дампа должен удовлетворять 0 <= start <= end "
            f"< {DATA_MEMORY_SIZE}"
        )
