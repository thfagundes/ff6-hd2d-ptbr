"""Adapts the PT-BR Final Fantasy III ROM so FF6 HD-2D treats it like US 1.0.

usage: python adaptar_rom.py <pt-br.smc> <us10.sfc> <jp10.sfc> <output.sfc>

The three inputs are only read. Steps:
 1. drop the 512-byte copier header;
 2. restore the internal name the player requires ("FINAL FANTASY 3");
 3. undo the translation's stray byte replacements in non-text data;
 3b. fix one place-name pointer that skips the first letter;
 3c. empty small-font tile 1, which the shop uses as blank background;
 3d. unterminated "Não" on the save confirmation screen;
 3e. multiplication sign of the esper "x10" learning rate;
 3f. Brazilian Portuguese revision of every text (revisao_texto.py + textos/);
 3g. artwork censored in the US release, from the Japanese ROM (restaurar_jp.py);
 4. store the original UI font in unused space (the player finds tables by hash);
 5. fix the header checksum, then set the last 4 (unused) bytes so the file's
    CRC32 is the one of US 1.0, which is how the player recognises the ROM.
"""
import sys
import zlib

import restaurar_jp
import revisao_texto

US10_CRC = 0xA27F1C7A
PTBR_CRC = 0xFA8235E3
SIZE = 0x400000
TITLE = 0xFFC0
CHECKSUM = 0xFFDC
FONT_SRC = (0x048FC0, 0x0490C0 + 0xB16)   # dialogue font widths + glyphs
FONT_DST = 0x3F0000
FORGE_AT = SIZE - 4

# (file offset, length): map layouts, event data and one world-map tile table
# where the translation replaced 72 73 74 75 -> 07 08 09 0A (or 37 -> 60).
STRAY = [
    (0x0AD487, 4), (0x0B6D70, 4), (0x1B2313, 4), (0x1B9AC9, 4), (0x1BB0EF, 4),
    (0x1CB29F, 4), (0x1CC9C1, 4), (0x1CF4D0, 4), (0x1CF5E6, 4), (0x1DE5F8, 4),
    (0x1DFFB5, 1), (0x2E4991, 1),
]

# Place name 59 pointed one byte late ("ontinente Voador").
NAME_PTR = 0x268400 + 59 * 2

# Small font: shop backgrounds are filled with 4bpp tile 0, i.e. 2bpp tiles 0-1,
# so tile 1 must be blank. The translation drew a letter there, used by a single
# menu string; move that letter to the free tile 0x73.
SMALL_FONT = 0x047FC0
TILE_TEXT = 0x031A81
FREE_TILE = 0x73

# Save confirmation: "Não" overwrote its own terminator and ran into "Este".
# The two "jogo?" strings are identical, so the second one gives up its space.
STR_GAME_1, STR_GAME_2 = 0x03382E, 0x033840
PTR_NO, PTR_GAME_2 = (0x03375F, 0x033767), 0x03376B
NO_TEXT = bytes.fromhex("3d7b8dcfa800")

# Esper details print tile 0xD7 as a multiplication sign, but the translation
# drew an accented letter there; keep the original sign in the free tile 0x75.
TIMES_OPERAND, TIMES_TILE, TIMES_FREE = 0x035B0D, 0xD7, 0x75


def load(path):
    data = open(path, "rb").read()
    return data[512:] if len(data) % 1024 == 512 else data


def crc_suffix(prefix_crc, target):
    """Four bytes that take a CRC32 state from prefix_crc to target."""
    table = []
    for n in range(256):
        for _ in range(8):
            n = (n >> 1) ^ (0xEDB88320 if n & 1 else 0)
        table.append(n)
    by_top = {v >> 24: i for i, v in enumerate(table)}
    state = target ^ 0xFFFFFFFF
    for _ in range(4):
        i = by_top[state >> 24]
        state = ((state ^ table[i]) << 8 | i) & 0xFFFFFFFF
    return (state ^ prefix_crc ^ 0xFFFFFFFF).to_bytes(4, "little")


def finish(rom):
    """Header checksum and CRC suffix depend on each other: iterate on the sum."""
    for suffix_sum in range(4 * 255 + 1):
        base = sum(rom[:CHECKSUM]) + sum(rom[CHECKSUM + 4:FORGE_AT]) + 2 * 255
        total = (base + suffix_sum) & 0xFFFF
        rom[CHECKSUM:CHECKSUM + 4] = (total ^ 0xFFFF).to_bytes(2, "little") + total.to_bytes(2, "little")
        suffix = crc_suffix(zlib.crc32(rom[:FORGE_AT]), US10_CRC)
        if sum(suffix) == suffix_sum:
            rom[FORGE_AT:] = suffix
            return True
    return False


def adapt(pt, us, jp):
    if zlib.crc32(us) != US10_CRC:
        sys.exit("A ROM original precisa ser a Final Fantasy III (USA) 1.0.")
    if zlib.crc32(jp) != restaurar_jp.JP10_CRC:
        sys.exit("A ROM japonesa precisa ser a Final Fantasy VI (Japan) 1.0.")
    if len(pt) != SIZE or zlib.crc32(pt) != PTBR_CRC:
        sys.exit("Esta não é a ROM PT-BR analisada; nada foi gerado.")
    rom = bytearray(pt)
    rom[TITLE:TITLE + 21] = us[TITLE:TITLE + 21]
    for off, n in STRAY:
        rom[off:off + n] = us[off:off + n]
    assert rom[NAME_PTR:NAME_PTR + 2] == b"\x8a\x02"
    rom[NAME_PTR] -= 1
    old, new = SMALL_FONT + 16, SMALL_FONT + FREE_TILE * 16
    assert rom[TILE_TEXT:TILE_TEXT + 3] == b"\x01\x02\x03" and not any(rom[new:new + 16])
    rom[new:new + 16] = rom[old:old + 16]
    rom[old:old + 16] = bytes(16)
    rom[TILE_TEXT] = FREE_TILE
    assert rom[0x033822:0x033827] == NO_TEXT[:5]
    assert rom[STR_GAME_1:STR_GAME_1 + 8] == rom[STR_GAME_2:STR_GAME_2 + 8]
    rom[STR_GAME_2:STR_GAME_2 + 6] = NO_TEXT
    for ptr in PTR_NO:
        assert rom[ptr:ptr + 2] == b"\x22\x38"
        rom[ptr:ptr + 2] = (STR_GAME_2 & 0xFFFF).to_bytes(2, "little")
    assert rom[PTR_GAME_2:PTR_GAME_2 + 2] == b"\x40\x38"
    rom[PTR_GAME_2:PTR_GAME_2 + 2] = (STR_GAME_1 & 0xFFFF).to_bytes(2, "little")
    old, new = SMALL_FONT + TIMES_TILE * 16, SMALL_FONT + TIMES_FREE * 16
    assert rom[TIMES_OPERAND] == TIMES_TILE and not any(rom[new:new + 16])
    rom[new:new + 16] = us[old:old + 16]
    rom[TIMES_OPERAND] = TIMES_FREE
    revisao_texto.apply(rom)
    restaurar_jp.apply(rom, us, jp)
    font = us[slice(*FONT_SRC)]
    if any(rom[FONT_DST:]):
        sys.exit("O espaço reservado no fim da ROM não está vazio.")
    rom[FONT_DST:FONT_DST + len(font)] = font
    # Vary one unused byte until checksum and CRC suffix agree.
    for salt in range(256):
        rom[FORGE_AT - 1] = salt
        if finish(rom):
            break
    else:
        sys.exit("Não foi possível fechar o checksum.")
    assert zlib.crc32(rom) == US10_CRC
    assert sum(rom) & 0xFFFF == int.from_bytes(rom[CHECKSUM + 2:CHECKSUM + 4], "little")
    return bytes(rom)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    out = adapt(load(sys.argv[1]), load(sys.argv[2]), load(sys.argv[3]))
    with open(sys.argv[4], "xb") as f:   # never overwrite an existing file
        f.write(out)
    print("OK:", sys.argv[4], len(out), "bytes, CRC32 %08X" % zlib.crc32(out))
