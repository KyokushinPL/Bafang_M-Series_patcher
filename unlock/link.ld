/* Blob is appended to the image: M600 46.7 at flash 0x1721C (file 0x1223C),
 * M500 15.8 at flash 0x174D4 (file 0x124F4). build.sh passes UNLOCK_BASE. */
SECTIONS
{
    . = UNLOCK_BASE;
    .blob : {
        KEEP(*(.cfg))
        *(.text.shims)
        *(.text*)
        *(.rodata*)
    }
    /DISCARD/ : { *(.ARM.exidx*) *(.ARM.extab*) *(.comment) *(.data*) *(.bss*) }
}
