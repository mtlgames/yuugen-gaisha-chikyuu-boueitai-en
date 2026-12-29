"""Condensed lettering for fields too narrow for the 6 px font: 3 px letters, 10 px tall, drawn into whole font cells.

A label becomes a strip of 12 px cells (8 px in the small font) that replaces unused kanji cells. The string that shows
it stays in the game's original format, one code per cell, so it takes the original width and needs no engine change.
"""
import re

import numpy as np

# Columns, bit 0 at top, the 7-row design of latin.GLYPHS with the same stretch to 10 scanlines.
GLYPHS = {c: bytes.fromhex(g) for c, g in (pair.split("=", 1) for pair in """
A=7e097e B=7f4936 C=3e4141 D=7f413e E=7f4941 F=7f0901 G=3e4179 H=7f087f I=7f J=20403f K=7f1463 L=7f4040 M=7f020c027f
N=7f060c7f O=3e413e P=7f0906 Q=3e615e R=7f1966 S=464931 T=017f01 U=3f403f V=1f601f W=3f4038403f X=770877 Y=077807
Z=714947 a=205478 b=7f4438 c=384444 d=38447f e=385458 f=7e09 g=0c523e h=7f0478 i=7d j=403d k=7f106c l=7f m=7c04780478
n=7c0478 o=384438 p=7c2418 q=18247c r=7c04 s=485424 t=3f44 u=3c407c v=1c601c w=3c4030403c x=6c106c y=0c503c z=64544c
0=3e413e 1=427f40 2=62514e 3=224936 4=0e087f 5=4f4931 6=3e4932 7=017907 8=364936 9=26493e .=60 ,=4030 !=5f ?=025106
'=03 -=0808 :=24 /=601807 &=364976 (=3e41 )=413e
""".split())}
STRETCH = (0, 1, 1, 2, 3, 4, 4, 5, 5, 6)
SPACE = 2  # between words, on top of the 1 px after each letter
GAP = 3    # before a colour change


def draw(text, stretch=STRETCH):
    """One row of 0/1 per entry of stretch, one blank column between letters."""
    columns = []
    for c in text:
        columns += [0] * SPACE if c == " " else [*GLYPHS[c], 0]
    columns = columns[:-1] if text[-1:] != " " else columns
    return np.array([[mask >> bit & 1 for mask in columns] for bit in stretch], np.uint8).reshape(len(stretch), -1)


def width(text):
    return draw(text).shape[1]


def cells(line, size=12):
    """Cells per run of one colour: a colour code can only stand between two cells."""
    runs = [run.strip() for run in re.split(r"\{color\d\}", line) if run.strip()]
    return [-(-(width(run) + (GAP if n < len(runs) - 1 else 0)) // size) for n, run in enumerate(runs)]
