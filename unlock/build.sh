#!/bin/sh
# Builds the unlock blob for one firmware:
#   sh build.sh          M600 CRX10NC4818i132046.7 -> unlock.bin, unlock.sym, unlock.lst
#   sh build.sh m500     M500 CRX10NC4813i142015.8 -> unlock-m500.bin, .sym, .lst
#   sh build.sh m600n    M600 CRX10NC4818i132046.2.yy (new bootloader) -> unlock-m600n.bin, .sym, .lst
#   sh build.sh m510     M510 CRX10NC4814i101003.2 (FC 1.0) -> unlock-m510.bin, .sym, .lst; also
#                        m510-43 (43 V 02.1.0), m510e (Rev_E 48 V 03.0, June); forum files, never
#                        committed: m510-36 (boot 90, 36 V 16.1), and the boot-91 controllers
#                        m510n (48 V 03.6), m510n-43 (43 V 04.3), m510n-36 (36 V 19.4); the 5-level
#                        Rev_E (boot 89) builds m510e-43 (43 V 05.0) and m510e-36 (36 V 01.0, forum file)
#   sh build.sh m643n    M600 43 V 45.4 (boot 93, forum file) -> unlock-m643n.bin, .sym, .lst; also
#                        m500n (M500 Rev. B boot 92, 48 V 71.2-B) and m536n (36 V 55.2-B), forum files
#   sh build.sh gd560    2.0 new family (GD32F303, -DNF, no shims): M560 F801 1.5 20 Ah -> unlock-gd560.*;
#                        also gd510 (M510 FC 3.0 F803 82.4); the owner's files, never committed
#   sh build.sh flash    the speed-readout flash (--unlock-speed-flash) -> flash.bin, .sym, .lst:
#                        one position-independent block for every old-family build (bafangpatch.py
#                        fills its three address words)
#   sh build.sh throttle the throttle options (--throttle-start-pct, --throttle-with-pedal) ->
#                        throttle.bin, .sym, .lst: one position-independent block for every
#                        old-family build (bafangpatch.py fills its words)
#   sh build.sh auto     the automatic throttle threshold (--throttle-threshold-v 0) -> lever_auto.bin,
#                        .sym, .lst: one position-independent block for every old-family build
#                        (bafangpatch.py fills its three words)
#   sh build.sh nfbcast  the new family's display feedback and limit blink -> nf_bcast.bin, .sym, .lst:
#                        one position-independent block for both new-family builds (bafangpatch.py
#                        fills its four address words and the flags word)
set -e
NF=
cd "$(dirname "$0")"
CF="--target=thumbv7em-none-eabi -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -Os -fomit-frame-pointer -ffreestanding -fno-builtin -nostdlib -ffunction-sections -fno-unwind-tables -fno-asynchronous-unwind-tables -Wall -Wextra"
if [ "${1:-}" = flash ]; then
  clang $CF -c flash.S -o flash.o
  llvm-objcopy -O binary -j .text.flash flash.o flash.bin
  llvm-nm flash.o | grep -i ' t ' | sort > flash.sym
  llvm-objdump -d --no-show-raw-insn flash.o > flash.lst
  echo "flash block: $(wc -c < flash.bin) bytes"
  cat flash.sym
  exit 0
fi
if [ "${1:-}" = throttle ]; then
  clang $CF -c throttle.S -o throttle.o
  llvm-objcopy -O binary -j .text.throttle throttle.o throttle.bin
  llvm-nm throttle.o | grep -i ' t ' | sort > throttle.sym
  llvm-objdump -d --no-show-raw-insn throttle.o > throttle.lst
  echo "throttle block: $(wc -c < throttle.bin) bytes"
  cat throttle.sym
  exit 0
fi
if [ "${1:-}" = auto ]; then
  clang $CF -c lever_auto.S -o lever_auto.o
  llvm-objcopy -O binary -j .text.auto lever_auto.o lever_auto.bin
  llvm-nm lever_auto.o | grep -i ' t ' | sort > lever_auto.sym
  llvm-objdump -d --no-show-raw-insn lever_auto.o > lever_auto.lst
  echo "automatic threshold block: $(wc -c < lever_auto.bin) bytes"
  cat lever_auto.sym
  exit 0
fi
if [ "${1:-}" = nfbcast ]; then
  clang $CF -c nf_bcast.S -o nf_bcast.o
  llvm-objcopy -O binary -j .text.nfbcast nf_bcast.o nf_bcast.bin
  n=$(wc -c < nf_bcast.bin)                # zero-pad to 8 bytes, as the new-family blob
  [ $((n % 8)) -eq 0 ] || head -c $((8 - n % 8)) /dev/zero >> nf_bcast.bin
  llvm-nm nf_bcast.o | grep -i ' t ' | sort > nf_bcast.sym
  llvm-objdump -d --no-show-raw-insn nf_bcast.o > nf_bcast.lst
  echo "nf_bcast block: $(wc -c < nf_bcast.bin) bytes"
  cat nf_bcast.sym
  exit 0
fi
case "${1:-m600}" in
  m600) SUF=""; BASE=0x1721C; DEFS="-DVARS_ADDR=0x20002524 -DTAPER_FN=0x151A1 -DLEVEL_MAPPER=0x8099 -DTHR_ACTIVE_FN=0xab31 -DSPEED_GET_FN=0x9953" ;;
  m500) SUF="-m500"; BASE=0x174D4; DEFS="-DVARS_ADDR=0x20002524 -DTAPER_FN=0x15459 -DLEVEL_MAPPER=0x8143 -DTHR_ACTIVE_FN=0xae99 -DSPEED_GET_FN=0x9a53" ;;
  m500-36) SUF="-m500-36"; BASE=0x17290; DEFS="-DVARS_ADDR=0x20002510 -DTAPER_FN=0x152C1 -DLEVEL_MAPPER=0x8099 -DTHR_ACTIVE_FN=0xab31 -DSPEED_GET_FN=0x9953" ;;
  m500-43) SUF="-m500-43"; BASE=0x172EC; DEFS="-DVARS_ADDR=0x20002524 -DTAPER_FN=0x15381 -DLEVEL_MAPPER=0x8143 -DTHR_ACTIVE_FN=0xae51 -DSPEED_GET_FN=0x9a53" ;;
  m600n) SUF="-m600n"; BASE=0x170FC; DEFS="-DVARS_ADDR=0x200026D0 -DTAPER_FN=0x15215 -DLEVEL_MAPPER=0x8117 -DTHR_ACTIVE_FN=0xae29 -DSPEED_GET_FN=0x9a2b" ;;
  m510) SUF="-m510"; BASE=0x1B7B4; DEFS="-DVARS_ADDR=0x20002394 -DTAPER_FN=0x192D1 -DLEVEL_MAPPER=0x64F9 -DTHR_ACTIVE_FN=0xfc7f -DSPEED_GET_FN=0xcccf -DRIDE_REG=r8" ;;
  m510-43) SUF="-m510-43"; BASE=0x1B7B0; DEFS="-DVARS_ADDR=0x20002394 -DTAPER_FN=0x192CD -DLEVEL_MAPPER=0x64F9 -DTHR_ACTIVE_FN=0xfc7f -DSPEED_GET_FN=0xcccf -DRIDE_REG=r8" ;;
  m510-36) SUF="-m510-36"; BASE=0x1ACC8; DEFS="-DVARS_ADDR=0x2000238C -DTAPER_FN=0x18765 -DLEVEL_MAPPER=0x64F9 -DTHR_ACTIVE_FN=0xfab7 -DSPEED_GET_FN=0xcccf -DRIDE_REG=r8" ;;
  m510e) SUF="-m510e"; BASE=0x1A888; DEFS="-DVARS_ADDR=0x20002388 -DTAPER_FN=0x18745 -DLEVEL_MAPPER=0x64F9 -DTHR_ACTIVE_FN=0xfaaf -DSPEED_GET_FN=0xccc7 -DRIDE_REG=r8" ;;
  m510e-43) SUF="-m510e-43"; BASE=0x18D3C; DEFS="-DVARS_ADDR=0x20002364 -DTAPER_FN=0x168D9 -DLEVEL_MAPPER=0x8B29 -DTHR_ACTIVE_FN=0xe64b -DSPEED_GET_FN=0xb2cb -DRIDE_REG=r8" ;;
  m510e-36) SUF="-m510e-36"; BASE=0x19578; DEFS="-DVARS_ADDR=0x20002370 -DTAPER_FN=0x1758D -DLEVEL_MAPPER=0x8D4D -DTHR_ACTIVE_FN=0xf0cb -DSPEED_GET_FN=0xbd4f -DRIDE_REG=r8" ;;
  m510n) SUF="-m510n"; BASE=0x1BC58; DEFS="-DVARS_ADDR=0x2000252C -DTAPER_FN=0x19085 -DLEVEL_MAPPER=0x65B5 -DTHR_ACTIVE_FN=0x1044b -DSPEED_GET_FN=0xd643 -DRIDE_REG=r9" ;;
  m510n-43) SUF="-m510n-43"; BASE=0x1B958; DEFS="-DVARS_ADDR=0x2000252C -DTAPER_FN=0x19215 -DLEVEL_MAPPER=0x64F9 -DTHR_ACTIVE_FN=0xfab3 -DSPEED_GET_FN=0xcccb -DRIDE_REG=r8" ;;
  m510n-36) SUF="-m510n-36"; BASE=0x1B818; DEFS="-DVARS_ADDR=0x20002528 -DTAPER_FN=0x19195 -DLEVEL_MAPPER=0x65B5 -DTHR_ACTIVE_FN=0x10433 -DSPEED_GET_FN=0xd63f -DRIDE_REG=r9" ;;
  m643n) SUF="-m643n"; BASE=0x179D0; DEFS="-DVARS_ADDR=0x200028A0 -DTAPER_FN=0x15721 -DLEVEL_MAPPER=0x828F -DTHR_ACTIVE_FN=0xd0e9 -DSPEED_GET_FN=0x9eaf" ;;
  m500n) SUF="-m500n"; BASE=0x1782C; DEFS="-DVARS_ADDR=0x20002560 -DTAPER_FN=0x15AE1 -DLEVEL_MAPPER=0x837F -DTHR_ACTIVE_FN=0xb139 -DSPEED_GET_FN=0x9d17" ;;
  m536n) SUF="-m536n"; BASE=0x17860; DEFS="-DVARS_ADDR=0x20002568 -DTAPER_FN=0x15B15 -DLEVEL_MAPPER=0x8383 -DTHR_ACTIVE_FN=0xb13d -DSPEED_GET_FN=0x9d1b" ;;
  gd560) SUF="-gd560"; BASE=0x0802EBA8; NF=1; DEFS="-DNF -DVARS_ADDR=0x20009000 -DLIMITS_ADDR=0x2000133C -DSPEED_ADDR=0x20003C50 -DTHR_ADDR=0x20003746 -DINIT_FN=0x0801DD91 -DTAPER_FN=0x0800E125 -DARB_FN=0x0800BDB1 -DWRITE_FN=0x08010389" ;;
  gd510) SUF="-gd510"; BASE=0x0802EB78; NF=1; DEFS="-DNF -DVARS_ADDR=0x20009000 -DLIMITS_ADDR=0x2000133C -DSPEED_ADDR=0x20003C50 -DTHR_ADDR=0x20003746 -DINIT_FN=0x0801DD85 -DTAPER_FN=0x0800E145 -DARB_FN=0x0800BDD1 -DWRITE_FN=0x080103A9" ;;
  *) echo "usage: build.sh [flash|throttle|auto|nfbcast|m600|m500|m500-36|m500-43|m600n|m643n|m500n|m536n|m510|m510-43|m510-36|m510e|m510e-43|m510e-36|m510n|m510n-43|m510n-36|gd560|gd510]"; exit 1 ;;
esac
clang $CF $DEFS -c unlock.c -o unlock$SUF.o
if [ -n "$NF" ]; then                    # new family: the C functions are called straight from the sites
  ld.lld -e 0 -T link.ld --defsym=UNLOCK_BASE=$BASE --no-pie -o unlock$SUF.elf unlock$SUF.o
else
  clang $CF $DEFS -c shims.S -o shims$SUF.o
  ld.lld -e 0 -T link.ld --defsym=UNLOCK_BASE=$BASE --no-pie -o unlock$SUF.elf shims$SUF.o unlock$SUF.o
fi
llvm-objcopy -O binary -j .blob unlock$SUF.elf unlock$SUF.bin
if [ -n "$NF" ]; then                    # zero-pad to 8 bytes: every new-family file we know is a multiple of 8
  n=$(wc -c < unlock$SUF.bin)
  [ $((n % 8)) -eq 0 ] || head -c $((8 - n % 8)) /dev/zero >> unlock$SUF.bin
fi
llvm-nm unlock$SUF.elf | grep -v ' A UNLOCK_BASE' | sort > unlock$SUF.sym
llvm-objdump -d --no-show-raw-insn unlock$SUF.elf > unlock$SUF.lst
echo "blob: $(wc -c < unlock$SUF.bin) bytes at $BASE"
cat unlock$SUF.sym
