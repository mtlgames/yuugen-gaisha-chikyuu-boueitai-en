"""build.py: rom/ -> build/yuugen-gaisha-chikyuu-boueitai_en.bin + .cue. Refuses any dump not listed in rom.sha1."""
import subprocess
from pathlib import Path

import check_rom

ROOT = check_rom.ROOT
SRC = ROOT / "rom/Yuugen Gaisha Chikyuu Boueitai (Japan).bin"
OUT = ROOT / "build/yuugen-gaisha-chikyuu-boueitai_en.bin"
DISC = ROOT / "work/disc"
TOOLS = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"


def unpack(disc: Path) -> Path:
    """Refresh the working tree from the verified single-track BIN."""
    check_rom.check()
    disc.mkdir(parents=True, exist_ok=True)
    # dumpsxiso records -x verbatim. Keep layout.xml relative to its own tree.
    subprocess.run([TOOLS / "dumpsxiso.exe", "-q", "-x", "tree", "-s", "layout.xml", SRC],
                   cwd=disc, check=True)
    return disc / "tree"


def pack(disc: Path, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([TOOLS / "mkpsxiso.exe", "-q", "-y", "-o", out,
                    "-c", out.with_suffix(".cue"), disc / "layout.xml"], check=True)


def main():
    unpack(DISC)
    pack(DISC, OUT)
    print(f"built {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
