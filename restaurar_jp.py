"""Brings back the artwork the US release censored, read from the Japanese ROM."""
JP10_CRC = 0x45EF5AC8

MONSTER_PROP, MONSTER_GFX = 0x127000, 0x297000      # 5 bytes per monster
SMALL_STENCIL, LARGE_STENCIL = 0x12A824, 0x12AC24
# Smoking woman, tapir rider, painting, goddess, Siren and Lakshmi.
MONSTERS = (9, 171, 286, 296, 387, 409)
# The US summon animation takes Lakshmi's feet from the first row of the drawing;
# the Japanese ROM keeps these two tiles at the end.
LAKSHMI, FEET_TO, FEET = 409, 2 * 32, 2 * 32
MONSTER_FREE, MONSTER_FREE_END = 0x2CE188, 0x2CE3C0  # after the last monster; natural magic follows

# Pub signs: (US offset, JP offset, bytes). Only the lettered tiles differ.
MAP_GFX_PTR, MAP_GFX = 0x1FDA00, 0x1FDB00
SIGNS = ((7, 119, 119, 2), (10, 226, 227, 2), (43, 193, 193, 2), (45, 233, 233, 4))

# FF6 HD-2D knows the Nikeah sign by its exact pixels and drops the whole board
# otherwise, so that map keeps the US tiles in an unused graphics slot.
MAP_PROP, NIKEAH, SPARE_GFX, SPARE_AT = 0x2D8F00, 169, 82, 0x3D0000

BATTLE_BG_PTR = 0x271650                             # LZSS, 3-byte pointers
FINAL_BATTLE = (63, 64, 66)


def word(b, o):
    return int.from_bytes(b[o:o + 2], "little")


def monster(rom, i):
    """(property offset, graphics offset, size, stencil offset, stencil size)"""
    p = MONSTER_PROP + i * 5
    large = rom[p + 2] & 0x80
    s, n = (LARGE_STENCIL + rom[p + 4] * 32, 32) if large else (SMALL_STENCIL + rom[p + 4] * 8, 8)
    tiles = sum(bin(c).count("1") for c in rom[s:s + n])
    return p, MONSTER_GFX + (word(rom, p) & 0x7FFF) * 8, tiles * (24 if rom[p + 1] & 0x80 else 32), s, n


def unpack(b):
    end, i, out, buf, w = word(b, 0), 2, bytearray(), bytearray(2048), 0x7DE
    while i < end:
        head = b[i]
        i += 1
        for k in range(8):
            if i >= end:
                break
            if head >> k & 1:
                run = [None]
                src = b[i]
                i += 1
            else:
                v = word(b, i)
                i += 2
                run = [(v + q) & 0x7FF for q in range((v >> 11) + 3)]
            for p in run:
                c = src if p is None else buf[p]
                out.append(c)
                buf[w] = c
                w = (w + 1) & 0x7FF
    return bytes(out)


def pack(data):
    """Optimal parse: cheapest mix of literals (9 bits) and matches (17 bits)."""
    n = len(data)
    best = [(0, 0)] * n
    for i in range(n):
        for d in range(1, min(i, 2048 - 34) + 1):
            j = i - d
            if data[j:j + 3] != data[i:i + 3]:
                continue
            k = 3
            while k < 34 and i + k < n and data[j + k] == data[i + k]:
                k += 1
            if k > best[i][0] and i + k <= n:
                best[i] = (k, j)
    cost, take = [0] * (n + 1), [1] * n
    for i in range(n - 1, -1, -1):
        cost[i] = 9 + cost[i + 1]
        for k in range(3, best[i][0] + 1):
            if 17 + cost[i + k] < cost[i]:
                cost[i], take[i] = 17 + cost[i + k], k
    out, i = bytearray(2), 0
    while i < n:
        head, body = 0, bytearray()
        for bit in range(8):
            if i >= n:
                break
            if take[i] == 1:
                head |= 1 << bit
                body.append(data[i])
            else:
                body += (((best[i][1] + 0x7DE) & 0x7FF) | (take[i] - 3) << 11).to_bytes(2, "little")
            i += take[i]
        out += bytes([head]) + body
    out[:2] = len(out).to_bytes(2, "little")
    assert unpack(out) == data
    return bytes(out)


def apply(rom, us, jp):
    for i in MONSTERS:
        p, g, size, s, n = monster(us, i)
        pj, gj, size_j, sj, _ = monster(jp, i)
        assert us[p + 2:p + 5] == jp[pj + 2:pj + 5] and rom[g:g + size] == us[g:g + size]
        if i == LAKSHMI:
            art = jp[gj:gj + size_j]
            assert size_j == size
            rom[g:g + size] = art[:FEET_TO] + art[-FEET:] + art[FEET_TO:-FEET]
            continue
        rom[s:s + n] = jp[sj:sj + n]
        if size_j <= size:
            rom[g:g + size_j] = jp[gj:gj + size_j]
            continue
        # Two more tiles than the US drawing. The one stored just before it moves to
        # the free space, and this one starts that much earlier.
        near = max(monster(us, q)[1] for q in range(416) if monster(us, q)[1] < g)
        room, start = g - near, g + size - size_j
        assert near <= start and MONSTER_FREE + room <= MONSTER_FREE_END
        assert not any(x not in (0, 0xFF) for x in rom[MONSTER_FREE:MONSTER_FREE_END])
        assert rom[near:g] == us[near:g]
        rom[MONSTER_FREE:MONSTER_FREE + room] = us[near:g]
        rom[start:start + size_j] = jp[gj:gj + size_j]
        for q in range(416):                                         # palette swaps too
            for old, new in ((near, MONSTER_FREE), (g, start)):
                if monster(us, q)[1] == old:
                    w = us[MONSTER_PROP + q * 5 + 1] & 0x80
                    v = (new - MONSTER_GFX) // 8 | w << 8
                    rom[MONSTER_PROP + q * 5:MONSTER_PROP + q * 5 + 2] = v.to_bytes(2, "little")
    ptr = lambda b, i: MAP_GFX + int.from_bytes(b[MAP_GFX_PTR + i * 3:][:3], "little")
    for i, tu, tj, n in SIGNS:
        a, b = ptr(us, i) + tu * 32, ptr(jp, i) + tj * 32
        assert rom[a:a + n * 32] == us[a:a + n * 32]
        rom[a:a + n * 32] = jp[b:b + n * 32]
    a, end = ptr(us, 10), ptr(us, 11)
    slot, spare = MAP_GFX_PTR + SPARE_GFX * 3, slice(SPARE_AT, SPARE_AT + end - a)
    prop = MAP_PROP + NIKEAH * 33 + 7                # four 7-bit graphics numbers
    assert rom[slot:slot + 3] == b"\xff" * 3 and not any(rom[spare]) and rom[prop] & 0x7F == 10
    rom[spare] = us[a:end]
    rom[slot:slot + 3] = (SPARE_AT - MAP_GFX).to_bytes(3, "little")
    rom[prop] = rom[prop] & 0x80 | SPARE_GFX
    ptr = lambda b, i: int.from_bytes(b[BATTLE_BG_PTR + i * 3:][:3], "little") - 0xC00000
    for i in FINAL_BATTLE:
        a, b = ptr(us, i), ptr(jp, i)
        room = word(us, a)
        new = jp[b:b + word(jp, b)]
        if len(new) > room:
            new = pack(unpack(new))
        assert len(new) <= room and rom[a:a + room] == us[a:a + room]
        rom[a:a + len(new)] = new
