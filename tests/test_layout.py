"""The authored English form -> control codes (tools/layout.py)."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import latin
import layout
import marker

ROWS = {r[0]: r[6] for p in (Path(__file__).resolve().parents[1]/'script').glob('*.tsv')
        for r in (line.split('\t') for line in p.read_text(encoding='utf8').splitlines()[1:])}
SCROLL = '{color3}モトコ{color0}{n}「あ{n}　い{n}　う{n}{wait}{scroll}　え{scroll}　お{scroll}　か{scroll}{end}'


def test_views():
    assert layout.view('m01_1275', ROWS['m01_1275']).startswith('「あの、良かったら / 食事して帰りません？ || 誘って')
    assert layout.speaker('m01_1275', ROWS['m01_1275']) == 'ハルカ'
    assert layout.form('m00_0619', ROWS['m00_0619']) == 'caption'
    # one narrow banner shows every place name, also those the marker build filed under a wide window
    assert layout.render('m00_0126', ROWS['m00_0126'], '~ Conference Room ~').startswith('    ~ C')
    for eid, jp in ROWS.items():
        if not eid.startswith('m12') and layout.form(eid, jp) != 'none':
            v = layout.view(eid, jp)
            assert not v.startswith((' ', '/')) and '{n}' not in v, (eid, v)
            if s := layout.speaker(eid, jp):
                assert s in layout.speakers(), (eid, s)


def test_dialogue_scrolls_and_pages():
    eid = 'm01_1275'
    text = 'One two three four five six seven eight nine ten eleven twelve. ' * 4
    coded = layout.render(eid, SCROLL, text.strip())
    assert coded.startswith('{color3}Motoko{color0}{n}One')
    for block in coded.split('{wait}')[1:]:
        assert block.count('{scroll}') == 4
    # four line feeds bring the cursor below the box before each wait
    assert coded.split('{wait}')[0].count('{n}') == 4
    assert not layout.problems(eid, SCROLL, text.strip())
    paged = layout.render(eid, SCROLL.replace('{wait}{scroll}', '{page}').replace('{scroll}', '{n}'), 'A. || B.')
    assert paged == '{color3}Motoko{color0}{n}A.{page}B.{end}'


def test_last_row_leaves_room_for_the_arrow():
    lines = layout.render('m01_1275', SCROLL, 'abcde ' * 60).split('{wait}')[0].split('{n}')
    assert max(map(layout.length, lines[1:3])) <= 36 and layout.length(lines[3]) <= 33


def test_chief_stays_with_the_name():
    assert layout.fill('Thank you so much, Chief {NAME}...!', lambda row: 26) == ['Thank you so much,', 'Chief {NAME}...!']
    assert layout.fill('...Chief {NAME}, it is', lambda row: 40) == ['...Chief {NAME}, it is']


def test_no_page_holds_a_lone_last_word():
    text = 'We are all going to be sent out to the scene of the accident tonight, and there we will carry out the rescue.'
    first, second = layout.pages(text, 3, 4, lambda row: 33)
    assert ' '.join(first).endswith('tonight,') and ' '.join(second) == 'and there we will carry out the rescue.'
    assert layout.pages('I am P. Dick. Hello.', 4, 4, lambda row: 36) == [['I am P. Dick. Hello.']]
    assert layout.pages('I am P. Dick. ' * 3, 1, 1, lambda row: 14) == [['I am P. Dick.']] * 3


def test_notifications_are_centred_like_the_japanese():
    assert layout.render('m20_0090', '救助しました{n}{end}', 'Rescued') == '  Rescued{n}{end}'


def test_rows_keep_the_skeleton():
    jp = ROWS['m03_0047']
    coded = layout.render('m03_0047', jp, 'Take Kumiko off / Sorry, my mistake')
    assert coded == 'Take Kumiko off{n}Sorry, my mistake{n}{keep}'
    assert layout.problems('m03_0047', jp, 'Only one row')


def test_encoding():
    raw = layout.encode('Hi♪{NAME}{n}{end}')
    note = bytes([latin.byte('♪')])
    assert raw in (b'Hi' + note + b'\xfb\xfc\xfe', b'Hi' + note + b'\xfb\xfc\xff')
    assert marker.sprite_peak(raw) == 8
    # the first WIDE symbols fill a 12 px cell, the rest a 6 px one
    widths = [len(bytes.fromhex(g)) for g in latin.SYMBOLS.values()]
    assert all(6 < w <= 12 for w in widths[:latin.WIDE]) and set(widths[latin.WIDE:]) == {5}
