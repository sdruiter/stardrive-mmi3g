"""The same answer as the program cksum on the MMI: checksum and size."""


def _table() -> list:
    rows = []
    for n in range(256):
        c = n << 24
        for _ in range(8):
            c = (c << 1) ^ 0x104C11DB7 if c & 0x80000000 else c << 1
        rows.append(c & 0xFFFFFFFF)
    return rows


TABLE = _table()


def cksum(data: bytes) -> str:
    crc, size = 0, len(data)
    for byte in data + size.to_bytes((size.bit_length() + 7) // 8, "little"):
        crc = (crc << 8) & 0xFFFFFFFF ^ TABLE[crc >> 24 ^ byte]
    return f"{crc ^ 0xFFFFFFFF} {size}"
