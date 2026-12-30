"""Brazilian Portuguese revision of the translation's texts.

apply(rom) edits the PT ROM in place:
 - redraws spare font tiles as the accented letters the translation lacked;
 - rewrites every dialogue (textos/dialogos.json) and place name, with a new
   two-letter compression table built for Portuguese;
 - rewrites battle text, item/spell/monster names, descriptions and menus.
"""
import json
import os
import re
from collections import Counter

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "textos")

# ---- fonts -----------------------------------------------------------------
BIG, BIG_W = 0x0490C0, 0x048FC0          # 22 bytes per glyph, 11 rows
SMALL = 0x047FC0                         # 8x8, 2 bits per pixel
BIG_NEW = {"à": 0x6A, "â": 0x6D, "ú": 0x75, "Ã": 0x76}      # 0x78 up: item icons
# Names are drawn with either font, always as (code) and (code - 0x60), so
# these letters use codes blank in both (0xEE is out: battle windows fill with it).
SMALL_NEW = {"ú": 0xEB, "â": 0xEC, "Á": 0xED, "õ": 0xEF, "à": 0xFB, "Â": 0xFC, "Ó": 0xFD}

BIG_CH = dict(zip(range(0x20, 0x78), "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
                  "0123456789!?/:”'-.,…áé+íó%çãê♪ô“õ\0\0É"))
BIG_CH[0x7F] = " "
BIG_BACK = {v: k for k, v in BIG_CH.items() if v not in "+%\0"} | BIG_NEW
NAMES = {n: i + 2 for i, n in enumerate(
    "TERRA LOCKE CYAN SHADOW EDGAR SABIN CELES STRAGO RELM SETZER MOG GAU GOGO UMARO".split())}

SMALL_CH = {**{0x80 + i: chr(65 + i) for i in range(26)}, **{0x9A + i: chr(97 + i) for i in range(26)},
            **{0xB4 + i: str(i) for i in range(10)}, 0xFF: "_", 0xD0: "ê", 0xD2: "ô", 0xD3: "“", 0xD7: "É",
            **dict(zip(range(0xBE, 0xD0), "!?/:”'-.,…áé+íó%çã"))}
SMALL_BACK = {v: k for k, v in SMALL_CH.items()} | SMALL_NEW | {" ": 0xFF}


def draw_fonts(rom):
    def big(c):
        o = BIG + (BIG_BACK[c] - 0x20) * 22
        return [rom[o + y * 2:o + y * 2 + 2] for y in range(11)]

    def row(bits):
        return int(bits.ljust(16, "0"), 2).to_bytes(2, "little")
    none = bytes(2)
    acute, circ, tilde = big("á")[:3], big("ê")[:3], big("ã")[:3]
    grave = [row("000001100000"), row("000000110000"), none]
    caps = lambda c: [big(c)[y] for y in (1, 2, 4, 5, 6, 8)] + [none, none]
    new = {"à": grave + big("á")[3:], "â": circ + big("á")[3:], "ú": acute + big("u")[3:],
           "Ã": tilde + caps("A"), "Á": acute + caps("A"), "Â": circ + caps("A"),
           "Ó": acute + caps("O"), "õ": big("õ")}
    for c, rows in new.items():
        for g in {BIG_NEW.get(c), SMALL_NEW.get(c, 0x60) - 0x60} - {None, 0}:
            o = BIG + (g - 0x20) * 22
            rom[o:o + 22] = b"".join(rows)
            rom[BIG_W + g] = 8

    def small(c):
        o = SMALL + SMALL_BACK[c] * 16
        return [bytes(rom[o + y * 2:o + y * 2 + 2]) for y in range(8)]

    def srow(s):
        v = [".#o@".index(x) for x in s]
        return bytes([int("".join(str(x & 1) for x in v), 2), int("".join(str(x >> 1) for x in v), 2)])
    a, o_, u = small("á"), small("ô"), small("u")
    cap_a = [small("A")[y] for y in (0, 1, 4, 5, 6, 7)]
    cap = lambda c: [small(c)[y] for y in (0, 1, 2, 5, 6, 7)]
    at = [srow("...@@@#."), srow("..@@##..")]
    gt = [srow(".@@@#..."), srow("..@@@#..")]
    ct = [srow("..@@#..."), srow(".@##@#..")]
    tt = [srow(".@@#@#.."), srow(".@#@@#..")]
    new = {"ú": small("ó")[:2] + u[1:5] + u[6:], "õ": tt + o_[2:], "à": gt + a[2:], "â": o_[:2] + a[2:],
           "Á": at + cap_a, "Â": ct + cap_a, "Ó": at + cap("O")}
    for c, rows in new.items():
        o = SMALL + SMALL_NEW[c] * 16
        assert not any(rom[o:o + 16]), c
        rom[o:o + 16] = b"".join(rows)
    # These names were drawn words, which the battle banner cannot show.
    for base, size, skip, names in ((0x26F567, 7, 1, {36: "Reflet", 44: "Anular"}),
                                    (0x26F6E1, 8, 0, {5: "Catoblep", 10: "Valigarm", 14: "Alexandr", 23: "Unicórn."})):
        for i, name in names.items():
            o = base + i * size + skip
            assert min(rom[o:o + size - skip]) < 0x80 and len(name) == size - skip, name
            rom[o:o + size - skip] = bytes(SMALL_BACK[c] for c in name)


# ---- dialogue --------------------------------------------------------------
DTE, PTR = 0x00DFA0, 0x0CE600
BANK_D, BANK_E, TEXT_END = 0x0D0000, 0x0E0000, 0x0EF100
COUNT, POINTERS = 3084, 3327
# The translation replaced the bank lookup: a table of (first id past it, bank).
BANK_TABLE = 0x00DF80
TITLE_PTR, TITLES, TITLES_END, TITLE_COUNT = 0x268400, 0x0EF100, 0x0EF600, 73


def tokens(text):
    out = []
    for m in re.finditer(r"\{([^}]*)\}|(.)", text, re.S):
        k, c = m.groups()
        if k is None:
            out.append(1 if c == "\n" else BIG_BACK[c])
        elif k in NAMES:
            out.append(NAMES[k])
        else:                              # command, with its argument protected
            v = [int(x, 16) for x in k.split(":")]
            out.append(v[0])
            if len(v) > 1:
                out.append(v[1] | 0x100)
    return out


def best_pairs(texts):
    """Greedy choice of the 128 letter pairs that save the most bytes."""
    texts, table = [list(t) for t in texts], []
    while len(table) < 128:
        n = Counter()
        for t in texts:
            last = -1
            for i in range(len(t) - 1):
                p = (t[i], t[i + 1])
                if 0x20 <= p[0] < 0x80 and 0x20 <= p[1] < 0x80 and not (p[0] == p[1] and last == i - 1 and t[i - 1] == p[0]):
                    n[p] += 1
                    last = i
        pair = max(n, key=lambda p: (n[p], p))
        code = 0x200 + len(table)
        table.append(pair)
        texts = [squeeze(t, pair, code) for t in texts]
    return table


def squeeze(t, pair, code):
    out, i = [], 0
    while i < len(t):
        if i + 1 < len(t) and t[i] == pair[0] and t[i + 1] == pair[1]:
            out.append(code)
            i += 2
        else:
            out.append(t[i])
            i += 1
    return out


def pack(t, table):
    """Shortest encoding of one text."""
    code = {p: 0x80 + i for i, p in enumerate(table)}
    n = len(t)
    cost = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        cost[i] = 1 + min(cost[i + 1], cost[i + 2] if i + 1 < n and (t[i], t[i + 1]) in code else 1 << 30)
    out, i = bytearray(), 0
    while i < n:
        if i + 1 < n and (t[i], t[i + 1]) in code and cost[i + 2] < cost[i + 1]:
            out.append(code[t[i], t[i + 1]])
            i += 2
        else:
            out.append(t[i] & 0xFF)
            i += 1
    return bytes(out) + b"\0"


def write_dialogue(rom):
    data = json.load(open(os.path.join(HERE, "dialogos.json"), encoding="utf-8"))
    texts, titles = data["dialogos"], data["lugares"]
    assert len(texts) == COUNT and len(titles) == TITLE_COUNT
    tok = {t: tokens(t) for t in texts + titles}
    table = best_pairs([tok[t] for t in dict.fromkeys(texts + titles)])
    rom[DTE:DTE + 256] = bytes(c for p in table for c in p)
    raw = {t: pack(tok[t], table) for t in tok}
    rom[BANK_D:TEXT_END] = b"\xFF" * (TEXT_END - BANK_D)
    pos, where, switch, ptrs = BANK_D, {}, None, []
    for i, t in enumerate(texts):
        if switch is None and t not in where and pos + len(raw[t]) > BANK_E:
            switch, pos, where = i, BANK_E, {}
        if t not in where:
            where[t] = pos
            rom[pos:pos + len(raw[t])] = raw[t]
            pos += len(raw[t])
        ptrs.append(where[t] & 0xFFFF)
    assert switch is not None and pos <= TEXT_END, hex(pos)
    ptrs += [(pos - 1) & 0xFFFF] * (POINTERS - COUNT)          # unused: empty text
    rom[PTR:PTR + 2 + 2 * POINTERS] = b"".join(v.to_bytes(2, "little") for v in [switch] + ptrs)
    assert rom[BANK_TABLE:BANK_TABLE + 6] == bytes.fromhex("4706cde50cce")
    rom[BANK_TABLE:BANK_TABLE + 2] = switch.to_bytes(2, "little")
    rom[BANK_TABLE + 3:BANK_TABLE + 5] = POINTERS.to_bytes(2, "little")
    p = TITLES
    for i, t in enumerate(titles):
        rom[TITLE_PTR + 2 * i:TITLE_PTR + 2 * i + 2] = (p - TITLES).to_bytes(2, "little")
        rom[p:p + len(raw[t])] = raw[t]
        p += len(raw[t])
    assert p <= TITLES_END
    return {"troca de banco": switch, "livres": TEXT_END - pos}


# ---- battle text and menus -------------------------------------------------
# Battle dialogue is drawn with the big font: code - 0x60 is the glyph.
DLG_BACK = SMALL_BACK | {"Ã": BIG_NEW["Ã"] + 0x60}


def small_bytes(t, chars=SMALL_BACK):
    out = bytearray()
    for m in re.finditer(r"<([0-9A-F]{2})>|\{(.)\}|(.)", t, re.S):
        h, n, c = m.groups()
        if h:
            out.append(int(h, 16))
        elif n:
            out += bytes([2, int(n, 16)])
        else:
            out.append({"|": 1, "^": 7, "~": 5}.get(c) or chars[c])
    return bytes(out)


def sections(name):
    sec, out = None, {}
    for line in open(os.path.join(HERE, name), encoding="utf-8").read().split("\n"):
        if not line or line[0] == "#":
            continue
        if re.fullmatch(r"\[.*\]", line):
            sec = out.setdefault(line[1:-1], [])
        else:
            sec.append(line)
    return out


def write_battle(rom):
    sec = sections("batalha.txt")
    for name, ptr, bank, start, end in (("monstros", 0x0FDFE0, 0x0F0000, 0x0FE1E0, 0x0FF450),
                                        ("batalha", 0x10D000, 0x100000, 0x10D200, 0x10FD00)):
        new = {int(k): small_bytes(v, DLG_BACK) for k, v in (l.split("=", 1) for l in sec[name])}
        strings = []
        for i in range(256):
            p = q = bank + int.from_bytes(rom[ptr + 2 * i:ptr + 2 * i + 2], "little")
            while rom[q]:
                q += 2 if rom[q] == 2 else 1
            kept = bytes(rom[p:q])             # lines the revision left alone
            for was, now in (("Cefca", "Kefka"), ("Banan", "Banon")):
                kept = kept.replace(small_bytes(was), small_bytes(now))
            strings.append(new.get(i, kept) + b"\0")
        rom[start:end] = b"\xFF" * (end - start)
        where, pos = {}, start
        for i, s in enumerate(strings):
            if s not in where:
                where[s] = pos
                rom[pos:pos + len(s)] = s
                pos += len(s)
            rom[ptr + 2 * i:ptr + 2 * i + 2] = (where[s] & 0xFFFF).to_bytes(2, "little")
        assert pos <= end, (name, hex(pos))


# name: (offset, entry size, entries, icon bytes)
FIXED = {"status": None, "monstros": (0x0FC050, 10, 384, 0), "golpes": (0x0FD0D0, 10, 384, 0),
         "raros": (0x0EFBA0, 13, 20, 0), "itens": (0x12B300, 13, 256, 1),
         "espers": (0x26F6E1, 8, 27, 0),
         "comandos": (0x18CEA0, 7, 32, 0),
         "ataques": (0x26F7B9, 10, 175, 0), "ataques esper": (0x26FE8F, 10, 27, 0), "dancas": (0x26FF9D, 12, 8, 0)}
REGION = {"status": (0x02ADE1, 0x02AF0C), "menus": (0x033700, 0x03C404), "raros desc": (0x0EFCB0, 0x0EFDA0),
          "espers desc": (0x0F3940, 0x0F3BAD), "magias desc": (0x18C9A0, 0x18CE50),
          "mensagens": (0x11F000, 0x11F7A0), "itens desc": (0x2D6400, 0x2D7A70)}


def flat(b):               # 0xFE and 0xFF are both spaces
    return bytes(b).replace(b"\xFE", b"\xFF")


def write_tables(rom):
    problems = []
    for name, lines in sections("menus.txt").items():
        for line in lines:
            old, new = (small_bytes(x) for x in line.split("=>"))
            hits = 0
            if FIXED.get(name):
                base, size, n, icon = FIXED[name]
                w = size - icon
                for o in range(base + icon, base + size * n, size):
                    if flat(rom[o:o + w]) == old.ljust(w, b"\xFF"):
                        if 0xFE in rom[o:o + w]:
                            new = new.replace(b"\xFF", b"\xFE")
                        if len(new) > w:
                            problems.append("longo: " + line)
                            break
                        rom[o:o + w] = new.ljust(w, b"\xFF")
                        hits += 1
            else:
                start, end = REGION[name]
                i = flat(rom[start:end]).find(old)
                i += start if i >= 0 else 0
                while i >= 0:
                    stop = min(x for x in (rom.find(0, i), rom.find(1, i), end) if x >= 0) if name != "status" else (
                        start - 1 + ((i - start + 1) // 10 + 1) * 10)
                    tail = bytes(rom[i + len(old):stop])
                    grow = len(new) - len(old)
                    if grow > len(tail) - len(tail.rstrip(b"\xFF")):
                        problems.append("sem espaço: %s em %X" % (line, i))
                    else:
                        tail = tail[:len(tail) - grow] if grow > 0 else tail + b"\xFF" * -grow
                        put = new.replace(b"\xFF", b"\xFE") if 0xFE in rom[i:i + len(old)] else new
                        rom[i:stop] = put + tail
                        hits += 1
                    k = i + max(len(new), 1)
                    i = flat(rom[k:end]).find(old)
                    i += k if i >= 0 else 0
            if not hits:
                problems.append("não achado: [%s] %s" % (name, line))
    return problems


def write_messages(rom, old, new):
    """Replaces one attack message by a longer one, moving the ones after it."""
    ptr, base, start = 0x11F7A0, 0x110000, 0x11F000
    old, new = small_bytes(old) + b"\0", small_bytes(new) + b"\0"
    i = rom.find(b"\0" + old, start, ptr) + 1
    grow = len(new) - len(old)
    assert i > start and not bytes(rom[ptr - grow:ptr]).strip(b"\xFF")
    rom[start:ptr] = rom[start:i] + new + rom[i + len(old):ptr - grow]
    for k in range(ptr, ptr + 512, 2):
        v = int.from_bytes(rom[k:k + 2], "little")
        if i < base + v < ptr:
            rom[k:k + 2] = (v + grow).to_bytes(2, "little")


# Characters use the names of the US release.
NAME_TABLE = 0x478C0       # 64 x 6 letters; dialogue and menus read from here
US_NAMES = {0: "Terra", 1: "Locke", 5: "Sabin", 7: "Strago", 14: "Banon", 30: "Maduin", 33: "Vicks",
            **{i: "Kefka" for i in range(41, 48)}}


# Battle magic window: "Needed" is drawn from a private set of letters, "N", "e",
# "d". "MP" is in that set twice, so the second copy makes room for "Custo", the
# word of the main menu. The blanks after it are the padding of the numbers.
MP_LETTERS, MP_UNIT, MP_WORD = 0x13FD5, 0x14A42, 0x14A45


def write_mp_window(rom):
    def swap(at, old, new):
        assert rom[at:at + len(new) // 2] == bytes.fromhex(old)
        rom[at:at + len(new) // 2] = bytes.fromhex(new)
    swap(MP_LETTERS, "8c878fc08d9e9d8c8fffff", "8c878fc082aeacada8ffff")   # M H P / C u s t o
    swap(MP_UNIT, "191a", "1214")
    swap(MP_WORD, "ff161717181718", "ff161718191a1c")


def write_names(rom):
    code = lambda t, n: bytes(SMALL_BACK[c] for c in t).ljust(n, b"\xFF")
    for i, name in US_NAMES.items():
        rom[NAME_TABLE + i * 6:NAME_TABLE + i * 6 + 6] = code(name, 6)
    for start, end, old, new, count in ((0xFC050, 0xFD0D0, "Cefca", "Kefka", 3),      # enemies
                                        (0x11F000, 0x11F7A0, "Banan", "Banon", 1),    # battle message
                                        (0x26F6E1, 0x26F7B9, "Madin", "Maduin", 1)):  # esper
        n, o = len(new), code(old, len(new))
        assert rom.count(o, start, end) == count, (old, rom.count(o, start, end))
        rom[start:end] = rom[start:end].replace(o, code(new, n))


def apply(rom):
    draw_fonts(rom)
    info = write_dialogue(rom)
    write_battle(rom)
    write_messages(rom, "No_weakness", "Sem_ponto_fraco")
    info["pendências"] = write_tables(rom)
    write_mp_window(rom)
    write_names(rom)
    assert not info["pendências"], info["pendências"]
    return info
