# PyInstaller build of BafangPatcher.exe (one file, windowed), used by build.yml and release.yml:
#   pyinstaller --noconfirm BafangPatcher.spec
#
# It leaves out what the app never uses, so the exe is smaller (13.0 MB -> 7.9 MB):
#  - Python modules that only come in through imports the app never reaches (OpenSSL's
#    libcrypto for hashlib: hashlib falls back to Python's own sha256, the only hash used;
#    decimal, lzma, bz2, unicodedata, sockets, email, uuid/platform, tarfile).
#  - The Windows runtime DLLs (ucrtbase, api-ms-win-*): Windows 10 and 11 always load their
#    own copies, even when the exe brings one.
#  - Tcl/Tk files Tk never reads here: time zones and clock messages (Tcl's clock format,
#    unused), encodings Windows never asks for (Tcl and Tk only ask for cp<code page>,
#    symbol, dingbats, macRoman, ascii and iso8859-1), Tk's logo pictures, Tcl's test and
#    http packages.
#  - The pixel look's source scripts and icon.ico (the exe carries the icon itself).
#
import os
import re

HERE = SPECPATH                                          # noqa: F821 (set by PyInstaller)

EXCLUDES = [
    "_hashlib", "_ssl", "ssl",                           # OpenSSL: hashlib uses its own sha256
    "unicodedata", "stringprep",                         # only the idna codec and URL checks
    "decimal", "_decimal", "_pydecimal", "fractions", "statistics",   # random's self-test only
    "lzma", "_lzma", "bz2", "_bz2", "tarfile",           # shutil's archive formats
    "socket", "_socket", "uuid", "_uuid", "platform", "_wmi",         # wave's rare WAV header
    "email", "importlib.metadata", "csv", "_csv", "quopri",           # package metadata
]
# Tcl/Tk data files to leave out (paths in the exe, "/" separated)
DROP_DATA = re.compile(r"_tcl_data/(tzdata|msgs|http1\.0)/|_tk_data/images/|tcl8/8\.5/tcltest-|tcl8/8\.6/http-"
                       r"|pixel/[^/]+\.py$|pixel/icon\.ico$")
KEEP_ENCODINGS = re.compile(r"(cp\d+|ascii|iso8859-1|symbol|dingbats|macRoman)\.enc")
DROP_BINARIES = re.compile(r"(ucrtbase|api-ms-win-(core|crt)-[\w-]+)\.dll", re.I)


def dropped(dest):
    dest = dest.replace("\\", "/")
    if DROP_DATA.search(dest):
        return True
    enc = re.match(r"_tcl_data/encoding/([^/]+\.enc)$", dest)
    return bool(enc) and not KEEP_ENCODINGS.fullmatch(enc[1])


a = Analysis(                                            # noqa: F821
    [os.path.join(HERE, "bafanggui.pyw")],
    datas=[(os.path.join(HERE, "pixel"), "pixel")],
    excludes=EXCLUDES,
)
a.datas = [d for d in a.datas if not dropped(d[0])]
a.binaries = [b for b in a.binaries if not DROP_BINARIES.fullmatch(os.path.basename(b[0]))]
pyz = PYZ(a.pure)                                        # noqa: F821
exe = EXE(                                               # noqa: F821
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="BafangPatcher",
    console=False,
    upx=False,
    icon=[os.path.join(HERE, "pixel", "icon.ico")],
)
