"""A file being patched that logs every write: each destination is written once, by whole slices."""


class Ledger(bytearray):
    """Slice assignment is the only way in. A second write to a byte raises, whether or not it changes anything.

    Clears and fills that text is laid over belong in a scratch buffer; put the finished bytes here. Set `writer` before
    each build step. Reading works as with any bytearray.
    """

    def __init__(self, data):
        super().__init__(data)
        self.written = bytearray(len(data))
        self.lines = []
        self.writer = ""

    def __buffer__(self, flags):  # from Python 3.12: struct.pack_into and NumPy views cannot write past the log
        return super().__buffer__(flags).toreadonly()

    def __setitem__(self, key, value):
        if not isinstance(key, slice) or key.step is not None:
            raise TypeError("write whole slices")
        start, end, _ = key.indices(len(self))
        raw = bytes(value)
        if len(raw) != end - start or not raw:
            raise ValueError(f"{self.writer}: {len(raw)} bytes for {start:#x}-{end:#x}")
        if (at := self.written.find(1, start, end)) >= 0:
            raise ValueError(f"{self.writer}: {start:#x}-{end:#x} was already written at {at:#x}")
        self.lines.append(f"{start:x} {self[start:end].hex()} {raw.hex()} {self.writer}")
        self.written[start:end] = b"\1" * len(raw)
        super().__setitem__(key, raw)

    def save(self, path):
        """The log as romdiff.py --writes reads it."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(self.lines) + "\n", encoding="utf8", newline="\n")
