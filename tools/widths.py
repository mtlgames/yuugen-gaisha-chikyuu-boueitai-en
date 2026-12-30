"""Map extracted records to renderer layouts. See docs/re/markers.md."""
from collections import defaultdict
import re
from struct import unpack_from

import condensed
import extract as src
import latin

# A load of only EVENT (or only MESS) keeps the other active bank. Include
# the paired loads and the shared follow-up scripts, then resolve aliases
# through the actual message pointer slots, not just the first ID.
EVENTS = {0: [0, 1, 3], 1: [1], 2: [2], 3: [3], 4: [6], 5: [8],
          6: [5, 13], 7: [4], 8: [7], 9: [9], 10: [10, 11, 12, 13, 14],
          11: [5, 10, 11, 12, 13, 14], 24: [24, 41], 25: [25, 42]}


def windows(data):
    result = defaultdict(set)
    for block in src.BLOCKS:
        if block in (12, 99):
            continue
        for event in EVENTS.get(block, [block]):
            base = 0x14000*event
            for pos in range(base, base+0x14000-11, 4):
                if data[pos] not in (0x31, 0x67) or data[pos+1] or data[pos+2] > 2:
                    continue
                op, _, slot, x, y, _, _, _, key = unpack_from('<8BI', data, pos)
                if op == 0x67:
                    group = {6: 'choice', 7: 'places', 8: 'choice4', 9: 'places'}.get(x)
                elif x == 21 and y in (25, 42) or x == 21 and data[pos+5] == 82:
                    group = 'stack'
                elif x in (13, 21) and y in (8, 38):
                    group = ('story' if x == 13 else 'portrait') + ('Top' if y == 8 else '')
                elif x == 19 and y in (29, 40):
                    group = 'news'
                elif x in (23, 30, 31) and y in (42, 44):
                    group = 'toast'
                elif x == 20 and y == 30:  # 53 x 40 window, the only one narrower than the story box
                    group = 'notice'
                elif x == 18 and y == 21:  # 72 or 81 wide (EVENT 12 0xD880): at least as wide as the story box
                    group = 'story'
                else:
                    continue
                if group and key < src.BLOCK//4:
                    result[block*src.BLOCK+4*key].add(group)
    return result


def exe_group(r):
    pc = r.offset+0xf800
    if r.kind == 'mess' and 0x99da8 <= pc < 0x99e5c:
        return 'venue'
    if r.kind == 'mess':
        if pc == 0x98d98:
            return 'title'
        if pc in (0x98d80, 0x98e64, 0x98f88, 0x99144, 0x99168, 0x99198):
            return 'cardOptions'
        if pc < 0x99208:
            return 'cardLoad' if pc == 0x9917c else 'cardStatus'
        if pc < 0x997d4:
            return 'profile'
        return {0x997d4: 'select', 0x99804: 'confirm', 0x99824: 'dates',
                0x99b54: 'nameQuestion', 0x99b6c: 'nameAnswer',
                0x99b7c: 'registered'}.get(pc, 'desktop' if pc >= 0x9a960 else 'planPopup')
    if r.kind == 'small':
        if pc >= 0x9c038:
            return 'medium'
        if pc >= 0x9bfec:
            return 'tinyName'
        if 0x9ac08 <= pc <= 0x9ac18:
            return 'keyTab'
        return 'year' if pc == 0x9abec else 'mini'
    # StaticStr pointer families. Split interleaved fields before grouping
    # by table, including counters which are changed after sprite creation.
    if pc in (0x99be4, 0x99d94):
        return 'money'
    if pc in (0x9c1cc, 0x9c1f0):  # number templates: 12 px digit cells across the whole row
        return 'countTemplate'
    if pc in (0x9c1e4, 0x9c200, 0x9c208):
        return 'counts'
    if pc in (0x9c840, 0x9c848, 0x9fa1c):
        return 'hud'
    if pc == 0x9fa2c:
        return 'battleClock'
    if pc == 0x9fad4:
        return 'battleOku'
    if pc == 0x9fadc:
        return 'battleMoney'
    if pc in (0x9fb34, 0x9fb44, 0x9fd44, 0x9fd4c, 0x9fef0, 0x9fefc):
        return 'safeOptions'
    for end, group in (
        (0x99760, 'name'), (0x997cc, 'heading'), (0x998b0, 'weekday'),
        (0x99d10, 'planTitle'), (0x99d70, 'planLabel'), (0x99f34, 'planValue'),
        (0x99f58, 'development'), (0x99f98, 'stat'), (0x99fdc, 'attack'), (0x9a1f0, 'planValue'),
        (0x9a424, 'schedule'), (0x9a47c, 'category'), (0x9a4f4, 'controls'),
        (0x9a874, 'track'), (0x9b6dc, 'subject'), (0x9b9ec, 'read'),
        (0x9c10c, 'stat'), (0x9c228, 'squad'), (0x9c438, 'vehicle'),
        (0x9c4f4, 'stat'), (0x9c56c, 'locked'), (0x9c59c, 'deploy'),
        (0x9c8a0, 'equipmentPrompt'), (0x9c8c0, 'symbol'), (0x9d084, 'weapon'),
        (0x9f93c, 'action'), (0x9fa1c, 'battleKeys'), (0x9fb10, 'battlePrompt'), (0x9fb34, 'safeTitle'),
        (0xa0008, 'safeBody')):
        if pc < end:
            return group
    raise ValueError(r.id)


def groups(r, calls):
    if r.file == src.EXE:
        group = exe_group(r)
        extra = {'name': ['sender', 'pilot'], 'vehicle': ['vehicleHud', 'loadout'],
                 'subject': ['openSubject'], 'confirm': ['planPopup']}.get(group, [])
        return [group, *extra]
    if r.file == src.DATA:
        return ['title']
    block = r.offset//src.BLOCK
    if block == 98:
        return ['equipment']
    if block == 99:
        return ['mail' if r.id < 'm99_0129' else 'developmentDetail']
    if r.id.startswith('m00_10') and r.jp.endswith('{keep}'):
        return ['vehicleInfo']
    if r.jp.startswith('{page}') and block >= 20:
        return ['briefing']
    if block == 12:
        return ['choice' if r.jp.endswith('{keep}') else 'story']
    # Placeholder rows have hundreds of aliases, including invalid probes
    # from banks sharing an EVENT. The torture fixture uses the viewer.
    if r.id == 'm01_0000':
        return ['story']
    hits = set().union(*(calls.get(p, ()) for p in r.pointers))
    if r.jp.endswith('{keep}'):
        if block >= 20 and r.jp.startswith('『'):
            return ['objective']
        return sorted(hits & {'choice', 'choice4', 'places'} or
                      {'places' if r.jp.count('{n}') >= 5 else 'choice'})
    return sorted(hits - {'choice', 'choice4', 'places'} or
                  {'portrait' if block >= 20 else 'story'})


def original(jp):
    text = re.sub(r'(?:\[[0-9A-F]{2}\]){2}', '?', jp)
    text = re.sub(r'\{(?:n|wait|page|scroll)\}', r'\\n', text)
    return re.sub(r'\{\w+\}', '', text.replace('{NAME}', 'Ｗ'*5))


def export(tree, rows, markers, out):
    from marker import exclude
    calls = windows((tree/'EVENT.MPD').read_bytes())
    with (out/'text.tsv').open('w', encoding='utf8') as text, \
            (out/'layout.tsv').open('w', encoding='utf8') as layout:
        for r in rows:
            reason = exclude(r)
            if reason:
                print(r.id, reason, sep='\t', file=layout)
                continue
            en = markers[r.id]
            if not en.strip():
                raise ValueError(f'Missing marker: {r.id}')
            for i, group in enumerate(groups(r, calls), 1):
                key = r.id if i == 1 else f'{r.id}#{i}'
                print(key, group, original(r.jp), en, sep='\t', file=text)


def english_lines(r, en):
    """What the English build draws for a record: one string per line, one character per cell of its box."""
    import layout
    line = layout.render(r.id, r.jp, en).replace('{end}', '')
    if r.kind in ('static', 'small') and layout.length(line) > layout.limit(r.id):  # condensed strips
        size = 8 if r.kind == 'small' else 12
        return ['#' * (sum(condensed.cells(line, size)) * (1 if size == 8 else 2))]
    line = line.replace('{NAME}', 'W'*5)
    # one ASCII character per cell drawn: boxes.py would count a symbol by its Unicode width, not the game's
    for i, symbol in enumerate(latin.SYMBOLS):
        line = line.replace(symbol, '##' if i < latin.WIDE else '#')
    return [re.sub(r'\{\w+\}', '', part) for part in re.split(r'\{(?:n|wait|page|scroll)\}', line)]


def english(tree, rows, en, templates, out):
    """Export the English per use as boxes.py reads it, and fail on a line wider than any box it lands in."""
    from marker import exclude
    import layout
    calls = windows((tree/'EVENT.MPD').read_bytes())
    lines, bad = [], []
    for r in rows:
        if exclude(r) and r.id not in templates or not en.get(r.id) and r.id not in templates:
            continue
        if r.id in templates:  # digit cells stay where the game writes them: never more cells than the Japanese
            if len(templates[r.id]) > len(original(r.jp)):
                bad.append(f'{r.id}: template longer than the Japanese')
        for i, group in enumerate(groups(r, calls), 1):
            # a template draws one 12 px cell per character: one box cell in money, two in the 6 px boxes
            drawn = (['#' * (len(templates[r.id]) * (1 if group == 'money' else 2))] if r.id in templates
                     else english_lines(r, en[r.id]))
            key = r.id if i == 1 else f'{r.id}#{i}'
            lines.append('\t'.join((key, group, original(r.jp), r'\n'.join(drawn))) + '\n')
            width, room = max(map(len, drawn)), layout.boxes()[group]
            if width > room:
                bad.append(f'{key} {group}: {width} > {room} cells')
    out.mkdir(parents=True, exist_ok=True)
    (out/'text.tsv').write_text(''.join(lines), encoding='utf8', newline='\n')
    if bad:
        raise ValueError('\n'.join([f'{len(bad)} English lines leave their box', *bad]))


def check(out):
    boxes = {}
    for line in (src.ROOT/'docs/boxes.tsv').read_text(encoding='utf8').splitlines():
        if line and not line.startswith('#'):
            group, mode, limit, shot, note = line.split('\t')
            if group in boxes or not note:
                raise ValueError(line)
            boxes[group] = int(limit)
    ids = set()
    seen = set()
    pitch8 = {'tinyName', 'mini', 'medium', 'keyTab', 'year'}
    failures = []
    with (out/'jp-over.tsv').open('w', encoding='utf8') as report:
        for line in (out/'text.tsv').read_text(encoding='utf8').splitlines():
            key, group, jp, en = line.split('\t')
            if key in ids or not en:
                raise ValueError(line)
            ids.add(key)
            seen.add(group)
            pitch = 8 if group in pitch8 else 12 if group == 'money' else 6
            pixels = boxes[group]*pitch
            width = max(map(len, en.split(r'\n')))*pitch
            if width > pixels:
                failures.append(f'{key} {group} {width} > {pixels} px')
            # Include legacy overflow, conservative aliases and templates in
            # a separate calibration report. Never enlarge a limit for them.
            original_px = max(map(len, jp.split(r'\n')))*(8 if pitch == 8 else 12)
            if original_px > pixels:
                print(key, group, original_px, pixels, sep='\t', file=report)
    if seen != set(boxes):
        failures.append(f'unused boxes: {set(boxes)-seen}')
    main = {i for i in ids if '#' not in i}
    layout = {line.split('\t')[0] for line in (out/'layout.tsv').read_text().splitlines()}
    source = {line.split('\t')[0] for p in (src.ROOT/'script').glob('*.tsv')
              for line in p.read_text(encoding='utf8').splitlines()[1:]}
    if source != main | layout or main & layout:
        failures.append('script / layout coverage mismatch')
    if failures:
        raise ValueError('\n'.join(failures[:20]))
    print(f'{len(main)} text + {len(layout)} layout/metadata records, {len(ids)} uses, {len(seen)} groups')
    verify_font(out)


def verify_font(out):
    """Compare against the actual game pixels, including blank columns and spaces."""
    from PIL import Image
    from marker import ASCII, stress
    pages = [[s.decode('latin1').replace(chr(251), 'Tom') for s in ASCII],
             [stress('m01_0000', n).decode() for n in (36, 36, 36, 33)]]
    for page, lines in enumerate(pages, 1):
        image = Image.open(out/'viewer'/f'b01_0000_p{page}.png').convert('RGB')
        for i, line in enumerate(lines):
            for j, c in enumerate(line):
                for y in range(13):
                    for x, col in enumerate((*latin.columns(c), 0)):
                        xy = 52+j*6+x, 155+i*16+y
                        if (min(image.getpixel(xy)) > 180) != bool(col >> y & 1):
                            raise ValueError(f'Page {page} line {i+1} {c!r} pixel {xy}')
    print('ASCII, repeated spaces, name and full second page match the rendered font')
