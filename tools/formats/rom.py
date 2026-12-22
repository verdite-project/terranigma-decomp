"""ROM access and paths shared by the codecs of this game."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
ROM_PATH = os.path.join(ROOT, "baserom.sfc")
_rom = None


def rom():
    """The bytes of the original ROM (4 MB, no copier header); file offsets are used everywhere."""
    global _rom
    if _rom is None:
        with open(ROM_PATH, "rb") as f:
            _rom = f.read()
    return _rom


def asset_dir():
    """The asset tree: assets/, or the one a build names in its environment."""
    return os.environ.get("TERRANIGMA_ASSETS") or os.path.join(ROOT, "assets")


def off(bank, addr):
    """File offset of bank:addr (HiROM: the two top bits of the bank do not matter)."""
    return (bank & 0x3F) << 16 | addr


def snes(o):
    """'BB:AAAA' in the canonical banks $C0-$FF."""
    return "%02X:%04X" % (0xC0 | o >> 16, o & 0xFFFF)


def u16(data, o):
    return data[o] | data[o + 1] << 8


def u24(data, o):
    return data[o] | data[o + 1] << 8 | data[o + 2] << 16


def write_file(path, data):
    """Write text or bytes when they differ from what is there; another build may read at the same time."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return
    except OSError:
        os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp%d" % (path, os.getpid())
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
