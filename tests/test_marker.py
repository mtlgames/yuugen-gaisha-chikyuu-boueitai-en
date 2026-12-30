"""Invariants of the one-byte marker disc and its original save format."""
from pathlib import Path
from struct import unpack_from
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import build
import extract as src
import latin
import marker


def test_keyboard_and_glyphs():
    assert len(latin.GLYPHS) == len(set(latin.GLYPHS)) == 95
    seen = set()
    for index in range(3):
        raw = latin.keyboard(index)
        assert raw[-1] == 254 and len(raw) == 108
        for line in raw[:-1].split(b'\xfc'):
            assert len(line) == 17 and line[5] == line[11] == 128
            for code in line:
                assert 128 <= code < 208
                seen.add(latin.KEYS[code-128])
    assert seen == set(latin.KEYS)
    exe = bytearray((build.unpack(build.DISC) / src.EXE).read_bytes())
    latin.engine(exe)
    for index in range(3):  # a key can be pressed exactly when something is drawn on it
        for line, mask in zip(latin.keyboard(index)[:-1].split(b'\xfc'),
                              unpack_from('<6H', exe, latin.KEY_MASK - 0xf800 + 12 * index)):
            keys = line[:5] + line[6:11] + line[12:]
            assert [mask >> i & 1 for i in range(16)] == [code != 128 for code in keys] + [False]
        assert latin.keyboard(index)[-2] == 127 + len(latin.KEYS)
    for code in range(32, 127):
        assert latin.glyph(chr(code)) == 0x2000+(code//16)*256+code%16


def test_sprite_peak_and_templates():
    assert marker.sprite_peak(b'abc\xfcde\xf9z\xfb\xfd123') == 8
    assert marker.sprite_peak(b'a'*144+b'\xfd'+b'b'*144) == latin.SPRITES
    assert marker.sprite_peak(marker.message(src.Entry(
        'm01_0000', src.MESS, 0, 'mess', 736, (), '', ()))) == 141
    assert [marker.DATE[i:i+2] for i in (2, 5, 16, 19)] == [b'00']*4
    assert unpack_from('<HHH', marker.static('  A', wide=True)) == (0x8003, 3, 0)


def test_marker_disc_files(tmp_path, monkeypatch):
    tree = build.unpack(tmp_path/'disc')
    out = tmp_path/'marker'
    monkeypatch.setattr(marker, 'OUT', out)
    before = {p.name: p.stat().st_size for p in tree.iterdir()}
    rows, labels = marker.insert(tree)
    assert before == {p.name: p.stat().st_size for p in tree.iterdir()}
    assert len({r.id for r in rows if not marker.exclude(r)}) == 15088
    exe = (tree/src.EXE).read_bytes()
    mess = (tree/src.MESS).read_bytes()
    data = (tree/src.DATA).read_bytes()
    for i in src.COPIES:
        assert mess[i*src.BLOCK:(i+1)*src.BLOCK] == mess[12*src.BLOCK:13*src.BLOCK]
    for r in rows:
        if r.kind != 'mess':
            continue
        raw = latin.keyboard(latin.GRIDS.index(r.id)) if r.id in latin.GRIDS else marker.message(r)
        if r.file == src.EXE:
            buf, base = exe, src.BASE
        elif r.file == src.DATA:
            buf, base = data, src.BUFFER - 2*src.CHUNK
        else:
            buf, base = mess, src.BUFFER - r.offset//src.BLOCK*src.BLOCK
        for ptr in r.pointers:
            offset = unpack_from('<I', buf, ptr)[0]-base
            assert buf[offset:offset+len(raw)] == raw, r.id
    # A compressed button legend must still identify one EXE record.
    tags = [label.strip() for key, label in labels.items() if key.startswith('x')]
    assert len(tags) == len(set(tags))
