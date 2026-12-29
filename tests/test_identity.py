"""Exercise the real PS1 disc tools without touching the working tree or build."""
import filecmp
import mmap
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build


@pytest.mark.skipif(not build.SRC.is_file(), reason="requires the Japanese disc")
def test_disc_roundtrip_and_edit():
    work = build.ROOT / "work"
    work.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=work) as temp:
        disc = Path(temp)
        out = disc / "identity.bin"
        tree = build.unpack(disc)
        build.pack(disc, out)
        assert filecmp.cmp(build.SRC, out, shallow=False)
        assert out.with_suffix(".cue").read_text(encoding="ascii").splitlines() == [
            'FILE "identity.bin" BINARY',
            "  TRACK 01 MODE2/2352",
            "    INDEX 01 00:00:00",
        ]

        # A pristine tree referenced by mistake would also pass the byte comparison.
        config = tree / "SYSTEM.CNF"
        with out.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as image:
            offset = image.find(config.read_bytes())
        assert offset >= 0
        marker = b"TEST DISC REPACK"
        with config.open("r+b") as f:
            f.write(marker)
        build.pack(disc, out)
        with out.open("rb") as f:
            f.seek(offset)
            assert f.read(len(marker)) == marker
