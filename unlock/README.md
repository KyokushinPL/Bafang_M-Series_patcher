# Appended mode-toggle blob

Source for `bafangpatch.py --unlock`. What has been tried on a bike is listed in the main README.

| File | What |
| --- | --- |
| `unlock.c` | sequence detector, speed-limit getter, throttle wrapper (new family: `-DNF` hooks) |
| `shims.S` | register-level glue for the hooks that need the caller's registers |
| `link.ld` | places the blob right after the stock image (base passed per target) |
| `build.sh` | builds `unlock*.bin` / `.sym` / `.lst` (clang + ld.lld), one per target |
| `flash.S` | the limit blink (`--unlock-speed-flash`): one position-independent block for every build (`sh build.sh flash` builds `flash.bin`) |
| `throttle.S` | the throttle options (`--throttle-start-pct`, `--throttle-with-pedal`): one position-independent block for every M500, M600 and M510 build (`sh build.sh throttle` builds `throttle.bin`) |
| `lever_auto.S` | the automatic throttle threshold (`--throttle-threshold-v 0`): one position-independent block for the same builds (`sh build.sh auto` builds `lever_auto.bin`) |
| `nf_bcast.S` | new family: display feedback and the limit blink in one position-independent block for both builds (`sh build.sh nfbcast` builds `nf_bcast.bin`) |

`bafangpatch.py` carries a copy of each built blob, so the tool runs without this
directory. After changing the source, rebuild and pass `--unlock-build <dir>` to
use the fresh build, or paste the new bytes/symbols into `bafangpatch.py`.

Targets (same `unlock.c`/`shims.S`, per-target addresses via `-D`):

```
sh build.sh m600      # M600 48/43/36 V (same addresses)
sh build.sh m500      # M500 48 V
sh build.sh m500-36   # M500 36 V
sh build.sh m500-43   # M500 43 V
sh build.sh m600n     # M600 48 V 46.2.yy (new bootloader)
sh build.sh m643n     # M600 43 V 45.4 (new bootloader, forum file)
sh build.sh m500n     # M500 48 V 71.2 (Rev. B, forum file)
sh build.sh m536n     # M500 36 V 55.2-B (Rev. B, forum file)
sh build.sh m510      # M510 48 V 03.2
sh build.sh m510-43   # M510 43 V 02.1.0
sh build.sh m510-36   # M510 36 V 16.1 (boot 90, forum file)
sh build.sh m510e     # M510 48 V 03.0 (Rev_E)
sh build.sh m510e-43  # M510 43 V 05.0 (Rev_E, 5 levels)
sh build.sh m510e-36  # M510 36 V 01.0 (Rev_E, 5 levels, forum file)
sh build.sh m510n     # M510 48 V 03.6 (boot 91, forum file)
sh build.sh m510n-43  # M510 43 V 04.3 (boot 91, forum file)
sh build.sh m510n-36  # M510 36 V 19.4 (boot 91, forum file)
sh build.sh gd560     # M560 48 V F801 1.5 (new family)
sh build.sh gd510     # M510 FC 3.0 48 V F803 82.4 (new family)
```

The two new-family targets build `unlock.c` with `-DNF` and no shims: four plain calls
(start-up, the display's level frames, the drive-mode choice, the speed taper) go into
the blob.

On the M510 the hook that reads the ride state uses another register (`RIDE_REG=r8`,
set by `build.sh`), and `bafangpatch.py --unlock` also writes the level speed % fix
where the build has the fault (the per-level speed % keeps scaling the active limit). The
5-level 05.0 and 01.0 have no level speed %.

The limit blink (`flash.S`, optional) replaces the call that reads the speed for the
controller's speed broadcast. After each lock or unlock it hands the new limit to that
broadcast 5 times (about 1.5 s), then the real speed again. It keeps its state in the
unlock's spare RAM byte. `bafangpatch.py` appends it after the unlock blob and fills its
last three words for the build.

The throttle options (`throttle.S`, optional; they work without the unlock too) replace a
few calls in the function that picks throttle, boost, pedal assist or walk assist.
`--throttle-start-pct` needs only the first 48 bytes: it reads the lever and adds the start
strength over the first 1/16 of it. `--throttle-with-pedal` takes 344 bytes (364 on the
M510, 384 on M510 03.6). In the original firmware the lever switches the pedal-assist branch
off. With the block, while you pedal and press the lever, the pedal-assist branch keeps
running, and the block moves its current cap so that the motor follows the lever: never below
pedal assist's own cap, never above what the lever has alone. On the M510 a pressed lever
still keeps the display's boost off. The lever alone and the pedals alone work as before. It
keeps its state in the unlock's spare RAM. `bafangpatch.py` appends the block after the
unlock's blocks and fills its words for the build; with the unlock on, the block calls the
unlock's throttle functions, so the lock works as before.

The automatic throttle threshold (`lever_auto.S`, 144 bytes, optional; it works without the
unlock too) runs just before the firmware's lever function, every 10 ms. At switch-on it copies
the firmware's lever settings to RAM; after that it only moves the start in the copy. The start is
the stock one until the lever has been released for 1.5 s; then it is the highest reading of the
last second plus 0.05 V, between 0.85 V and the stock start. The same again every further 1.5 s in
which the lever stays below the stock start, let go or pressed a little: down at once, but never
below the first one since switch-on, and up by only 0.002 V. So a contact that takes some of the
voltage away for a while can't turn a released lever into a pressed one, and a lever that sticks
is given up after a while (0.1 V in a minute and a half). At the stock start or above the lever is
pressed for certain: the start stays and the 1.5 s begin again. A reading under 0.4 V (a broken
wire) puts the stock start back until the lever is measured again. Everything else about the lever
is the stock code. `bafangpatch.py` appends it after the throttle block and fills its last three
words for the build.

On the new family both display choices live in `nf_bcast.S` (128 bytes), appended right
after the blob when either is on. It replaces the controller's call that builds its status
broadcasts; afterwards, for a broadcast only (not a reply to BESST): while unlocked the
speed-limit broadcast (every 4 s) carries the unlocked limit (Information > Speed Limit),
and after each lock or unlock the next 6 speed broadcasts (about 1.5 s) carry the new limit.
It keeps its state in the same spare byte. `bafangpatch.py` fills its last five words for
the build.

Patch a file with the unlock:

```
python3 ../bafangpatch.py STOCK.bin OUT.bin --unlock
```

A custom code: `--unlock-code uuuddd` (u = one level up, d = one level down,
4 to 16 presses, at least one d: the blob starts with "last level 0", so right after
switch-on the first level seen can count as one up press).
