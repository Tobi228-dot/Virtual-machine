"""Кодирование команд УВМ в машинное представление little-endian."""

from .instructions import AssemblyError, Opcode, validate_fields


OPCODE_BITS = 7
REGISTER_C_SHIFT = 11
CONSTANT_C_SHIFT = 25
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
