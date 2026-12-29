"""Insert ID probes into a freshly unpacked Japanese disc."""
from collections import defaultdict
from struct import pack, pack_into, unpack_from
import re
import string

import extract as src
import latin

OUT = src.ROOT / 'work/width'
CTRL = {name: n & 255 for n, name in src.CONTROLS.items()}
TOKEN = re.compile(r'\{(\w+)\}')
ASCII = [bytes(range(32, 64)), bytes(range(64, 96)), bytes(range(96, 127)),
         b'A  B   C  [m01_0000] \xfb!']
ALPHABET = string.digits + string.ascii_uppercase
DATE = b'\xe0\xd000/00 (Mon) - 00/00 (Sun) [99824]\xfe'


def short(n):
    return ALPHABET[n//36]+ALPHABET[n%36]


def visible(raw):
    return ''.join(chr(b) if b < 128 else 'WWWWW' if b == 251 else
                   r'\n' if b in (248, 249, 252, 253) else '' for b in raw)


def sprite_peak(raw):
    """Conservative count including spaces, and a five-letter player name."""
    lines = [0]
    peak = 0
    for b in raw:
        if b == CTRL['page']:
            lines = [0]
        elif b == CTRL['n']:
            lines.append(0)
        elif b == CTRL['wait']:  # moves the cursor back up a row
            lines = lines[:-1] or [0]
        elif b == CTRL['scroll']:
            lines = lines[1:]+[0]
        elif b == CTRL['NAME']:
            lines[-1] += 5
        elif b < 0xd0:
            lines[-1] += 1
        peak = max(peak, sum(lines))
    return peak


def stress(key, width):
    return (f'[{key}] The quick brown fox jumps over the lazy dog.'[:width-1]+'|').encode()


def exclude(r):
    if r.id in latin.GRIDS:
        return 'keyboard'
    if not re.sub(r'\{(?!NAME)\w+\}', '', r.jp).strip():
        return 'spacer'
    if r.file == src.MESS and r.kind == 'mess' and not r.pointers or r.id == 'x9a0c8':
        return 'no-slot'
    if r.id == 'x99bc4':
        return 'name-echo'
    if r.kind == 'save':
        return 'card-header'
    if r.kind == 'tiles':
        return 'tile-heading'
    return ''


def message(r):
    if r.id == 'm01_0000':
        return b'\xfc'.join(ASCII)+b'\xfd'+b'\xfc'.join(
            stress('m01_0000', n) for n in (36, 36, 36, 33))+b'\xff'
    if r.id == 'm01_1245':
        return b'\xd3[m01_1245]\xd0\xfc'+stress('lower', 36)+b'\xfc'+stress('edge', 36)+b'\xfc'+stress('arrow', 33)+b'\xff'
    if r.id == 'm01_1214':
        return stress(r.id, 36)+b'\xfc'+stress('choice', 36)+b'\xfe'
    if r.id == 'm99_0000':
        return b'\xfc'.join(stress(r.id, 36) for _ in range(4))+b'\xfe'
    if r.id == 'm00_1000':
        return b'\xd3'+stress(r.id, 34)+b'\xd0'+(b'\xfc'+stress('database', 34))*3+b'\xfe'
    if r.id == 'x98d98':
        # One full-width line; the rest short, so the 48-byte original slot holds it.
        return b'\xfc'.join(stress(r.id+str(i), n) for i, n in enumerate((16, 9, 9, 9)))+b'\xfe'
    if r.id == 'title':
        return b'\xfc'.join(stress(r.id+str(i), 16) for i in range(4))+b'\xfe'
    if r.id == 'x9917c':
        return stress(r.id, 26)+b'\xff'
    if r.id == 'x99b7c':
        return b'[99b7c] \xd3\xfb\xd0!\xfcName registered.\xff'
    if r.id == 'x99bc4':
        return b'\xfb\xfe'
    if r.id == 'x99824':
        return DATE
    if r.id == 'm20_0500':
        return b'\xfd'+stress(r.id, 30)+(b'\xfc[M20_0500]')*10+b'\xfc\xff'
    if r.id in ('m01_1216', 'm01_1218'):
        return stress(r.id, 28)+(b'\xfc[m01 menu]')*r.jp.count('{n}')+b'\xfe'
    if r.id in ('m20_0000', 'm06_0003', 'm11_0317', 'm01_1416', 'm02_0378'):
        return b'\xd3['+r.id.encode()+b']\xd0\xfc'+stress('edge', 36)+b'\xfc'+stress('name', 30)+b'\xfb\xfc'+stress('arrow', 33)+b'\xff'
    if r.id == 'm06_0026':
        return stress(r.id, 28)+b'\xff'
    if r.id in ('m06_0034', 'm06_0035', 'm06_0036'):
        return b'\xd3['+r.id.encode()+b']\xd0\xfc'+stress('stacked', 28)+b'\xff'
    raw = bytearray()
    line = False
    compact = r.id[1:] if r.file == src.EXE else r.id
    if r.id in ('x98e64', 'x98f88', 'x99168', 'x99198', 'x99b6c'):
        compact = r.id[-2:]
    for part in re.split(r'(\{\w+\})', r.jp):
        if TOKEN.fullmatch(part):
            code = CTRL[part[1:-1]]
            raw.append(code)
            if code in (249, 252, 253):
                line = False
        elif part.strip() and not line:
            raw.extend(f'[{compact}]'.encode())
            line = True
    return bytes(raw)


def static(text, color=None, wide=False):
    # Code-built digits can replace only the UV, leaving the old page.
    words = ([] if color is None else [color]) + [
        0 if wide and c == ' ' else latin.glyph(c) for c in text]
    return pack(f'<HH{len(words)}H', len(words) | (0x8000 if wide else 0), len(text), *words)


def install_exe(data, rows, markers):
    latin.engine(data)
    spare = latin.SPARE-0xf800
    singles = iter(string.ascii_lowercase)
    for n, r in enumerate(rows):
        pos = r.offset
        capacity = len(r.encode())
        if r.id in latin.GRIDS:
            index = latin.GRIDS.index(r.id)
            pos = 0x998cc-0xf800+108*index
            raw = latin.keyboard(index)
            assert len(raw) == 108
        elif r.kind == 'save':
            raw = f'[ID {r.id}]'.encode().ljust(32, b'\0')
        elif exclude(r) in ('spacer', 'no-slot', 'tile-heading'):
            continue
        elif r.kind == 'mess':
            raw = message(r)
            markers[r.id] = visible(raw)
        elif r.kind == 'small':
            label = short(n).ljust(capacity-1)
            raw = bytes(10 if c == ' ' else ALPHABET.index(c)+c.isalpha() for c in label)+b'\xff'
            markers[r.id] = label
        else:
            count, limit = unpack_from('<HH', data, pos)
            color = next((0xffd0+i for i in range(5) if f'{{color{i}}}' in r.jp), None)
            label = r.id[1:] if limit >= 5 else short(n) if limit >= 2 else next(singles)
            templates = {'x99be4': '    B    E4', 'x99d70': '  D  7',
                         'x99d94': '+    94', 'x9c1e4': ': E', 'x9c1f0': '(F0 N)',
                         'x9c1cc': 'C  N', 'x9c59c': '5 /'}
            label = templates.get(r.id, label.ljust(limit))
            assert len(label) == limit, (r.id, limit, label)
            raw = static(label, color, r.id in templates)
            markers[r.id] = label
        if len(raw) > capacity:
            pos = spare
            spare += len(raw)
            if spare > 0x99b54-0xf800 or not r.pointers:
                raise ValueError(f'EXE overflow: {r.id}')
        if r.kind == 'mess' and sprite_peak(raw) > latin.SPRITES:
            raise ValueError(f'Too many sprites: {r.id}')
        if pos != r.offset:
            for ptr in r.pointers:
                pack_into('<I', data, ptr, src.BASE+pos)
        data[pos:pos+len(raw)] = raw


def insert(tree):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(src.extract(tree))
    by_block = defaultdict(list)
    markers = {}
    for r in rows:
        if r.file == src.MESS:
            by_block[r.offset//src.BLOCK].append(r)
    mess = bytearray((tree/src.MESS).read_bytes())
    used = []
    for block in src.BLOCKS:
        start = block*src.BLOCK
        pool = bytearray(by_block[block][0].offset-start)
        for r in by_block[block]:
            for ptr in r.pointers:
                pack_into('<I', pool, ptr-start, src.BUFFER+len(pool))
            raw = message(r)
            if sprite_peak(raw) > latin.SPRITES:
                raise ValueError(f'Too many sprites: {r.id}')
            markers[r.id] = visible(raw)
            pool.extend(raw)
        if len(pool) > src.BLOCK:
            raise ValueError(f'MESS {block} too large: {len(pool)}')
        used.append((len(pool), block))
        for target in (src.COPIES if block == 12 else (block,)):
            mess[target*src.BLOCK:(target+1)*src.BLOCK] = pool.ljust(src.BLOCK, b'\0')
    for r in by_block[98]:
        if not exclude(r):
            text = stress(r.id, 16).decode()
            markers[r.id] = text
            mess[r.offset:r.offset+36] = static(text)
    (tree/src.MESS).write_bytes(mess)
    data = bytearray((tree/src.DATA).read_bytes())
    title = next(r for r in rows if r.file == src.DATA)
    raw = message(title)
    markers[title.id] = visible(raw)
    data[title.offset:title.offset+len(raw)] = raw
    (tree/src.DATA).write_bytes(data)
    exe = bytearray((tree/src.EXE).read_bytes())
    install_exe(exe, [r for r in rows if r.file == src.EXE], markers)
    (tree/src.EXE).write_bytes(exe)
    earth = bytearray((tree/'EARTH.MPD').read_bytes())
    latin.font(earth)
    (tree/'EARTH.MPD').write_bytes(earth)
    import widths
    widths.export(tree, rows, markers, OUT)
    print(f'MESS largest (bytes, block) {max(used)}, block 6 {used[6][0]}')
    return rows, markers
