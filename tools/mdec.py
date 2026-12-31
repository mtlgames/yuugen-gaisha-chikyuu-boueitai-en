"""MOVIE.STR frames (PS1 MDEC, bitstream version 3): decode to planes, and put changed blocks back beside the original code
of the rest. The changed stretches of a frame together take exactly the bits they had, so the frame keeps its size and its
sectors, and the patch carries only what changed."""
from functools import cache
from struct import pack_into, unpack_from

import numpy as np

SECTOR, HEAD, BODY = 2336, 8, 2016  # a sector: subheader, 32 bytes of frame header, bitstream
COLS, ROWS = 20, 15                 # macroblocks, stored column by column; blocks Cr, Cb, Y1..Y4
ESCAPE = 22                         # bits of a code that spells out run and level

QUANT = np.array([
    2, 16, 19, 22, 26, 27, 29, 34, 16, 16, 22, 24, 27, 29, 34, 37, 19, 22, 26, 27, 29, 34, 34, 38, 22, 22, 26, 27, 29, 34, 37, 40,
    22, 26, 27, 29, 32, 35, 40, 48, 26, 27, 29, 32, 35, 40, 48, 58, 26, 27, 29, 34, 38, 46, 56, 69, 27, 29, 35, 38, 46, 56, 69, 83])
ZIGZAG = np.array(sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8)))
DCT = np.array([[np.sqrt((1 if u == 0 else 2) / 8) * np.cos((2 * x + 1) * u * np.pi / 16) for x in range(8)] for u in range(8)])

# MPEG-1 table B.14 without the sign bit: for each run, "code:length" of level 1, 2, ..
AC = """3:2 4:4 5:5 6:7 26:8 21:8 a:10 1d:12 18:12 13:12 10:12 1a:13 19:13 18:13 17:13 1f:14 1e:14 1d:14 1c:14 1b:14 1a:14 19:14 18:14 17:14 16:14 15:14 14:14 13:14 12:14 11:14 10:14 18:15 17:15 16:15 15:15 14:15 13:15 12:15 11:15 10:15
3:3 6:6 25:8 c:10 1b:12 16:13 15:13 1f:15 1e:15 1d:15 1c:15 1b:15 1a:15 19:15 13:16 12:16 11:16 10:16
5:4 4:7 b:10 14:12 14:13
7:5 24:8 1c:12 13:13
6:5 f:10 12:12
7:6 9:10 12:13
5:6 1e:12 14:16
4:6 15:12
7:7 11:12
5:7 11:13
27:8 10:13
23:8 1a:16
22:8 19:16
20:8 18:16
e:10 17:16
d:10 16:16
8:10 15:16
1f:12
1a:12
19:12
17:12
16:12
1f:13
1e:13
1d:13
1c:13
1b:13
1f:16
1e:16
1d:16
1c:16
1b:16"""
CODES = {(run, sign * level): format(int(code, 16) << 1 | (sign < 0), f"0{int(size) + 1}b")
         for run, line in enumerate(AC.splitlines())
         for level, (code, size) in enumerate((c.split(":") for c in line.split()), 1) for sign in (1, -1)}
DC = {"c": ["00", "01", "10", "110", "1110", "11110", "111110", "1111110", "11111110"],
      "y": ["100", "00", "01", "101", "110", "1110", "11110", "111110", "1111110"]}


@cache
def lookup():
    """17 bits -> (length, run, level): level None ends the block, run None is an escape."""
    out = [None] * (1 << 17)
    for key, code in [*CODES.items(), ((0, None), "10"), ((None, 0), "000001")]:
        first = int(code, 2) << 17 - len(code)
        out[first:first + (1 << 17 - len(code))] = [(len(code), *key)] * (1 << 17 - len(code))
    return out


@cache
def dc_lookup(kind):
    """17 bits -> (length, difference)."""
    out = [None] * (1 << 17)
    for size, prefix in enumerate(DC[kind]):
        for value in range(1 << size):
            code = prefix + (format(value, f"0{size}b") if size else "")
            first = int(code, 2) << 17 - len(code)
            diff = value if not size or value >> size - 1 else value - (1 << size) + 1
            out[first:first + (1 << 17 - len(code))] = [(len(code), diff)] * (1 << 17 - len(code))
    return out


def dc_code(kind, diff):
    size = abs(diff).bit_length()
    return DC[kind][size] + (format(diff if diff > 0 else diff + (1 << size) - 1, f"0{size}b") if size else "")


def ac_code(run, level, long=False):
    return (None if long else CODES.get((run, level))) or f"000001{run:06b}{level & 1023:010b}"


class Frame:
    """One frame's bitstream. `blocks`: [dc, [(run, level), ..]] in stream order; `starts`: the bit each begins at."""

    def __init__(self, raw):
        self.raw = raw
        self.count, magic, self.scale, version = unpack_from("<4H", raw)
        if (magic, version) != (0x3800, 3):
            raise ValueError(f"not a version 3 frame: {magic:#x} {version}")
        body = np.frombuffer(raw, "<u2", (len(raw) - 8) // 2, 8)
        self.bits = np.unpackbits(body.astype(">u2").view(np.uint8))
        padded = np.r_[self.bits, np.zeros(32, np.uint8)].astype(np.int64)
        window = sum(padded[i:i + len(self.bits)] << 16 - i for i in range(17)).tolist()
        self.blocks, self.starts, at = [], [], 0
        table, last = lookup(), [0, 0, 0]
        for n in range(COLS * ROWS * 6):
            plane = min(n % 6, 2)
            self.starts.append(at)
            size, diff = dc_lookup("y" if plane == 2 else "c")[window[at]]
            at += size
            last[plane] += diff
            codes = []
            while True:
                size, run, level = table[window[at]]
                at += size
                if level is None:
                    break
                if run is None:
                    run, level = window[at] >> 11, window[at + 6] >> 7
                    level -= (level & 512) * 2
                    at += 16
                codes.append((run, level))
            self.blocks.append([last[plane], codes])
        self.starts.append(at)

    def levels(self, n):
        """Block n in zigzag order."""
        dc, codes = self.blocks[n]
        out, k = [dc * 4] + [0] * 63, 0
        for run, level in codes:
            k += run + 1
            out[k] = level
        return out

    def planes(self):
        """Y (240, 320), Cb and Cr (120, 160), not rounded."""
        levels = np.array([self.levels(n) for n in range(len(self.blocks))])
        coefs = np.zeros_like(levels)
        coefs[:, ZIGZAG] = levels
        weight = QUANT * self.scale / 8
        weight[0] = QUANT[0]
        pixels = DCT.T @ (coefs * weight).reshape(-1, 8, 8) @ DCT + 128
        grid = pixels.reshape(COLS, ROWS, 6, 8, 8)
        chroma = [grid[:, :, i].transpose(1, 2, 0, 3).reshape(ROWS * 8, COLS * 8) for i in (1, 0)]
        luma = np.block([[grid[:, :, 2], grid[:, :, 3]], [grid[:, :, 4], grid[:, :, 5]]])
        return luma.transpose(1, 2, 0, 3).reshape(ROWS * 16, COLS * 16), *chroma

    def replace(self, old, new):
        """The bitstream with the blocks that differ between two sets of planes coded again."""
        def split(planes):
            y, cb, cr = planes
            out = np.empty((COLS * ROWS, 6, 8, 8))
            for i, c in ((0, cr), (1, cb)):
                out[:, i] = c.reshape(ROWS, 8, COLS, 8).transpose(2, 0, 1, 3).reshape(-1, 8, 8)
            for i in range(4):
                part = y.reshape(ROWS, 16, COLS, 16)[:, i // 2 * 8:i // 2 * 8 + 8, :, i % 2 * 8:i % 2 * 8 + 8]
                out[:, 2 + i] = part.transpose(2, 0, 1, 3).reshape(-1, 8, 8)
            return out.reshape(-1, 8, 8)
        before, after = split(old), split(new)
        changed = np.flatnonzero(np.abs(before - after).max((1, 2)) > .01)
        if not len(changed):
            return self.raw
        weight = QUANT * self.scale / 8
        wanted = {}
        for n in changed.tolist():
            coefs = (DCT @ (after[n] - 128) @ DCT.T).reshape(64)
            wanted[n] = int(np.clip(round(coefs[0] / 8), -128, 127)), (coefs / weight)[ZIGZAG]
        blocks = [list(b) for b in self.blocks]
        for n, (dc, _) in wanted.items():
            blocks[n][0] = dc
        # the DC is stored as the step from the last block of the same plane, so the one after a changed block is coded again
        near = sorted({m for n in wanted for m in (n, n + (6 if n % 6 < 2 else 3 if n % 6 == 5 else 1)) if m < len(blocks)})
        runs = []
        for n in near:
            if runs and n - runs[-1][1] < 12:
                runs[-1][1] = n + 1
            else:
                runs.append([n, n + 1])
        # letters where there was little before need the bits of richer stretches. What lies between moves by whole words,
        # so its bytes stay the same and a patch copies them.
        have = [self.starts[b] - self.starts[a] for a, b in runs]
        for faint in np.r_[.5:3:.1]:
            lack = [-((h - self.code(blocks, wanted, a, b, faint)[2]) // 16) for h, (a, b) in zip(have, runs)]
            if sum(lack) <= 0:
                break
        for i in range(len(runs)):
            for j in sorted(range(len(runs)), key=lambda j: abs(i - j)):
                if lack[i] > 0 > lack[j]:
                    words = min(lack[i], -lack[j])
                    lack[i], lack[j] = lack[i] - words, lack[j] + words
                    have[i], have[j] = have[i] + words * 16, have[j] - words * 16
        parts, at = [], 0
        for (a, b), size in zip(runs, have):
            parts += [self.bits[at:self.starts[a]],
                      np.frombuffer(self.fit(blocks, wanted, a, b, size).encode(), np.uint8) - 48]
            at = self.starts[b]
        bits = np.concatenate([*parts, self.bits[at:]])
        out = bytearray(self.raw)
        body = np.packbits(bits).view(">u2").astype("<u2").tobytes()
        out[8:8 + len(body)] = body
        # words the MDEC reads: a head and an end mark for each block, one halfword for each code, in packets of 32 words
        pack_into("<H", out, 0, packets(blocks))
        return bytes(out)

    def code(self, blocks, wanted, a, b, faint, spread=False):
        """({block: AC codes}, {block: DC code}, bits) of blocks a..b without the detail under `faint` quantizer steps."""
        codes, heads, total = {}, {}, 0
        for n in range(a, b):
            if n in wanted or spread:
                x = wanted[n][1] if n in wanted else self.levels(n)
                levels = np.where(np.abs(x) < faint, 0, np.clip(np.rint(x), -511, 511)).astype(int)
                at = [0, *(np.flatnonzero(levels[1:]) + 1).tolist()]
                codes[n] = [(q - p - 1, int(levels[q])) for p, q in zip(at, at[1:])]
            else:
                codes[n] = list(self.blocks[n][1])
            plane = min(n % 6, 2)
            last = n - 6 if plane < 2 else n - 3 if n % 6 == 2 else n - 1  # Y1 follows Y4 of the macroblock before
            heads[n] = dc_code("y" if plane == 2 else "c", blocks[n][0] - (blocks[last][0] if last >= 0 else 0))
            total += len(heads[n]) + 2 + sum(len(ac_code(*c)) for c in codes[n])
        return codes, heads, total

    def fit(self, blocks, wanted, a, b, size):
        """Blocks a..b as exactly `size` bits. Drops the faintest detail when too long; when too short, spells codes out
        (same value, more bits) and adds codes of level 0, which decode to nothing."""
        # the blocks nobody touched stay as they are, unless the changed ones alone would have to lose too much
        for faint, spread in [(f, False) for f in np.r_[.5:3:.1]] + [(f, True) for f in np.r_[1.1:4:.5, 4:40:1, 40:1000:20]]:
            codes, heads, total = self.code(blocks, wanted, a, b, faint, spread)
            room, added = size - total, None
            # flat blocks have no codes to spell out: a slope of one step in a few of them (3 or 4 bits) makes up the odd bits
            for k, flat in enumerate([None, *[n for n in codes if n in wanted and not codes[n]][:21]]):
                if flat is not None:
                    codes[flat], room = [(k % 2, 1)], room - 3 - k % 2
                if room < 0:
                    break
                spare = [(n, i, ESCAPE - len(ac_code(*c))) for n in codes for i, c in enumerate(codes[n]) if c in CODES]
                ways = {0: ()}  # bits added -> which codes to spell out
                for j, (_, _, gain) in enumerate(spare[:60]):
                    for had, picks in list(ways.items()):
                        if had + gain <= min(room, 200) and had + gain not in ways:
                            ways[had + gain] = (*picks, j)
                added = min((w for w in ways if (room - w) % ESCAPE == 0), default=None)
                if added is not None:
                    break
            if added is None:
                continue
            long = {spare[j][:2] for j in ways[added]}
            empty = (room - added) // ESCAPE
            text = []
            for n in range(a, b):
                free = min(empty, 63 - sum(run + 1 for run, _ in codes[n]))
                empty -= free
                text += [heads[n], *(ac_code(*c, (n, i) in long) for i, c in enumerate(codes[n])), ac_code(0, 0) * free, "10"]
                codes[n] += [(0, 0)] * free
            if empty:
                continue
            for n in codes:
                blocks[n][1] = codes[n]
            return "".join(text)
        raise ValueError(f"blocks {a}-{b} don't fit {size} bits")


def packets(blocks):
    halves = sum(2 + len(codes) for _, codes in blocks)
    return -(-halves // 64) * 32


def sectors(data, first, last):
    """{frame number: offsets of its sectors, in order} for the sectors first..last-1 of MOVIE.STR."""
    out = {}
    for at in range(first * SECTOR, last * SECTOR, SECTOR):
        magic, chunk, count, number = unpack_from("<I2HI", data, at + HEAD)
        if magic == 0x80010160:
            out.setdefault(number, [None] * count)[chunk] = at
    return out


def load(data, offsets):
    size = unpack_from("<I", data, offsets[0] + HEAD + 12)[0]
    return b"".join(data[at + HEAD + 32:at + HEAD + 32 + BODY] for at in offsets)[:size]


def store(data, offsets, raw):
    """Write the sectors that change. mkpsxiso makes their checksums."""
    for i, at in enumerate(offsets):
        part = raw[i * BODY:(i + 1) * BODY]
        for start, new in ((at + HEAD + 20, raw[:8]), (at + HEAD + 32, part)):  # the frame header repeats the bitstream's
            if data[start:start + len(new)] != new:
                data[start:start + len(new)] = new
