"""TopStar1 LZO1X decoder.

This follows the game's decompressor instruction by instruction, so conversion
does not need Client.exe.
"""
from __future__ import annotations


def decompress(src: bytes) -> bytes:
    src = bytes(src)
    size = len(src)
    if size == 0:
        return b""
    ip = 0
    out = bytearray()

    def copy_literals(count: int) -> None:
        nonlocal ip
        end = ip + count
        if count < 0 or end > size:
            raise ValueError("truncated LZO literal run")
        out.extend(src[ip:end])
        ip = end

    def copy_match(distance: int, count: int) -> None:
        if distance <= 0 or distance > len(out) or count < 0:
            raise ValueError(
                f"invalid LZO back-reference: distance={distance}, "
                f"out={len(out)}, count={count}"
            )
        start = len(out) - distance
        for offset in range(count):
            out.append(out[start + offset])

    def finish(extra: int) -> str:
        nonlocal ip
        if extra == 0:
            return "top"
        copy_literals(extra)
        return "opcode"

    first = src[0]
    if first > 17:
        ip = 1
        run = first - 17
        copy_literals(run)
        state = "lit" if run >= 4 else "opcode"
    else:
        state = "top"

    opcode = 0
    while True:
        if state == "top":
            if ip >= size:
                raise ValueError("truncated LZO instruction")
            opcode = src[ip]
            ip += 1
            if opcode < 16:
                run = opcode
                if run == 0:
                    while ip < size and src[ip] == 0:
                        run += 255
                        ip += 1
                    if ip >= size:
                        raise ValueError("truncated LZO literal length")
                    run += 15 + src[ip]
                    ip += 1
                copy_literals(run + 3)
                state = "lit"
                continue
            state = "match"

        if state == "lit":
            if ip >= size:
                raise ValueError("truncated LZO instruction")
            opcode = src[ip]
            ip += 1
            if opcode >= 16:
                state = "match"
            else:
                if ip >= size:
                    raise ValueError("truncated LZO match")
                distance = 0x801 + (opcode >> 2) + (src[ip] << 2)
                ip += 1
                copy_match(distance, 3)
                state = finish(opcode & 3)
                continue

        if state == "opcode":
            if ip >= size:
                raise ValueError("truncated LZO instruction")
            opcode = src[ip]
            ip += 1
            state = "match"

        if state != "match":
            raise RuntimeError(f"bad LZO state {state}")

        if opcode >= 64:
            if ip >= size:
                raise ValueError("truncated LZO match")
            distance = 1 + ((opcode >> 2) & 7) + (src[ip] << 3)
            ip += 1
            copy_match(distance, (opcode >> 5) + 1)
            state = finish(opcode & 3)
            continue
        if opcode >= 32:
            length = opcode & 31
            if length == 0:
                while ip < size and src[ip] == 0:
                    length += 255
                    ip += 1
                if ip >= size:
                    raise ValueError("truncated LZO match length")
                length += 31 + src[ip]
                ip += 1
            if ip + 2 > size:
                raise ValueError("truncated LZO match offset")
            extra = src[ip] & 3
            distance = 1 + (int.from_bytes(src[ip:ip + 2], "little") >> 2)
            ip += 2
            copy_match(distance, length + 2)
            state = finish(extra)
            continue
        if opcode >= 16:
            length = opcode & 7
            distance = (opcode & 8) << 11
            if length == 0:
                while ip < size and src[ip] == 0:
                    length += 255
                    ip += 1
                if ip >= size:
                    raise ValueError("truncated LZO match length")
                length += 7 + src[ip]
                ip += 1
            if ip + 2 > size:
                raise ValueError("truncated LZO match offset")
            extra = src[ip] & 3
            distance += int.from_bytes(src[ip:ip + 2], "little") >> 2
            ip += 2
            if distance == 0:
                if ip != size:
                    raise ValueError("LZO end marker before end of input")
                return bytes(out)
            copy_match(distance + 0x4000, length + 2)
            state = finish(extra)
            continue
        if ip >= size:
            raise ValueError("truncated LZO match")
        distance = 1 + (opcode >> 2) + (src[ip] << 2)
        ip += 1
        copy_match(distance, 2)
        state = finish(opcode & 3)
