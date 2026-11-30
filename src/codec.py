"""Кодирование команд УВМ в машинное представление little-endian."""

from .instructions import (
    AssemblyError, Instruction, MAX_CONSTANT, MAX_REGISTER, Opcode,
    validate_fields,
)


OPCODE_BITS = 7
REGISTER_C_SHIFT = 11
CONSTANT_C_SHIFT = 25
OPCODE_MASK = (1 << OPCODE_BITS) - 1
CONSTANT_USED_BITS = 29
REGISTER_USED_BITS = 15
MIN_OFFSET = 0
COMMAND_SIZES = {
    Opcode.LOAD_CONSTANT: 4,
    Opcode.READ_MEMORY: 2,
    Opcode.WRITE_MEMORY: 2,
    Opcode.SQUARE_ROOT: 2,
}


def encode_instruction(instruction):
    """Упаковать поля A/B/C в 2 или 4 байта по спецификации варианта 13."""
    if instruction.a not in COMMAND_SIZES:
        raise AssemblyError(f"Неизвестный код операции: {instruction.a}")
    validate_fields(instruction.a, instruction.b, instruction.c)
    c_shift = REGISTER_C_SHIFT
    if instruction.a == Opcode.LOAD_CONSTANT:
        c_shift = CONSTANT_C_SHIFT
    word = int(instruction.a)
    word |= instruction.b << OPCODE_BITS
    word |= instruction.c << c_shift
    return word.to_bytes(COMMAND_SIZES[instruction.a], byteorder="little")


def encode_program(instructions):
    """Соединить байты всех команд в один машинный файл."""
    return b"".join(encode_instruction(item) for item in instructions)


def format_bytes(data):
    """Представить команду как 0xXX, 0xYY в формате тестов задания."""
    return ", ".join(f"0x{value:02X}" for value in data)


def decode_instruction(data, offset):
    """Прочитать одну машинную команду, вернуть объект и следующее смещение."""
    if not MIN_OFFSET <= offset < len(data):
        raise AssemblyError("Смещение команды вне программы")
    try:
        opcode = Opcode(data[offset] & OPCODE_MASK)
    except ValueError as error:
        raise AssemblyError(f"Неизвестная команда по смещению {offset}") \
            from error
    end = offset + COMMAND_SIZES[opcode]
    if end > len(data):
        raise AssemblyError(f"Обрезанная команда по смещению {offset}")
    word = int.from_bytes(data[offset:end], byteorder="little")
    b_mask, c_shift = MAX_REGISTER, REGISTER_C_SHIFT
    used_bits = REGISTER_USED_BITS
    if opcode == Opcode.LOAD_CONSTANT:
        b_mask, c_shift = MAX_CONSTANT, CONSTANT_C_SHIFT
        used_bits = CONSTANT_USED_BITS
    if word >> used_bits:
        raise AssemblyError(f"Ненулевые резервные биты по смещению {offset}")
    instruction = Instruction(opcode, (word >> OPCODE_BITS) & b_mask,
                              (word >> c_shift) & MAX_REGISTER)
    return instruction, end
