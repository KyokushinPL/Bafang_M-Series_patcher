# Appended mode-toggle blob

Source for `bafangpatch.py --unlock`. Nothing here has been tested on a bike.

| File | What |
| --- | --- |
| `unlock.c` | sequence detector, speed-limit getter, throttle wrapper |
| `shims.S` | register-level glue for the hooks that need the caller's registers |
| `link.ld` | places the blob right after the stock image (base passed per target) |
| `build.sh` | builds `unlock*.bin` / `.sym` / `.lst` (clang + ld.lld), one per target |
| `test_unlock.py` | runs the patched image's code in Unicorn (`pip install unicorn`) |

`bafangpatch.py` carries a copy of each built blob, so the tool runs without this
directory. After changing the source, rebuild and pass `--unlock-build <dir>` to
use the fresh build, or paste the new bytes/symbols into `bafangpatch.py`.

Targets (same `unlock.c`/`shims.S`, per-target addresses via `-D`):

```
sh build.sh m600      # M600 48/43/36 V (same addresses)
sh build.sh m500      # M500 48 V
sh build.sh m500-36   # M500 36 V
sh build.sh m500-43   # M500 43 V
```

Test (reads the code, throttle cap and unlocked limit from the image, so it
follows whatever was set):

```
python3 ../bafangpatch.py STOCK.bin OUT.bin --unlock
python3 test_unlock.py OUT.bin
```

A custom code: `--unlock-code uuuddd` (u = one level up, d = one level down,
4 to 16 presses).
