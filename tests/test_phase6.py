"""The companion check of phase 6 notices whatever goes missing, and the captions stay readable."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import credits
import gfx
import movie
import phase6_check as check

real_rows, real_art = gfx.rows, check.art


@pytest.fixture(scope='module')
def art():
    return real_art()


def problems(monkeypatch, art):
    monkeypatch.setattr(check, 'art', lambda: art)
    return check.pictures()[0]


def test_complete(monkeypatch, art):
    assert problems(monkeypatch, art) == []


def test_missing_group(monkeypatch):
    names = [g for g in gfx.groups() if g != 'abilities']
    monkeypatch.setattr(gfx, 'groups', lambda: names)
    assert any('975:5: approved, but nothing draws it' in p for p in check.pictures()[0])


def test_missing_label(monkeypatch):
    monkeypatch.setattr(gfx, 'rows', lambda g: (r for r in real_rows(g) if r[1][3] != 'Singing'))
    assert any(p.startswith('pictures: 975:5: 17 English labels, 18') for p in check.pictures()[0])


def test_missing_caption_and_credit(monkeypatch, art):
    caps, lines = movie.captions(), credits.lines()
    monkeypatch.setattr(movie, 'captions', lambda: [c for c in caps if c.rows != ['NO STEP']])
    monkeypatch.setattr(credits, 'lines', lambda: [r for r in lines if not 40 <= r[0] <= 44])
    bad = problems(monkeypatch, art)
    assert 'movies: movie 1: no caption for ノルナ' in bad
    assert any(p.startswith('staff roll: nothing for row 4') for p in bad)


def test_movie_verdict_belongs_to_what_is_drawn(monkeypatch, art):
    draw = movie.draw
    monkeypatch.setattr(movie, 'draw', lambda frame, c: c.rows == ['New', 'team!'] or draw(frame, c))
    assert check.digest(movie.sheet(1)) != check.digest(art['movie 1'][0])


def test_verdict_belongs_to_its_pixels():
    now = {'1': ('new', 1), '2': ('same', 1), '3': ('same', 1)}
    looks = [['1', 'old', 'ok', '-'], ['2', 'same', 'ok', '-']]
    assert check.approved(now, looks) == {'2': ('ok', '-'), '3': ('ok', '-')}


def test_story_takes_only_ok_or_fixed(monkeypatch):
    rows = check.table('story.tsv')
    rows[0][2] = 'issue'
    monkeypatch.setattr(check, 'table', lambda name: rows)
    assert check.story()[0] == [f"story: {rows[0][0]}: the verdict is 'issue'"]


def test_captions():
    def cap(first, last, box, text):
        return movie.Caption(1, first, last, box, 'c', [text], '', 'gloss')
    assert movie.problems(movie.captions()) == []
    assert 'overlap from frame 14' in movie.problems([cap(1, 14, (0, 0, 99, 20), 'one'), cap(14, 40, (50, 10, 99, 20), 'two')])[0]
    # A painted caption is measured in its own font.
    wide = movie.Caption(1, 1, 60, (0, 0, 99, 24), 'c', ['Wide words here'], '', '')
    assert "doesn't fit" in movie.problems([wide])[0]
    assert movie.problems([movie.replace(wide, sizes='12n')]) == []
    # The same text in a growing box is one caption.
    assert movie.problems([cap(1, 9, (0, 0, 99, 20), 'Land'), cap(10, 18, (0, 0, 99, 40), 'Land')]) == []
    assert len(movie.problems([cap(1, 9, (0, 0, 99, 20), 'Land')])) == 1
    # Two captions that are each readable are not when they share the second.
    assert 'together' in movie.problems([cap(1, 12, (0, 0, 99, 20), 'a' * 12), cap(1, 12, (0, 50, 99, 20), 'b' * 12)])[0]
