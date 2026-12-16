#!/usr/bin/env python3
"""Download the six official stock images the tests need.

Usage:
  python3 -I tests/fetch_stock.py [DIR]        (default: firmware/ next to the tool)

The files come from the public KyokushinPL/Bafang_M500_M600 repository at a fixed
commit, and each one is checked against the sha256 in bafangpatch.MODELS before
it is kept. Nothing is uploaded; the folder is ignored by git.
"""
import hashlib
import importlib.util
import os
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = "KyokushinPL/Bafang_M500_M600"
COMMIT = "22618bc94f83ce4ac684cb002e2b92e7adb23e8c"
M600 = "Firmwares/Official/Motor/m600/old bootloader (original version)/"
M500 = "Firmwares/Official/Motor/m500/"
PATHS = {
    "m600": M600 + "CRX10NC4818i132046.7-28-2230-20201121.bin",
    "m643": M600 + "CRX10NC4320i132045.7-28-2230-20200115.bin",
    "m636": M600 + "CRX10NC3625i132047.7-28-2230-20201121.bin",
    "m500": M500 + "CRX10NC4813i142015.8-28-2230-20210805.bin",
    "m543": M500 + "CRX10NC4315i142043.9-20-1652-20220408.bin",
    "m536": M500 + "CRX10NC3617i142017.7-28-2230-20200911.bin",
}


def main():
    spec = importlib.util.spec_from_file_location("bafangpatch", os.path.join(ROOT, "bafangpatch.py"))
    bp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bp)
    dest = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "firmware")
    os.makedirs(dest, exist_ok=True)
    bad = 0
    for key, path in PATHS.items():
        out = os.path.join(dest, os.path.basename(path))
        want = bp.MODELS[key]["SHA"]
        if os.path.exists(out):
            with open(out, "rb") as f:
                if hashlib.sha256(f.read()).hexdigest() == want:
                    print("ok      %s %s" % (key, out))
                    continue
        url = "https://raw.githubusercontent.com/%s/%s/%s" % (REPO, COMMIT, urllib.parse.quote(path))
        with urllib.request.urlopen(url, timeout=60) as r:
            data = r.read()
        if hashlib.sha256(data).hexdigest() != want:
            print("BAD     %s: sha256 does not match bafangpatch.MODELS, not saved" % key)
            bad += 1
            continue
        with open(out, "wb") as f:
            f.write(data)
        print("fetched %s %s" % (key, out))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
