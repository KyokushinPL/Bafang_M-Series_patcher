#!/bin/sh
# Builds the unlock blob for one firmware:
#   sh build.sh          M600 CRX10NC4818i132046.7 -> unlock.bin, unlock.sym, unlock.lst
#   sh build.sh m500     M500 CRX10NC4813i142015.8 -> unlock-m500.bin, .sym, .lst
#   sh build.sh m600n    M600 CRX10NC4818i132046.2.yy (new bootloader) -> unlock-m600n.bin, .sym, .lst
set -e
cd "$(dirname "$0")"
case "${1:-m600}" in
  m600) SUF=""; BASE=0x1721C; DEFS="-DVARS_ADDR=0x20002524 -DTAPER_FN=0x151A1 -DLEVEL_MAPPER=0x8099 -DTHR_ACTIVE_FN=0xab31 -DSPEED_GET_FN=0x9953" ;;
  m500) SUF="-m500"; BASE=0x174D4; DEFS="-DVARS_ADDR=0x20002524 -DTAPER_FN=0x15459 -DLEVEL_MAPPER=0x8143 -DTHR_ACTIVE_FN=0xae99 -DSPEED_GET_FN=0x9a53" ;;
  m500-36) SUF="-m500-36"; BASE=0x17290; DEFS="-DVARS_ADDR=0x20002510 -DTAPER_FN=0x152C1 -DLEVEL_MAPPER=0x8099 -DTHR_ACTIVE_FN=0xab31 -DSPEED_GET_FN=0x9953" ;;
  m500-43) SUF="-m500-43"; BASE=0x172EC; DEFS="-DVARS_ADDR=0x20002524 -DTAPER_FN=0x15381 -DLEVEL_MAPPER=0x8143 -DTHR_ACTIVE_FN=0xae51 -DSPEED_GET_FN=0x9a53" ;;
  m600n) SUF="-m600n"; BASE=0x170FC; DEFS="-DVARS_ADDR=0x200026D0 -DTAPER_FN=0x15215 -DLEVEL_MAPPER=0x8117 -DTHR_ACTIVE_FN=0xae29 -DSPEED_GET_FN=0x9a2b" ;;
  *) echo "usage: build.sh [m600|m500|m500-36|m500-43|m600n]"; exit 1 ;;
esac
CF="--target=thumbv7em-none-eabi -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -Os -fomit-frame-pointer -ffreestanding -fno-builtin -nostdlib -ffunction-sections -fno-unwind-tables -fno-asynchronous-unwind-tables -Wall -Wextra"
clang $CF $DEFS -c unlock.c -o unlock$SUF.o
clang $CF $DEFS -c shims.S -o shims$SUF.o
ld.lld -e 0 -T link.ld --defsym=UNLOCK_BASE=$BASE --no-pie -o unlock$SUF.elf shims$SUF.o unlock$SUF.o
llvm-objcopy -O binary -j .blob unlock$SUF.elf unlock$SUF.bin
llvm-nm unlock$SUF.elf | grep -v ' A UNLOCK_BASE' | sort > unlock$SUF.sym
llvm-objdump -d --no-show-raw-insn unlock$SUF.elf > unlock$SUF.lst
echo "blob: $(wc -c < unlock$SUF.bin) bytes at $BASE"
cat unlock$SUF.sym
