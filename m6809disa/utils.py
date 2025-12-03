# m6809disa/utils.py

hexa = "0123456789ABCDEF"

def byte_chop(byte_val: int, high: bool) -> int:
    return byte_val // 16 if high else byte_val % 16

def comp8bit(offset: int) -> int:
    return offset - 256 if offset & 0x80 else offset

def comp16bit(offset: int) -> int:
    return offset - 0x10000 if offset & 0x8000 else offset

def bit8hex(val: int) -> str:
    return f"${hexa[val >> 4]}{hexa[val & 0xF]}"

def bit16hex(val: int) -> str:
    hi = (val >> 8) & 0xFF
    lo = val & 0xFF
    return f"${hexa[hi >> 4]}{hexa[hi & 0xF]}{hexa[lo >> 4]}{hexa[lo & 0xF]}"

def read_u8(buf: bytes, offs: int) -> int:
    return buf[offs]

def read_u16_be(buf: bytes, offs: int) -> int:
    return (buf[offs] << 8) | buf[offs + 1]