"""QR codes for student sign-in cards (byte mode, error correction M, versions 1-10).

Written here instead of adding a package: the app is installed offline. The
tests read the codes back with OpenCV's independent decoder.
"""

from __future__ import annotations

from ..domain.errors import ValidationFailed

# Per version, level M: (error-correction codewords per block, [data codewords of each block])
_BLOCKS = {
    1: (10, [16]), 2: (16, [28]), 3: (26, [44]), 4: (18, [32] * 2), 5: (24, [43] * 2),
    6: (16, [27] * 4), 7: (18, [31] * 4), 8: (22, [38] * 2 + [39] * 2), 9: (22, [36] * 3 + [37] * 2),
    10: (26, [43] * 4 + [44]),
}
_ALIGN = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42],
          9: [6, 26, 46], 10: [6, 28, 50]}
_MASKS = (
    lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0, lambda r, c: (r + c) % 3 == 0,
    lambda r, c: (r // 2 + c // 3) % 2 == 0, lambda r, c: r * c % 2 + r * c % 3 == 0,
    lambda r, c: (r * c % 2 + r * c % 3) % 2 == 0, lambda r, c: ((r + c) % 2 + r * c % 3) % 2 == 0,
)

_EXP = [1] * 512
for _i in range(1, 512):
    _v = _EXP[_i - 1] << 1
    _EXP[_i] = _v ^ 0x11D if _v & 0x100 else _v
_LOG = {_EXP[i]: i for i in range(255)}


def qr_matrix(text: str) -> list[str]:
    """Rows of "1" (dark) and "0" (light), without the quiet zone."""
    data = text.encode("utf-8")
    version = next((v for v, (_, blocks) in _BLOCKS.items() if len(data) + (2 if v < 10 else 3) <= sum(blocks)), None)
    if version is None:
        raise ValidationFailed("The text is too long for a QR code")
    codewords = _codewords(data, version)
    size = 17 + 4 * version
    grid, fixed = _patterns(version, size)
    _place(grid, fixed, codewords, size)
    best = min((_masked(grid, fixed, size, version, m) for m in range(8)), key=_penalty)
    return ["".join("1" if x else "0" for x in row) for row in best]


def _codewords(data: bytes, version: int) -> list[int]:
    ec_len, blocks = _BLOCKS[version]
    capacity = sum(blocks) * 8
    bits = "0100" + format(len(data), "016b" if version >= 10 else "08b") + "".join(format(b, "08b") for b in data)
    bits += "0" * min(4, capacity - len(bits))
    bits += "0" * (-len(bits) % 8)
    words = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    pad = (0xEC, 0x11)
    words += [pad[i % 2] for i in range(sum(blocks) - len(words))]
    split, start = [], 0
    for n in blocks:
        split.append(words[start:start + n])
        start += n
    ecc = [_ecc(b, ec_len) for b in split]
    out = [b[i] for i in range(max(blocks)) for b in split if i < len(b)]
    return out + [e[i] for i in range(ec_len) for e in ecc]


def _ecc(block: list[int], length: int) -> list[int]:
    gen = [1]
    for i in range(length):  # multiply by (x + 2^i)
        gen = [a ^ b for a, b in zip([*gen, 0], [0, *(_mul(g, _EXP[i]) for g in gen)], strict=True)]
    rest = block + [0] * length
    for i in range(len(block)):
        factor = rest[i]
        if factor:
            for j, g in enumerate(gen):
                rest[i + j] ^= _mul(g, factor)
    return rest[len(block):]


def _mul(a: int, b: int) -> int:
    return _EXP[_LOG[a] + _LOG[b]] if a and b else 0


def _patterns(version: int, size: int) -> tuple[list[list[bool]], list[list[bool]]]:
    grid = [[False] * size for _ in range(size)]
    fixed = [[False] * size for _ in range(size)]

    def put(r: int, c: int, dark: bool) -> None:
        if 0 <= r < size and 0 <= c < size:
            grid[r][c], fixed[r][c] = dark, True

    for top, left in ((0, 0), (0, size - 7), (size - 7, 0)):
        for r in range(-1, 8):
            for c in range(-1, 8):
                ring = max(abs(r - 3), abs(c - 3))
                put(top + r, left + c, ring in (0, 1, 3))
    for i in range(8, size - 8):
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    centres = _ALIGN[version]
    for r in centres:
        for c in centres:
            if (r, c) not in ((6, 6), (6, size - 7), (size - 7, 6)):
                for dr in range(-2, 3):
                    for dc in range(-2, 3):
                        put(r + dr, c + dc, max(abs(dr), abs(dc)) != 1)
    for i in range(9):  # room for format information
        for r, c in ((8, i), (i, 8)):
            if not fixed[r][c]:
                put(r, c, False)
    for i in range(8):
        put(8, size - 1 - i, False)
        put(size - 1 - i, 8, False)
    put(size - 8, 8, True)
    if version >= 7:
        bits = _bch(version, 0x1F25, 12)
        for i in range(18):
            dark = bool(bits >> i & 1)
            put(i // 3, size - 11 + i % 3, dark)
            put(size - 11 + i % 3, i // 3, dark)
    return grid, fixed


def _bch(value: int, poly: int, extra: int) -> int:
    rest = value << extra
    while rest.bit_length() > extra:
        rest ^= poly << (rest.bit_length() - extra - 1)
    return value << extra | rest


def _place(grid: list[list[bool]], fixed: list[list[bool]], words: list[int], size: int) -> None:
    bits = iter("".join(format(w, "08b") for w in words))
    col, up = size - 1, True
    while col > 0:
        if col == 6:
            col -= 1
        for r in (range(size - 1, -1, -1) if up else range(size)):
            for c in (col, col - 1):
                if not fixed[r][c]:
                    grid[r][c] = next(bits, "0") == "1"
        col, up = col - 2, not up


def _masked(grid, fixed, size: int, version: int, mask: int) -> list[list[bool]]:
    out = [[grid[r][c] ^ (not fixed[r][c] and _MASKS[mask](r, c)) for c in range(size)] for r in range(size)]
    info = _bch(mask, 0x537, 10) ^ 0x5412  # level M is 00
    for i in range(15):
        dark = bool(info >> i & 1)
        # around the top-left finder, then split between the other two
        r, c = (i, 8) if i < 6 else (i + 1, 8) if i < 8 else (8, 7) if i == 8 else (8, 14 - i)
        out[r][c] = dark
        r, c = (8, size - 1 - i) if i < 8 else (size - 15 + i, 8)
        out[r][c] = dark
    out[size - 8][8] = True
    return out


def _penalty(grid: list[list[bool]]) -> int:
    size, score = len(grid), 0
    for lines in (grid, [list(col) for col in zip(*grid, strict=True)]):
        for line in lines:
            text = "".join("1" if x else "0" for x in line)
            run = 1
            for a, b in zip(text, text[1:] + "x", strict=True):
                if a == b:
                    run += 1
                else:
                    score += run - 2 if run >= 5 else 0
                    run = 1
            score += 40 * sum(text.startswith(p, i) for p in ("10111010000", "00001011101") for i in range(size - 10))
    for r in range(size - 1):
        for c in range(size - 1):
            score += 3 * (grid[r][c] == grid[r][c + 1] == grid[r + 1][c] == grid[r + 1][c + 1])
    dark = sum(map(sum, grid)) * 100 / size**2
    return score + int(abs(dark - 50) // 5) * 10
