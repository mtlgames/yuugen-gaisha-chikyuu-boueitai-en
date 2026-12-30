"""build.py: rom/ -> build/yuugen-gaisha-chikyuu-boueitai_en.bin + .cue. Refuses any dump not listed in rom.sha1."""
import argparse
import subprocess
from pathlib import Path

import check_rom

ROOT = check_rom.ROOT
SRC = ROOT / "rom/Yuugen Gaisha Chikyuu Boueitai (Japan).bin"
OUT = ROOT / "build/yuugen-gaisha-chikyuu-boueitai_en.bin"
DISC = ROOT / "work/disc"    # the original files; extract.py and gfx.py read them
STAGE = ROOT / "work/stage"  # the copy a build patches
TOOLS = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"


def unpack(disc: Path, image: Path = SRC) -> Path:
    """Refresh the working tree from the verified single-track BIN (or from a built one)."""
    check_rom.check()
    disc.mkdir(parents=True, exist_ok=True)
    # dumpsxiso records -x verbatim. Keep layout.xml relative to its own tree.
    subprocess.run([TOOLS / "dumpsxiso.exe", "-q", "-x", "tree", "-s", "layout.xml", image.resolve()],
                   cwd=disc, check=True)
    return disc / "tree"


def pack(disc: Path, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([TOOLS / "mkpsxiso.exe", "-q", "-y", "-o", out,
                    "-c", out.with_suffix(".cue"), disc / "layout.xml"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--marker", action="store_true", help="insert English ID probes")
    args = parser.parse_args()
    tree = unpack(STAGE)
    if args.marker:
        import marker
        marker.insert(tree)
    else:
        import insert
        insert.insert(tree)
    out =OUT.with_stem(OUT.stem + '_marker') if args.marker else OUT
    pack(STAGE, out)
    print(f"built {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
