#!/usr/bin/env python3
"""Turn Audi's compiled menu software (J9 2.3 format, in lsd.jxe) into ordinary Java class files.

    python3 tools/j9_to_class.py lsd.jxe classes.jar

For compiling and testing on the computer only. The result is Audi's: never commit or publish it, or put it on a card.
Whole numbers and fractions look the same in the J9 format, so Java must run with -Xint -noverify.
Standard library only; nothing from the file is run.
"""
import struct
import sys
import zipfile
from pathlib import Path

VERSION = 46
# The computer's own Java has these
SKIP = ("java/", "javax/microedition/io/", "com/ibm/oti/", "com/ibm/icu/")
ONE_BYTE_ARG = {0x10, 0x12, 0xBC, *range(0x15, 0x1A), *range(0x36, 0x3B)}
WIDE = {0xCB + k: op for k, op in enumerate([0x15, 0x16, 0x17, 0x18, 0x19, 0x36, 0x37, 0x38, 0x39, 0x3A])}
RETURNS = {"V": 0xB1, "J": 0xAD, "F": 0xAE, "D": 0xAF, "L": 0xB0, "[": 0xB0}


class Rom:
    def __init__(self, data: bytes):
        if data[:4] != b"J99J":
            sys.exit("not a J9 class file")
        self.data = data
        table = 0x14 + self.int(0x14)
        self.classes = {self.text(self.link(table + 8 * k)): self.link(table + 8 * k + 4)
                        for k in range(self.uint(12))}

    def int(self, at): return struct.unpack_from("<i", self.data, at)[0]
    def uint(self, at): return struct.unpack_from("<I", self.data, at)[0]
    def short(self, at): return struct.unpack_from("<H", self.data, at)[0]

    def link(self, at):
        """The file is full of pointers relative to their own place."""
        step = self.int(at)
        return at + step if step else 0

    def text(self, at):
        return self.data[at + 2:at + 2 + self.short(at)].decode("utf-8", "replace")


def slots(signature: str) -> int:
    """Places on the stack for the arguments of an interface call, with the object itself."""
    count, at = 1, 1
    while signature[at] != ")":
        count += 2 if signature[at] in "JD" else 1
        while signature[at] == "[":
            at += 1
        if signature[at] == "L":
            at = signature.index(";", at)
        at += 1
    return count


class Pool:
    def __init__(self):
        self.parts, self.index, self.size = [], {}, 1

    def add(self, tag, body):
        key = tag, body
        if key not in self.index:
            self.parts.append(bytes([tag]) + body)
            self.index[key] = self.size
            self.size += 2 if tag in (5, 6) else 1
        return self.index[key]

    def utf(self, raw: bytes): return self.add(1, struct.pack(">H", len(raw)) + raw)
    def cls(self, raw: bytes): return self.add(7, struct.pack(">H", self.utf(raw)))

    def ref(self, tag, owner, name, kind):
        pair = self.add(12, struct.pack(">HH", self.utf(name), self.utf(kind)))
        return self.add(tag, struct.pack(">HH", self.cls(owner), pair))


class Converter:
    def __init__(self, rom, at):
        self.rom, self.at, self.pool, self.low = rom, at, Pool(), {}

    def raw(self, at):
        return self.rom.data[at + 2:at + 2 + self.rom.short(at)]

    def entry(self, k): return self.at + 0x68 + 8 * k
    def class_at(self, k): return self.raw(self.rom.link(self.entry(k)))

    def constant(self, k):
        at = self.entry(k)
        kind = self.rom.uint(at + 4)
        if kind == 1:
            return self.pool.add(8, struct.pack(">H", self.pool.utf(self.raw(self.rom.link(at)))))
        if kind == 2:
            return self.pool.cls(self.class_at(k))
        if kind:
            raise ValueError(f"constant of kind {kind}")
        return self.pool.add(3, struct.pack(">i", self.rom.int(at)))

    def member(self, k, tag):
        at = self.entry(k)
        both = self.rom.link(at + 4)
        name, kind = self.raw(self.rom.link(both)), self.raw(self.rom.link(both + 4))
        return self.pool.ref(tag, self.class_at(self.rom.uint(at)), name, kind), kind.decode("latin1")

    def code(self, start, size, signature):
        """The same instructions in the same places, so that every jump stays right."""
        d, rom, out, here = self.rom.data, self.rom, bytearray(), 0
        big = lambda v: struct.pack(">H", v)  # noqa: E731
        done = False                                         # after a return only filling can follow
        while here < size:
            at = start + here
            op = d[at]
            if done and size - here < 4 and not any(d[at:start + size]):
                out += bytes(size - here)
                break
            done = 0xAC <= op <= 0xB1 or op in (0xBF, 0xA7)
            if op == 0xD7:                                   # aload_0 before getfield
                out += b"\x2a"
            elif op == 0xE7:                                 # invokeinterface: 2 extra bytes in front
                if d[at + 2] != 0xB9:
                    raise ValueError("interface call not understood")
                index, kind = self.member(rom.short(at + 3), 11)
                out += b"\xb9" + big(index) + bytes([slots(kind), 0])
            elif 0xAC <= op <= 0xB1:                         # returns, by number of places
                out.append(RETURNS.get(signature[signature.index(")") + 1], 0xAC))
            elif op == 0x12:
                index = self.constant(d[at + 1])
                if index > 255:
                    raise ValueError("short constant out of reach")
                out += bytes([0x12, index])
            elif op == 0x13:
                out += b"\x13" + big(self.constant(rom.short(at + 1)))
            elif op in (0x14, 0xF9):                         # long, double
                low, high = struct.unpack_from("<II", d, self.wide_at(rom.short(at + 1)))
                out += b"\x14" + big(self.pool.add(5 if op == 0x14 else 6, struct.pack(">II", high, low)))
            elif op == 0x11 or 0x99 <= op <= 0xA8 or op in (0xC6, 0xC7):
                out += bytes([op]) + big(rom.short(at + 1))
            elif 0xB2 <= op <= 0xB8:
                out += bytes([op]) + big(self.member(rom.short(at + 1), 9 if op <= 0xB5 else 10)[0])
            elif op in (0xBB, 0xBD, 0xC0, 0xC1):
                out += bytes([op]) + big(self.pool.cls(self.class_at(rom.short(at + 1))))
            elif op == 0xC5:
                out += b"\xc5" + big(self.pool.cls(self.class_at(rom.short(at + 1)))) + d[at + 3:at + 4]
            elif op == 0x84:
                out += d[at:at + 3]
            elif op in ONE_BYTE_ARG:
                out += d[at:at + 2]
            elif op in WIDE:                                 # 3 bytes and one of filling
                out += bytes([0xC4, WIDE[op]]) + big(rom.short(at + 1))
            elif op == 0xD5:                                 # wide iinc: 5 bytes and one of filling
                out += b"\xc4\x84" + big(rom.short(at + 1)) + big(rom.short(at + 3))
            elif op in (0xC8, 0xC9):
                out += bytes([op]) + struct.pack(">i", rom.int(at + 1))
            elif op in (0xAA, 0xAB):
                table = (at + 4) & ~3
                if (table - at) != ((here + 4) & ~3) - here:
                    raise ValueError("switch is not aligned")
                count = (rom.int(table + 8) - rom.int(table + 4) + 4) if op == 0xAA else 2 + 2 * rom.int(table + 4)
                out += bytes([op]) + bytes(table - at - 1)
                out += struct.pack(f">{count}i", *struct.unpack_from(f"<{count}i", d, table))
            elif op <= 0xC3:
                out.append(op)
            else:
                raise ValueError(f"unknown instruction {op:#x}")
            here = len(out)
        here = len(out)
        if here != size:
            raise ValueError(f"the code has another length: {here}, {size}")
        return bytes(out)

    def wide_at(self, k):
        # 8-byte constants have their own places after the others, with the same numbering
        return self.entry(k)

    def reserve(self):
        """The first 255 constants must stay within reach of the one-byte instruction: they go first."""
        texts = []
        for k in range(1, min(256, self.rom.uint(self.at + 0x38))):
            kind = self.rom.uint(self.entry(k) + 4)
            if kind == 0:
                self.constant(k)
            elif kind == 1:
                raw = self.raw(self.rom.link(self.entry(k)))
                if raw not in dict(texts):
                    texts.append((raw, self.pool.size))
                    self.pool.parts.append(b"")
                    self.pool.size += 1
        for raw, index in texts:
            body = struct.pack(">H", self.pool.utf(raw))
            self.pool.parts[index - 1] = b"\x08" + body     # nothing of 8 bytes has been added yet
            self.pool.index[8, body] = index

    def methods(self):
        rom, at = self.rom, self.rom.link(self.at + 0x20)
        for _ in range(rom.uint(self.at + 0x1C)):
            name, kind = self.raw(rom.link(at)), self.raw(rom.link(at + 4))
            flags = rom.uint(at + 8)
            stack, size = rom.short(at + 12), 4 * rom.short(at + 14)  # in words
            local = rom.data[at + 17] + rom.short(at + 18)
            start, handlers, throws = at + 20, b"", b""
            at = start + size                               # native: argument types instead of code
            if flags & 0x20000:
                catch, thrown = rom.short(at), rom.short(at + 2)
                at += 4
                for _ in range(catch):
                    a, b, c, k = struct.unpack_from("<4I", rom.data, at)
                    handlers += struct.pack(">4H", a, b, c, self.pool.cls(self.class_at(k)) if k else 0)
                    at += 16
                throws = b"".join(struct.pack(">H", self.pool.cls(self.raw(rom.link(at + 4 * k)))) for k in range(thrown))
                at += 4 * thrown
            attributes = []
            if not flags & 0x500:
                body = self.code(start, size, kind.decode("latin1"))
                attributes.append(("Code", struct.pack(">HHI", stack, local, size) + body
                                   + struct.pack(">H", len(handlers) // 8) + handlers + b"\0\0"))
            if throws:
                attributes.append(("Exceptions", struct.pack(">H", len(throws) // 2) + throws))
            yield (struct.pack(">4H", flags & 0xD3F, self.pool.utf(name), self.pool.utf(kind), len(attributes))
                   + b"".join(struct.pack(">HI", self.pool.utf(a.encode()), len(b)) + b for a, b in attributes))

    def fields(self):
        rom, at = self.rom, self.rom.link(self.at + 0x28)
        for _ in range(rom.uint(self.at + 0x24)):
            name, kind, flags = self.raw(rom.link(at)), self.raw(rom.link(at + 4)), rom.uint(at + 8)
            at += 12
            extra = b""
            if flags & 0x400000:                            # a fixed value
                if kind in (b"J", b"D"):
                    low, high = struct.unpack_from("<II", rom.data, at)
                    index = self.pool.add(5 if kind == b"J" else 6, struct.pack(">II", high, low))
                    at += 8
                elif kind == b"Ljava/lang/String;":
                    index = self.constant(rom.uint(at))
                    at += 4
                else:
                    index = self.pool.add(4 if kind == b"F" else 3, struct.pack(">i", rom.int(at)))
                    at += 4
                extra = struct.pack(">HIH", self.pool.utf(b"ConstantValue"), 2, index)
            yield struct.pack(">4H", flags & 0xDF, self.pool.utf(name), self.pool.utf(kind), bool(extra)) + extra

    def convert(self) -> bytes:
        rom, at = self.rom, self.at
        self.reserve()
        this = self.pool.cls(self.raw(rom.link(at + 8)))
        above = self.pool.cls(self.raw(rom.link(at + 12))) if rom.int(at + 12) else 0
        first = rom.link(at + 0x18)
        faces = [self.pool.cls(self.raw(rom.link(first + 4 * k))) for k in range(rom.uint(at + 0x14))]
        fields, methods = list(self.fields()), list(self.methods())
        return (b"\xca\xfe\xba\xbe" + struct.pack(">HHH", 0, VERSION, self.pool.size) + b"".join(self.pool.parts)
                + struct.pack(f">4H{len(faces)}H", rom.uint(at + 16) & 0x631 | 0x20 * (not rom.uint(at + 16) & 0x200),
                              this, above, len(faces), *faces)
                + struct.pack(">H", len(fields)) + b"".join(fields)
                + struct.pack(">H", len(methods)) + b"".join(methods) + b"\0\0")


def main(jxe: Path, out: Path) -> int:
    failed, made = [], 0
    with zipfile.ZipFile(jxe) as source, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as jar:
        rom = Rom(source.read("rom.classes"))
        for name, at in rom.classes.items():
            if name.startswith(SKIP):
                continue
            try:
                jar.writestr(name + ".class", Converter(rom, at).convert())
                made += 1
            except (ValueError, struct.error, IndexError) as problem:
                failed.append(f"{name}: {problem}")
        for name in source.namelist():
            if name != "rom.classes" and ".svn" not in name and not name.endswith("/"):
                jar.writestr(name, source.read(name))
    print(f"{made} classes converted, {len(failed)} not: {out}")
    print("\n".join(failed[:15]))
    return len(failed)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), Path(sys.argv[2]))
